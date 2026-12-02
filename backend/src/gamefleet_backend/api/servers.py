import asyncio
import os
import re
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Annotated, Literal
from urllib.parse import quote

import docker.errors
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import AfterValidator, BaseModel, Field

from gamefleet_backend import auth
from gamefleet_backend.auth import current_user, download_user, is_admin
from gamefleet_backend.db.models.game_server import GameServer, GameServerPublic
from gamefleet_backend.dependencies import get_docker_discovery_service, get_game_server_service
from gamefleet_backend.models.compose_info import ComposeFile, ComposeFileUpdate, ComposeInfo, ComposeUpdate
from gamefleet_backend.models.config_info import ConfigInfo, FileCheck, FileContent, FileUpdate, FileWritten, SettingsUpdate
from gamefleet_backend.models.container_info import HostStats
from gamefleet_backend.models.game_server_type import GAME_CATALOG, GameServerType, QueryProtocol
from gamefleet_backend.models.player_info import PlayerChange, PlayerLists
from gamefleet_backend.models.server_info import LiveServerInfo
from gamefleet_backend.services.backup_service import (
    TEMP_PREFIX, BackupError, BackupInfo, BackupJob, World, backup_service, plan_upload,
)
from gamefleet_backend.services.compose_service import compose_service
from gamefleet_backend.services.config_service import ConfigError, config_service
from gamefleet_backend.services.docker_discovery_service import DockerDiscoveryService
from gamefleet_backend.services.docker_service import DockerUnavailable, docker_service
from gamefleet_backend.services.game_server_service import GameServerService
from gamefleet_backend.services.live_server_info_service import LiveServerInfoService
from gamefleet_backend.services.modpack_service import manual_fields
from gamefleet_backend.services.player_service import player_service

router = APIRouter()
# Everything that changes data or touches the host needs a login.
LOGIN = [Depends(current_user)]

AdminDep = Annotated[bool, Depends(is_admin)]
ServiceDep = Annotated[GameServerService, Depends(get_game_server_service)]
DiscoveryDep = Annotated[DockerDiscoveryService, Depends(get_docker_discovery_service)]


def web_link(value: str | None) -> str | None:
    """Links shown in the dashboard must be web pages: a javascript: or data: URL would run in the browser."""
    if value and value.strip() and not re.match(r"https?://[^\s/]", value.strip(), re.IGNORECASE):
        raise ValueError("must be an http:// or https:// address")
    return value


WebLink = Annotated[str | None, Field(max_length=500), AfterValidator(web_link)]


class GameServerCreate(BaseModel):
    name: str
    game: GameServerType
    address: str
    port: int = Field(ge=1, le=65535)
    query_port: int | None = Field(default=None, ge=1, le=65535)
    rcon_port: int | None = Field(default=None, ge=1, le=65535)
    rcon_password: str | None = None
    is_public: bool = False
    # Typed by the user. Docker-linked servers detect their pack on their own.
    modpack_name: str | None = Field(default=None, max_length=200)
    modpack_url: WebLink = None


class GameServerUpdate(BaseModel):
    name: str | None = None
    game: GameServerType | None = None
    address: str | None = None
    port: int | None = Field(default=None, ge=1, le=65535)
    query_port: int | None = Field(default=None, ge=1, le=65535)
    rcon_port: int | None = Field(default=None, ge=1, le=65535)
    rcon_password: str | None = None
    is_public: bool | None = None
    # An empty name clears a typed pack and lets detection fill it in again.
    modpack_name: str | None = Field(default=None, max_length=200)
    modpack_url: WebLink = None


class PowerRequest(BaseModel):
    action: Literal["start", "stop", "restart"]
    # On start: stop the servers that hold this server's host ports instead of answering 409.
    stop_conflicting: bool = False


class PortConflict(BaseModel):
    container_name: str
    ports: list[str]  # "25565/tcp"
    # The GameFleet server behind the container. Only those can be stopped from here.
    server_id: str | None = None
    server_name: str | None = None


class PowerConflictDetail(BaseModel):
    message: str
    conflicts: list[PortConflict]


class PowerConflict(BaseModel):
    detail: PowerConflictDetail


class GameTypeInfo(BaseModel):
    type: GameServerType
    label: str
    protocol: QueryProtocol
    default_port: int
    default_query_port: int | None
    default_rcon_port: int | None
    needs_rcon: bool


def _visible(servers: Sequence[GameServer], admin: bool) -> list[GameServer]:
    return [s for s in servers if admin or s.is_public]


async def _visible_server(server_id: str, admin: bool, service: GameServerService) -> GameServer:
    """The server, or 404 when it does not exist or is hidden from the caller (no hint that it exists)."""
    server = await service.get_server_by_id(server_id)
    if not server or not (admin or server.is_public):
        raise HTTPException(status_code=404, detail="Server not found")
    return server


@contextmanager
def _errors() -> Iterator[None]:
    """A problem the user can act on as 409, an unreachable daemon as 503, anything else Docker refused as 502."""
    try:
        yield
    except (BackupError, ConfigError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except DockerUnavailable as exc:
        raise HTTPException(status_code=503, detail=f"Docker daemon unavailable: {exc}") from exc
    except docker.errors.DockerException as exc:
        detail = f"Docker refused the request: {getattr(exc, 'explanation', None) or exc}"
        raise HTTPException(status_code=502, detail=detail) from exc


@router.get('', response_model=Sequence[GameServerPublic], operation_id="getServers")
async def get_servers(admin: AdminDep, service: ServiceDep):
    """Get the game servers the caller may see: all of them when logged in, the public ones otherwise."""
    return [GameServerPublic.from_server(s, admin) for s in _visible(await service.get_all_servers(), admin)]


@router.post('', response_model=GameServerPublic, operation_id="postServer", dependencies=LOGIN)
async def post_server(server_data: GameServerCreate, service: ServiceDep):
    """Create a new game server."""
    data = server_data.model_dump()
    data |= await manual_fields(data.pop("modpack_name"), data.pop("modpack_url"))
    return GameServerPublic.from_server(await service.create_server(data))


@router.get("/supported_types", response_model=Sequence[GameServerType], operation_id="getSupportedServerTypes")
def supported_types() -> list[GameServerType]:
    """Get list of supported game server types."""
    return list(GameServerType)


@router.get("/game-types", response_model=Sequence[GameTypeInfo], operation_id="getGameTypes")
def game_types() -> list[GameTypeInfo]:
    """Get supported game types with display labels and default ports (for forms)."""
    return [
        GameTypeInfo(
            type=game,
            label=spec.label,
            protocol=spec.protocol,
            default_port=spec.default_port,
            default_query_port=spec.resolve_query_port(spec.default_port, None) if spec.protocol == QueryProtocol.a2s else None,
            default_rcon_port=spec.default_rcon_port,
            needs_rcon=spec.protocol == QueryProtocol.factorio_rcon,
        )
        for game, spec in GAME_CATALOG.items()
    ]


@router.get('/live-info', response_model=dict[str, LiveServerInfo], operation_id="getAllServersLiveInfo")
async def get_all_servers_live_info(admin: AdminDep, service: ServiceDep):
    """Get live information for every visible server at once (queried concurrently)."""
    return await LiveServerInfoService.get_all_server_info(_visible(await service.get_all_servers(), admin))


@router.get('/host-stats', response_model=dict[str, HostStats], operation_id="getAllHostStats", dependencies=LOGIN)
async def get_all_host_stats(service: ServiceDep):
    """Container state and resource usage for every Docker-linked server (cached per container)."""
    servers = [s for s in await service.get_all_servers() if s.source == "docker" and s.container_name]
    if not servers:
        return {}
    try:
        await docker_service.status()
        results = await asyncio.gather(*(docker_service.host_stats(s.container_name, s.data_path, s.world_path) for s in servers))
    except DockerUnavailable:
        return {}
    return {server.id: stats for server, stats in zip(servers, results, strict=True)}


@router.get('/by-type/{server_type}', response_model=Sequence[GameServerPublic], operation_id="getServersByType")
async def get_servers_by_type(server_type: GameServerType, admin: AdminDep, service: ServiceDep):
    """Get the visible servers of a specific game type."""
    servers = _visible(await service.get_servers_by_type(server_type), admin)
    return [GameServerPublic.from_server(s, admin) for s in servers]


@router.get('/{server_id}', response_model=GameServerPublic, operation_id="getServerById")
async def get_server(server_id: str, admin: AdminDep, service: ServiceDep):
    """Get a specific game server by ID."""
    return GameServerPublic.from_server(await _visible_server(server_id, admin, service), admin)


def _stripped(*values: str | None) -> tuple[str, ...]:
    return tuple((value or "").strip() for value in values)


@router.put('/{server_id}', response_model=GameServerPublic, operation_id="updateServer", dependencies=LOGIN)
async def update_server(server_id: str, server_data: GameServerUpdate, service: ServiceDep):
    """Update an existing game server (only fields that are sent are changed)."""
    update_data = server_data.model_dump(exclude_unset=True)
    if "modpack_name" in update_data or "modpack_url" in update_data:
        typed = update_data.pop("modpack_name", None), update_data.pop("modpack_url", None)
        current = await service.get_server_by_id(server_id)
        # The form sends back what it was given: only a change makes the pack a manual one.
        if current and _stripped(*typed) != _stripped(current.modpack_name, current.modpack_url):
            update_data |= await manual_fields(*typed)
    server = await service.update_server(server_id, update_data)
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    return GameServerPublic.from_server(server)


@router.delete('/{server_id}', operation_id="deleteServer", dependencies=LOGIN)
async def delete_server(
    server_id: str,
    service: ServiceDep,
    discovery: DiscoveryDep,
    remove_container: bool = Query(False, description="Also stop and remove the Docker container; its data stays"),
):
    """Delete a game server. A Docker-linked server's container is hidden from discovery afterwards, or removed
    when asked to (the data directory and volumes are never touched)."""
    server = await service.get_server_by_id(server_id)
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    if server.source == "docker" and server.container_name:
        if remove_container:
            try:
                attrs = await docker_service.inspect(server.container_name)
                # Data in an anonymous volume would be orphaned and lost to the next `docker volume prune`.
                anonymous = [m["Destination"] for m in attrs.get("Mounts") or []
                             if m.get("Type") == "volume" and re.fullmatch(r"[0-9a-f]{64}", m.get("Name") or "")]
                if anonymous:
                    raise HTTPException(status_code=409, detail=(
                        f"{server.container_name} keeps {', '.join(anonymous)} in an anonymous volume that would be "
                        "orphaned. Remove the container by hand, or delete the server without removing it."))
                if (attrs.get("State") or {}).get("Running"):
                    await docker_service.power(server.container_name, "stop")  # let the game save first
                await docker_service.remove_container(server.container_name)
            except docker.errors.NotFound:
                pass  # already gone
            except DockerUnavailable as exc:
                raise HTTPException(status_code=503, detail=f"Docker daemon unavailable: {exc}") from exc
            except docker.errors.APIError as exc:
                detail = f"Docker refused the request: {exc.explanation or exc}"
                raise HTTPException(status_code=502, detail=detail) from exc
        else:
            # Otherwise discovery would offer (or re-import) the container right away.
            await discovery.set_ignored(server.container_name, True)
        docker_service.forget(server.container_name)
    await service.delete_server(server_id)
    return {"message": "Server deleted successfully"}


async def _docker_server(server_id: str, service: GameServerService) -> GameServer:
    server = await service.get_server_by_id(server_id)
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    if server.source != "docker" or not server.container_name:
        raise HTTPException(status_code=409, detail="This server is not linked to a Docker container")
    return server


def _no_job_running(server_id: str) -> None:
    """A restore stops and starts the container itself. Anything in between would meet a half-restored world."""
    if (job := backup_service.jobs.get(server_id)) and job.finished_at is None:
        raise HTTPException(status_code=409, detail=f"A {job.action} is running; wait until it has finished.")


@router.get('/{server_id}/host', response_model=HostStats, operation_id="getServerHostStats", dependencies=LOGIN)
async def get_server_host_stats(server_id: str, service: ServiceDep):
    """Container state, CPU, memory and data sizes of a Docker-linked server."""
    server = await _docker_server(server_id, service)
    try:
        return await docker_service.host_stats(server.container_name, server.data_path, server.world_path)
    except DockerUnavailable as exc:
        raise HTTPException(status_code=503, detail=f"Docker daemon unavailable: {exc}") from exc


async def _free_ports(server: GameServer, stop_conflicting: bool, service: GameServerService) -> None:
    """Instances of one game usually share a host port, so only one of them can run. Before a start, find the
    running containers that hold this server's ports: answer 409 with them, or stop them when asked to."""
    held = await docker_service.port_conflicts(server.container_name)
    if not held:
        return
    linked = {s.container_name: s for s in await service.get_all_servers() if s.source == "docker"}
    conflicts = [
        PortConflict(container_name=name, ports=ports, server_id=getattr(linked.get(name), "id", None),
                     server_name=getattr(linked.get(name), "name", None))
        for name, ports in held.items()
    ]
    foreign = [c.container_name for c in conflicts if c.server_id is None]
    if stop_conflicting and not foreign:
        for conflict in conflicts:
            await docker_service.power(conflict.container_name, "stop")
            docker_service.forget(conflict.container_name)
        return
    ports = ", ".join(sorted({p for c in conflicts for p in c.ports}))
    holders = ", ".join(f"{c.server_name} ({c.container_name})" if c.server_name else c.container_name for c in conflicts)
    message = f"Port {ports} is in use by {holders}."
    if foreign:
        message += f" {', '.join(foreign)} is not a GameFleet server and has to be stopped on the host."
    raise HTTPException(status_code=409, detail=PowerConflictDetail(message=message, conflicts=conflicts).model_dump())


@router.post('/{server_id}/power', response_model=HostStats, operation_id="powerServer", dependencies=LOGIN,
             responses={409: {"model": PowerConflict, "description": "A host port is held by another container"}})
async def power_server(server_id: str, body: PowerRequest, service: ServiceDep):
    """Start, stop or restart the container behind a Docker-linked server. A start answers 409 with the
    containers that hold its host ports. Repeat it with `stop_conflicting` to stop those servers first."""
    server = await _docker_server(server_id, service)
    _no_job_running(server_id)
    try:
        if body.action == "start":
            await _free_ports(server, body.stop_conflicting, service)
        if body.action != "stop" and await compose_service.has_pending(server):
            # The compose file changed since the container was made: a restart would run the old settings.
            await compose_service.recreate(server)
        else:
            await docker_service.power(server.container_name, body.action)
    except ConfigError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except DockerUnavailable as exc:
        raise HTTPException(status_code=503, detail=f"Docker daemon unavailable: {exc}") from exc
    except docker.errors.NotFound as exc:
        raise HTTPException(status_code=404, detail="Container not found") from exc
    except docker.errors.APIError as exc:
        reason = str(exc.explanation or exc)
        if "already allocated" in reason or "address already in use" in reason:
            # Not held by a container (those are caught above): a process on the host owns the port.
            detail = PowerConflictDetail(message=f"A port of this server is already in use on the host: {reason}", conflicts=[])
            raise HTTPException(status_code=409, detail=detail.model_dump()) from exc
        raise HTTPException(status_code=502, detail=f"Docker refused the request: {reason}") from exc
    docker_service.forget(server.container_name)
    return await docker_service.host_stats(server.container_name, server.data_path, server.world_path)


@router.get('/{server_id}/live-info', response_model=LiveServerInfo, operation_id="getServerLiveInfoById")
async def get_server_live_info_by_id(server_id: str, admin: AdminDep, service: ServiceDep):
    """Get live information for a server by its database ID."""
    return await LiveServerInfoService.get_server_info(await _visible_server(server_id, admin, service))


class RestoreRequest(BaseModel):
    path: str  # a backup from the listing, by its path inside the container
    keep_copy: bool = True  # keep a copy of the current world before it is replaced


async def _world(server_id: str, service: GameServerService) -> World:
    server = await _docker_server(server_id, service)
    with _errors():
        return await backup_service.world(server)


@router.get('/{server_id}/backups', response_model=BackupInfo, operation_id="getBackups", dependencies=LOGIN)
async def get_backups(server_id: str, service: ServiceDep):
    """The backups the server (or its mods) wrote, where the world they restore into lives, and the current job."""
    server = await _docker_server(server_id, service)
    with _errors():
        info = await backup_service.info(server)
    # The catalog only knows the default world folder. A world folder resolved from the container
    # (level-name "World" on many modpacks) also corrects the world size in the host panel.
    if info.kind == "dir" and info.target and info.target != server.world_path:
        await service.update_server(server.id, {"world_path": info.target})
    return info


@router.get('/{server_id}/backups/job', response_model=BackupJob | None, operation_id="getBackupJob", dependencies=LOGIN)
def get_backup_job(server_id: str):
    """The running or last finished restore of a server (in memory, cheap to poll)."""
    return backup_service.jobs.get(server_id)


@router.post('/{server_id}/backups/restore', response_model=BackupJob, operation_id="restoreBackup", dependencies=LOGIN)
async def restore_backup(server_id: str, body: RestoreRequest, service: ServiceDep):
    """Restore one of the listed backups. The server is stopped while it is applied and started again
    afterwards. Runs in the background. Poll the job."""
    world = await _world(server_id, service)
    with _errors():
        backup = await backup_service.find(world, body.path)
        return backup_service.restore_backup(world, backup, body.keep_copy)


@router.post('/{server_id}/backups/upload', response_model=BackupJob, operation_id="restoreUpload", dependencies=LOGIN,
             openapi_extra={"requestBody": {"required": True, "content": {
                 "application/octet-stream": {"schema": {"type": "string", "format": "binary"}}}}})
async def restore_upload(
    server_id: str,
    request: Request,
    service: ServiceDep,
    filename: str = Query(..., description="Name of the uploaded file; its extension tells the format"),
    keep_copy: bool = Query(True, description="Keep a copy of the current world before it is replaced"),
):
    """Replace the world with an uploaded archive or save file (raw request body), same sequence as a
    restore. Runs in the background. Poll the job."""
    world = await _world(server_id, service)
    job = backup_service.jobs.get(server_id)
    if job and job.finished_at is None:
        raise HTTPException(status_code=409, detail="A restore is already running for this server.")
    fd, path = tempfile.mkstemp(prefix=TEMP_PREFIX)
    try:
        with open(fd, "wb") as upload:
            async for chunk in request.stream():
                await asyncio.to_thread(upload.write, chunk)  # writes block once writeback throttles a big upload
            empty = upload.tell() == 0
        if empty:
            raise HTTPException(status_code=422, detail="The upload is empty.")
        try:
            plan = await asyncio.to_thread(plan_upload, world, path, filename)
        except BackupError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        try:
            return backup_service.restore_upload(world, plan, path, keep_copy, os.path.basename(filename))
        except BackupError as exc:
            plan.cleanup()
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    except BaseException:
        os.unlink(path)
        raise


class DownloadTokenRequest(BaseModel):
    path: str


class DownloadToken(BaseModel):
    token: str
    expires_at: int


@router.post('/{server_id}/backups/download-token', response_model=DownloadToken, operation_id="createDownloadToken",
             dependencies=LOGIN)
async def create_download_token(server_id: str, body: DownloadTokenRequest, service: ServiceDep):
    """A ten-minute link token for one backup, so the download link carries no session token."""
    world = await _world(server_id, service)
    with _errors():
        backup = await backup_service.find(world, body.path)
    token, expires_at = auth.create_download_token(server_id, backup.path)
    return DownloadToken(token=token, expires_at=expires_at)


@router.get('/{server_id}/backups/download', operation_id="downloadBackup", dependencies=[Depends(download_user)],
            response_class=StreamingResponse)
async def download_backup(server_id: str, service: ServiceDep, path: str = Query(...)):
    """Download one of the listed backups. Needs a login, or `?dl=` from `createDownloadToken`."""
    world = await _world(server_id, service)
    with _errors():
        stream, size = await backup_service.download(world, path)
    name = os.path.basename(path)
    ascii_name = name.encode("ascii", "replace").decode().replace('"', "").replace("?", "_")
    headers = {"Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}"}
    if size:
        headers["Content-Length"] = str(size)
    return StreamingResponse(stream, media_type="application/octet-stream", headers=headers)


@router.get('/{server_id}/config', response_model=ConfigInfo, operation_id="getConfig", dependencies=LOGIN)
async def get_config(server_id: str, service: ServiceDep):
    """The important settings of the server as a form, and the text files it may edit."""
    server = await _docker_server(server_id, service)
    with _errors():
        return await config_service.info(server)


@router.put('/{server_id}/config/settings', response_model=ConfigInfo, operation_id="updateSettings", dependencies=LOGIN)
async def update_settings(server_id: str, body: SettingsUpdate, service: ServiceDep):
    """Write changed settings into the settings file. The server reads them on its next start."""
    server = await _docker_server(server_id, service)
    with _errors():
        return await config_service.update_settings(server, body.values)


@router.get('/{server_id}/config/file', response_model=FileContent, operation_id="getConfigFile", dependencies=LOGIN)
async def get_config_file(server_id: str, service: ServiceDep, path: str = Query(...)):
    """One of the listed text files (up to 1 MiB)."""
    server = await _docker_server(server_id, service)
    with _errors():
        return await config_service.read(server, path)


@router.post('/{server_id}/config/file/check', response_model=FileCheck, operation_id="checkConfigFile", dependencies=LOGIN)
async def check_config_file(server_id: str, body: FileUpdate, service: ServiceDep):
    """Problems in an edited file (line and column), as the raw editor marks them. Nothing is written."""
    server = await _docker_server(server_id, service)
    with _errors():
        return config_service.check(server, body.path, body.content)


@router.put('/{server_id}/config/file', response_model=FileWritten, operation_id="updateConfigFile", dependencies=LOGIN)
async def update_config_file(server_id: str, body: FileUpdate, service: ServiceDep):
    """Replace one of the listed text files. JSON files must parse."""
    server = await _docker_server(server_id, service)
    with _errors():
        return await config_service.write(server, body.path, body.content)


@router.get('/{server_id}/players', response_model=PlayerLists, operation_id="getPlayerLists", dependencies=LOGIN)
async def get_player_lists(server_id: str, service: ServiceDep):
    """Whitelist, operators and bans as the server keeps them, and what the container does to them on start."""
    server = await _docker_server(server_id, service)
    with _errors():
        return await player_service.lists(server)


@router.post('/{server_id}/players', response_model=PlayerLists, operation_id="changePlayerList", dependencies=LOGIN)
async def change_player_list(server_id: str, body: PlayerChange, service: ServiceDep):
    """Add or remove a player: through the server console while it runs (applies at once), else in the file."""
    server = await _docker_server(server_id, service)
    _no_job_running(server_id)
    with _errors():
        return await player_service.change(server, body.list, body.action, body.name)


class RecreateRequest(BaseModel):
    stop_conflicting: bool = False


@router.get('/{server_id}/compose', response_model=ComposeInfo, operation_id="getCompose", dependencies=LOGIN)
async def get_compose(server_id: str, service: ServiceDep):
    """The settings kept in the environment of the server's compose service, and which ones are not applied yet."""
    server = await _docker_server(server_id, service)
    with _errors():
        return await compose_service.info(server)


@router.put('/{server_id}/compose/settings', response_model=ComposeInfo, operation_id="updateComposeSettings",
            dependencies=LOGIN)
async def update_compose_settings(server_id: str, body: ComposeUpdate, service: ServiceDep):
    """Change variables in the compose file (null removes one). They apply when the container is recreated."""
    server = await _docker_server(server_id, service)
    with _errors():
        return await compose_service.update(server, body.values)


@router.get('/{server_id}/compose/file', response_model=ComposeFile, operation_id="getComposeFile", dependencies=LOGIN)
async def get_compose_file(server_id: str, service: ServiceDep):
    server = await _docker_server(server_id, service)
    with _errors():
        return await compose_service.read_file(server)


@router.post('/{server_id}/compose/file/check', response_model=FileCheck, operation_id="checkComposeFile",
             dependencies=LOGIN)
async def check_compose_file(server_id: str, body: ComposeFileUpdate, service: ServiceDep):
    """YAML problems of an edited compose file (line and column). `docker compose config` runs on save."""
    server = await _docker_server(server_id, service)
    with _errors():
        return await compose_service.check_file(server, body.content)


@router.put('/{server_id}/compose/file', response_model=ComposeFile, operation_id="updateComposeFile", dependencies=LOGIN)
async def update_compose_file(server_id: str, body: ComposeFileUpdate, service: ServiceDep):
    """Replace the compose file. `docker compose config` must accept it. The old one is kept as .gamefleet-bak."""
    server = await _docker_server(server_id, service)
    with _errors():
        return await compose_service.write_file(server, body.content)


@router.post('/{server_id}/compose/recreate', response_model=HostStats, operation_id="recreateServer", dependencies=LOGIN,
             responses={409: {"model": PowerConflictDetail}})
async def recreate_server(server_id: str, body: RecreateRequest, service: ServiceDep):
    """`docker compose up -d` for the server: applies the compose file and starts the container."""
    server = await _docker_server(server_id, service)
    _no_job_running(server_id)
    with _errors():
        if not (await docker_service.inspect(server.container_name)).get("State", {}).get("Running"):
            await _free_ports(server, body.stop_conflicting, service)
        await compose_service.recreate(server)
    return await docker_service.host_stats(server.container_name, server.data_path, server.world_path)

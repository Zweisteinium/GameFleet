"""Whitelist, operators and bans of a Minecraft (Java) server.

whitelist.json, ops.json and banned-players.json are the source of truth: players change them with in-game
commands, and so does this service. While the server runs, a change goes through its console (`rcon-cli`
inside the itzg container, which knows the RCON password), so the server applies it at once and resolves the
account itself; the file is read back to confirm it. While it is stopped, the file is edited directly; a new
entry then needs the account's UUID, from Mojang for online-mode servers, or derived from the name otherwise.
"""
import asyncio
import hashlib
import json
import logging
import posixpath
import uuid
from datetime import datetime
from typing import Any, Optional

import aiohttp
import docker.errors

from gamefleet_backend.db.models.game_server import GameServer
from gamefleet_backend.models.game_server_type import GameServerType
from gamefleet_backend.models.player_info import PlayerEntry, PlayerListName, PlayerLists
from gamefleet_backend.services.config_service import MAX_FILE, ConfigError, config_service, read_properties
from gamefleet_backend.services.docker_service import docker_service

log = logging.getLogger(__name__)

FILES: dict[str, str] = {"whitelist": "whitelist.json", "ops": "ops.json", "banned": "banned-players.json"}
COMMANDS: dict[tuple[str, str], str] = {
    ("whitelist", "add"): "whitelist add", ("whitelist", "remove"): "whitelist remove",
    ("ops", "add"): "op", ("ops", "remove"): "deop",
    ("banned", "add"): "ban", ("banned", "remove"): "pardon",
}
MOJANG_PROFILE = "https://api.mojang.com/users/profiles/minecraft/{}"
# The server writes the file while it answers; a modded one may take a moment longer.
CONFIRM_ATTEMPTS = 4
CONFIRM_DELAY = 0.4


class PlayerError(ConfigError):
    """A problem the user can act on; the message is shown as is."""


def offline_uuid(name: str) -> str:
    """The UUID an offline-mode server gives a name: Java's UUID.nameUUIDFromBytes("OfflinePlayer:" + name)."""
    digest = bytearray(hashlib.md5(f"OfflinePlayer:{name}".encode()).digest())
    digest[6] = (digest[6] & 0x0F) | 0x30  # version 3
    digest[8] = (digest[8] & 0x3F) | 0x80  # IETF variant
    return str(uuid.UUID(bytes=bytes(digest)))


def list_warnings(env: dict[str, str]) -> list[str]:
    """What the itzg image does to the lists on the next start, from the container's variables."""
    warnings = []
    for what, file, names_var, file_var, mode_var, legacy in (
        ("whitelist", "whitelist.json", "WHITELIST", "WHITELIST_FILE", "EXISTING_WHITELIST_FILE", "OVERRIDE_WHITELIST"),
        ("operators", "ops.json", "OPS", "OPS_FILE", "EXISTING_OPS_FILE", "OVERRIDE_OPS"),
    ):
        names, source = env.get(names_var, "").strip(), env.get(file_var, "").strip()
        if not names and not source:
            continue
        mode = env.get(mode_var, "").strip().upper()
        if not mode and env.get(legacy, "").strip().lower() in ("true", "false"):
            mode = "SYNCHRONIZE" if env[legacy].strip().lower() == "true" else "SKIP"
        mode = mode or "SYNC_FILE_MERGE_LIST"
        if mode == "SKIP":
            continue
        if mode == "SYNCHRONIZE" or (source and mode == "SYNC_FILE_MERGE_LIST"):
            from_where = file_var if source and (mode != "SYNCHRONIZE" or not names) else names_var
            warnings.append(f"{from_where} in the container replaces {file} on every start: {what} changes made "
                            f"in game or here last until the next start. Remove {from_where} from the compose "
                            "file to keep them.")
        elif names:
            warnings.append(f"Names in {names_var} (compose) are added to the {what} again on every start; to "
                            "remove one for good, remove it there too.")
    return warnings


def _entries(text: Optional[str]) -> list[dict[str, Any]]:
    if not text or not text.strip():
        return []
    try:
        data = json.loads(text)
    except ValueError:
        raise PlayerError("The list file is not valid JSON; fix it under Files.")
    if not isinstance(data, list):
        raise PlayerError("The list file is not a JSON list; fix it under Files.")
    return [e for e in data if isinstance(e, dict) and isinstance(e.get("name"), str)]


def _public(entry: dict[str, Any]) -> PlayerEntry:
    level = entry.get("level")
    return PlayerEntry(name=entry["name"], uuid=entry.get("uuid") if isinstance(entry.get("uuid"), str) else None,
                       level=level if isinstance(level, int) else None,
                       reason=entry.get("reason") if isinstance(entry.get("reason"), str) else None,
                       created=entry.get("created") if isinstance(entry.get("created"), str) else None,
                       expires=entry.get("expires") if isinstance(entry.get("expires"), str) else None)


def _has(entries: list[dict[str, Any]], name: str) -> bool:
    return any(e["name"].casefold() == name.casefold() for e in entries)


class PlayerService:
    def _data(self, server: GameServer) -> str:
        if server.game != GameServerType.minecraft:
            raise PlayerError("Player lists are kept for Minecraft (Java) servers only.")
        if not server.data_path or not server.container_name:
            raise PlayerError("GameFleet does not know where this server keeps its data (unknown image).")
        return server.data_path.rstrip("/")

    def _path(self, server: GameServer, list_name: str) -> str:
        return posixpath.join(self._data(server), FILES[list_name])

    async def _read(self, server: GameServer, list_name: str) -> list[dict[str, Any]]:
        try:
            text = await docker_service.read_file(server.container_name, self._path(server, list_name), limit=MAX_FILE)
        except docker.errors.DockerException as exc:
            raise PlayerError(f"Could not read {FILES[list_name]}: {getattr(exc, 'explanation', None) or exc}")
        return _entries(text)

    async def _properties(self, server: GameServer) -> dict[str, str]:
        try:
            text = await docker_service.read_file(server.container_name, f"{self._data(server)}/server.properties",
                                                  limit=MAX_FILE)
        except docker.errors.DockerException:
            return {}
        return read_properties(text) if text else {}

    async def lists(self, server: GameServer) -> PlayerLists:
        try:
            self._data(server)
        except PlayerError as exc:
            return PlayerLists(supported=False, reason=str(exc))
        attrs = await docker_service.inspect(server.container_name)
        whitelist, ops, banned, properties = await asyncio.gather(
            self._read(server, "whitelist"), self._read(server, "ops"), self._read(server, "banned"),
            self._properties(server))
        env = dict(e.partition("=")[::2] for e in (attrs.get("Config") or {}).get("Env") or [])
        flag = properties.get("white-list")
        return PlayerLists(
            supported=True, running=bool((attrs.get("State") or {}).get("Running")),
            whitelist_enabled=None if flag is None else flag.strip().lower() == "true",
            whitelist=[_public(e) for e in whitelist], ops=[_public(e) for e in ops],
            banned=[_public(e) for e in banned], warnings=list_warnings(env))

    async def change(self, server: GameServer, list_name: PlayerListName, action: str, name: str) -> PlayerLists:
        self._data(server)
        running = bool(((await docker_service.inspect(server.container_name)).get("State") or {}).get("Running"))
        if running:
            await self._console(server, list_name, action, name)
        else:
            await self._edit(server, list_name, action, name)
        log.info("%s: %s %s %s", server.container_name, action, name, list_name)
        return await self.lists(server)

    async def _console(self, server: GameServer, list_name: str, action: str, name: str) -> None:
        command = f"{COMMANDS[(list_name, action)]} {name}"
        try:
            code, output = await docker_service.shell(server.container_name, 'rcon-cli "$CMD"', {"CMD": command})
        except docker.errors.DockerException as exc:
            raise PlayerError(f"Could not reach the server console: {getattr(exc, 'explanation', None) or exc}")
        answer = output.strip().splitlines()[-1] if output.strip() else ""
        if code != 0:
            raise PlayerError(f"The server console (RCON) did not answer{f': {answer}' if answer else ''}. "
                              "Stop the server to change the list in the file instead.")
        wanted = action == "add"
        for attempt in range(CONFIRM_ATTEMPTS):
            if _has(await self._read(server, list_name), name) == wanted:
                return
            await asyncio.sleep(CONFIRM_DELAY)
        raise PlayerError(answer or f"The server did not change the {list_name} list.")

    async def _edit(self, server: GameServer, list_name: str, action: str, name: str) -> None:
        entries = await self._read(server, list_name)
        if action == "remove":
            kept = [e for e in entries if e["name"].casefold() != name.casefold()]
            if len(kept) == len(entries):
                return
            entries = kept
        else:
            if _has(entries, name):
                return
            properties = await self._properties(server)
            online = properties.get("online-mode", "true").strip().lower() != "false"
            account_name, account_uuid = await self._account(name) if online else (name, offline_uuid(name))
            entry: dict[str, Any] = {"uuid": account_uuid, "name": account_name}
            if list_name == "ops":
                level = properties.get("op-permission-level", "4").strip()
                entry |= {"level": int(level) if level.isdigit() else 4, "bypassesPlayerLimit": False}
            elif list_name == "banned":
                entry |= {"created": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z"),
                          "source": "GameFleet", "expires": "forever", "reason": "Banned by an operator."}
            entries = [*entries, entry]
        await config_service._write_text(server.container_name, self._path(server, list_name),
                                         json.dumps(entries, indent=2) + "\n")

    async def _account(self, name: str) -> tuple[str, str]:
        """The exact name and UUID of a Java account (online-mode servers check both)."""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                async with session.get(MOJANG_PROFILE.format(name)) as response:
                    if response.status in (204, 404):
                        raise PlayerError(f"There is no Minecraft account named {name}.")
                    response.raise_for_status()
                    data = await response.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exc:
            raise PlayerError(f"Could not look up {name} at Mojang ({exc}); start the server to add the player "
                              "through it instead.")
        raw = str(data.get("id") or "")
        if len(raw) != 32:
            raise PlayerError(f"Mojang returned no account for {name}.")
        return str(data.get("name") or name), str(uuid.UUID(raw))


player_service = PlayerService()

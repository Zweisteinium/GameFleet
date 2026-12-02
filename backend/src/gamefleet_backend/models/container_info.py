from pydantic import BaseModel

from gamefleet_backend.models.game_server_type import GameServerType


class PortBinding(BaseModel):
    container_port: int
    host_port: int | None = None  # None when the port is exposed but not published
    protocol: str  # tcp / udp


class ContainerMount(BaseModel):
    """A volume or bind mount of the container."""
    type: str  # volume / bind
    source: str  # volume name or host path
    destination: str  # path inside the container


class ContainerInfo(BaseModel):
    id: str
    name: str
    image: str
    state: str  # running, exited, paused, restarting, dead, created
    status: str  # human readable, e.g. "Up 3 hours"
    ports: list[PortBinding]
    mounts: list[ContainerMount]
    labels: dict[str, str]
    # Where the container comes from when compose created it. Tells apart many instances of one game.
    compose_project: str | None = None
    compose_dir: str | None = None


class DetectedGame(BaseModel):
    """What GameFleet thinks a container is, and how it would be imported."""
    game: GameServerType
    # image: a known image. Keyword: image/container name. Port: exposed ports only. Manual: the user chose the game
    confidence: str
    reasons: list[str]
    address: str
    port: int
    query_port: int | None = None
    rcon_port: int | None = None
    has_rcon_password: bool = False
    data_path: str | None = None
    world_path: str | None = None
    name: str


class DiscoveredContainer(BaseModel):
    container: ContainerInfo
    detected: DetectedGame | None = None
    # id of the GameFleet server this container is already linked to, if any
    server_id: str | None = None
    ignored: bool = False


class HostStats(BaseModel):
    """Resource usage of the container behind a server. Sampled on demand and cached for a few seconds."""
    container_name: str
    state: str
    status: str
    started_at: str | None = None
    cpu_percent: float | None = None  # like `docker stats`: 100 per fully busy thread
    cpu_share: float | None = None  # 0-100: cpu_percent relative to what the container may use
    cpu_limit: float | None = None  # threads the container may use (its limit, else all host threads)
    cpu_limited: bool = False  # a cpus/quota limit below the host's threads is set
    host_threads: int | None = None
    host_cores: int | None = None  # physical cores, when known
    # The whole machine, when Docker runs on the same one as GameFleet.
    host_cpu_percent: float | None = None  # 0-100 over all threads
    host_memory_used: int | None = None  # bytes, without reclaimable cache
    host_memory_total: int | None = None
    memory_used: int | None = None  # bytes, excluding page cache
    memory_limit: int | None = None  # bytes
    data_size: int | None = None  # bytes under data_path
    world_size: int | None = None  # bytes under world_path
    sizes_sampled_at: float | None = None
    sampled_at: float
    error: str | None = None
    compose_project: str | None = None
    compose_dir: str | None = None


class DockerStatus(BaseModel):
    available: bool
    error: str | None = None
    address: str  # address that imported containers are reached at

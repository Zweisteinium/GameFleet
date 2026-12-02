import uuid
from typing import Self

from sqlalchemy import String
from sqlmodel import Field, SQLModel

from gamefleet_backend.models.game_server_type import GameServerType


class GameServerBase(SQLModel):
    # Plain text: a Postgres enum would need altering for every new game type.
    game: GameServerType = Field(sa_type=String(50))
    name: str = Field(max_length=100)
    address: str = Field(max_length=100)
    port: int = Field(ge=1, le=65535)
    # Only if it differs from the game port (defaults per game in GAME_CATALOG).
    query_port: int | None = Field(default=None, ge=1, le=65535)
    # For games without a public query protocol (Factorio, private ARK: SA).
    rcon_port: int | None = Field(default=None, ge=1, le=65535)
    # "manual" servers are only queried. "docker" servers run on this host and can be controlled.
    source: str = Field(default="manual", max_length=20)
    # Stable across recreations, unlike the container id.
    container_name: str | None = Field(default=None, max_length=200)
    # Data and world/save directories inside the container: sizes, backups.
    data_path: str | None = Field(default=None, max_length=300)
    world_path: str | None = Field(default=None, max_length=300)
    # Shown to visitors who are not signed in.
    is_public: bool = Field(default=False)
    # Minecraft modpack, detected (services/modpack_service.py) or typed in. Detection never overwrites
    # modpack_source "manual".
    modpack_name: str | None = Field(default=None, max_length=200)
    modpack_version: str | None = Field(default=None, max_length=100)
    modpack_url: str | None = Field(default=None, max_length=500)
    modpack_icon: str | None = Field(default=None, max_length=500)
    modpack_source: str | None = Field(default=None, max_length=20)


class GameServer(GameServerBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    rcon_password: str | None = Field(default=None, max_length=200)
    # Servers created by GameFleet: template, compose file on the host and the hash of what GameFleet wrote
    # there, which tells hand edits apart.
    template: str | None = Field(default=None, max_length=50)
    compose_file: str | None = Field(default=None, max_length=400)
    compose_hash: str | None = Field(default=None, max_length=64)


class IgnoredContainer(SQLModel, table=True):
    """Containers the user dismissed from Docker discovery."""
    container_name: str = Field(primary_key=True, max_length=200)


# What a visitor gets instead: how to reach the game, nothing about RCON or the host it runs on.
VISITOR_VIEW = {"has_rcon": False, "rcon_port": None, "source": "manual", "container_name": None,
                "data_path": None, "world_path": None}


class GameServerPublic(GameServerBase):
    """API representation of a server: everything except secrets."""
    id: str
    has_rcon: bool = False

    @classmethod
    def from_server(cls, server: GameServer, admin: bool = True) -> Self:
        # From attributes: table rows carry `game` as plain text, which validation turns back into the enum.
        update = {"has_rcon": bool(server.rcon_password)} if admin else VISITOR_VIEW
        return cls.model_validate(server, from_attributes=True, update=update)

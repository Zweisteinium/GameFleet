from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field


class ServerStatus(StrEnum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNKNOWN = "unknown"
    # A Docker-linked server whose container runs but has not passed its health check yet.
    STARTING = "starting"


class BaseServerInfo(BaseModel):
    """Base model for live server information that all game servers should provide."""
    kind: Literal["base"] = "base"
    status: ServerStatus
    latency: float | None = None  # milliseconds
    version: str | None = None
    server_name: str | None = None  # name the server advertises itself with
    description: str | None = None
    icon: str | None = None  # Base64-encoded
    mods: list[dict[str, Any]] | None = None
    game_mode: str | None = None
    map_name: str | None = None
    password_protected: bool | None = None
    anti_cheat_enabled: bool | None = None
    players_online: int | None = None
    players_max: int | None = None
    player_list: list[str] | None = None
    error_message: str | None = None


class SteamServerInfo(BaseServerInfo):
    """Generic Steam / Source engine (A2S) server information."""
    kind: Literal["steam"] = "steam"
    game: str | None = None
    app_id: int | None = None
    folder: str | None = None
    protocol: int | None = None
    bot_count: int | None = None
    server_type: str | None = None  # dedicated / listen / proxy
    platform: str | None = None  # linux / windows / mac
    keywords: str | None = None
    rules: dict[str, str] | None = None


class MinecraftServerInfo(BaseServerInfo):
    """Minecraft-specific server information (Java and Bedrock editions)."""
    kind: Literal["minecraft"] = "minecraft"
    edition: str | None = None  # java / bedrock
    protocol: int | None = None
    enforces_secure_chat: bool | None = None


class FactorioServerInfo(BaseServerInfo):
    """Factorio-specific server information (fetched via RCON)."""
    kind: Literal["factorio"] = "factorio"
    tags: list[str] | None = None
    public: bool | None = None
    require_user_verification: bool | None = None
    allow_commands: str | None = None
    game_time: str | None = None
    evolution: dict[str, float] | None = None  # surface -> evolution factor
    seed: str | None = None


class SatisfactoryServerInfo(BaseServerInfo):
    """Satisfactory-specific server information."""
    kind: Literal["satisfactory"] = "satisfactory"
    session_name: str | None = None
    tech_tier: int | None = None
    game_phase: str | None = None
    total_game_duration: int | None = None
    avg_tick_rate: float | None = None
    is_paused: bool | None = None


class ArkServerInfo(BaseServerInfo):
    """ARK-specific server information (Survival Evolved and Survival Ascended)."""
    kind: Literal["ark"] = "ark"
    day_time: str | None = None
    official: bool | None = None
    pve: bool | None = None
    cluster_id: str | None = None
    platform_type: str | None = None


LiveServerInfo = Annotated[
    BaseServerInfo | SteamServerInfo | MinecraftServerInfo | FactorioServerInfo | SatisfactoryServerInfo | ArkServerInfo,
    Field(discriminator="kind"),
]

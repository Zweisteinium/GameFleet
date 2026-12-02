"""Factorio has no public query protocol. Live info is read through RCON (--rcon-port/--rcon-password)."""
import re

from gamefleet_backend.models.server_info import FactorioServerInfo, ServerStatus
from .common import info_from_exception
from .rcon import rcon_execute

COMMANDS = [
    "/version",
    "/players online",
    "/config get name",
    "/config get description",
    "/config get max-players",
    "/config get tags",
    "/config get visibility-public",
    "/config get require-user-verification",
    "/config get allow-commands",
    "/time",
    "/evolution",
    "/seed",
]

EVOLUTION_RE = re.compile(r"^(.+?) - Evolution factor: (\d+\.\d+)", re.MULTILINE)


def _after_colon(text: str) -> str:
    """'Server name: Foo' -> 'Foo'. Also strips a trailing period."""
    _, _, value = text.strip().partition(":")
    return value.strip().rstrip(".")


def _flag(text: str) -> bool | None:
    return {"true": True, "false": False}.get(_after_colon(text).lower())


def _players(text: str) -> list[str]:
    # "Online players (2):\n  Alice (online)\n  Bob (online)"
    return [name for line in text.splitlines()[1:] if (name := line.strip().removesuffix("(online)").strip())]


async def get_factorio_server_info(
    address: str,
    port: int = 34197,
    rcon_port: int | None = None,
    rcon_password: str | None = None,
) -> FactorioServerInfo:
    if not rcon_password:
        return FactorioServerInfo(
            status=ServerStatus.UNKNOWN,
            error_message="Factorio needs RCON: set the server's RCON port and password.",
        )
    try:
        (version, players, name, description, max_players, tags,
         public, verification, commands, game_time, evolution, seed) = await rcon_execute(
            address, rcon_port or 27015, rcon_password, COMMANDS
        )
    except Exception as exc:
        return info_from_exception(FactorioServerInfo, exc)

    player_list = _players(players)
    max_players = max_players.strip()
    tag_list = [tag for t in _after_colon(tags).split(",") if (tag := t.strip())]

    return FactorioServerInfo(
        status=ServerStatus.ONLINE,
        version=version.strip() or None,
        server_name=_after_colon(name) or None,
        description=_after_colon(description) or None,
        players_online=len(player_list),
        players_max=(int(max_players) or None) if max_players.isdigit() else None,  # 0 means unlimited
        player_list=player_list or None,
        tags=tag_list or None,
        public=_flag(public),
        require_user_verification=_flag(verification),
        allow_commands=_after_colon(commands) or None,
        game_time=game_time.strip() or None,
        evolution={surface: float(value) for surface, value in EVOLUTION_RE.findall(evolution)} or None,
        seed=seed.strip() or None,
    )

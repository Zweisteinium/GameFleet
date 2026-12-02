"""Generic Steam / Source query (A2S) used by most Steam dedicated servers."""
import asyncio

import a2s

from gamefleet_backend.models.server_info import ServerStatus, SteamServerInfo
from .common import QUERY_TIMEOUT, info_from_exception


async def query_a2s(address: str, query_port: int) -> tuple:
    """A2S_INFO, then A2S_RULES and A2S_PLAYER at once. Those two are None when they fail."""
    target = (address, query_port)
    info = await a2s.ainfo(target, timeout=QUERY_TIMEOUT)
    extras = await asyncio.gather(
        a2s.arules(target, timeout=QUERY_TIMEOUT), a2s.aplayers(target, timeout=QUERY_TIMEOUT), return_exceptions=True
    )
    rules, players = (None if isinstance(result, BaseException) else result for result in extras)
    return info, rules, players


def clean_text(text: str | None) -> str | None:
    """Strip control characters some servers prepend to their names for sorting tricks."""
    if text is None:
        return None
    return "".join(ch for ch in text if ch >= " ").strip() or None


def player_names(players) -> list[str] | None:
    if players is None:
        return None
    return [name for p in players if (name := clean_text(p.name))]


async def get_steam_server_info(address: str, query_port: int) -> SteamServerInfo:
    try:
        info, rules, players = await query_a2s(address, query_port)
    except Exception as exc:
        return info_from_exception(SteamServerInfo, exc)

    return SteamServerInfo(
        status=ServerStatus.ONLINE,
        latency=info.ping * 1000,
        version=info.version or None,
        server_name=clean_text(info.server_name),
        map_name=info.map_name or None,
        password_protected=info.password_protected,
        anti_cheat_enabled=info.vac_enabled,
        players_online=info.player_count,
        players_max=info.max_players,
        player_list=player_names(players),
        game=info.game or None,
        app_id=info.game_id or info.app_id or None,
        folder=info.folder or None,
        protocol=info.protocol,
        bot_count=info.bot_count,
        server_type=info.server_type,
        platform=info.platform,
        keywords=info.keywords or None,
        rules=rules or None,
    )

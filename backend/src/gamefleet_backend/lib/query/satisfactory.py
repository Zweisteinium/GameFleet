"""Satisfactory: the dedicated server's HTTPS API, as an anonymous client."""
import asyncio
from typing import Any

import aiohttp

from gamefleet_backend.models.server_info import SatisfactoryServerInfo, ServerStatus
from .common import info_from_exception


class APIError(Exception):
    """An error the server API answered with."""


async def _call(session: aiohttp.ClientSession, url: str, function: str, data: dict | None = None,
                token: str | None = None) -> dict[str, Any]:
    payload = {"function": function} if data is None else {"function": function, "data": data}
    headers = {"Authorization": f"Bearer {token}"} if token else None
    # Dedicated servers use a self-signed certificate.
    async with session.post(url, json=payload, headers=headers, ssl=False) as response:
        if response.status == 204:
            return {}
        body = await response.json(content_type=None)
        if response.status != 200 or body.get("errorCode"):
            raise APIError(f"{body.get('errorCode')}: {body.get('errorMessage')}")
        return body["data"]


async def get_satisfactory_server_info(address: str, port: int = 7777) -> SatisfactoryServerInfo:
    url = f"https://{address}:{port}/api/v1"
    try:
        async with asyncio.timeout(15), aiohttp.ClientSession() as session:
            login = await _call(session, url, "PasswordlessLogin", {"MinimumPrivilegeLevel": "Client"})
            token = login["authenticationToken"]
            state = (await _call(session, url, "QueryServerState", token=token))["serverGameState"]
    except APIError as exc:
        return SatisfactoryServerInfo(status=ServerStatus.UNKNOWN, error_message=f"Server API error: {exc}")
    except Exception as exc:
        return info_from_exception(SatisfactoryServerInfo, exc)

    return SatisfactoryServerInfo(
        status=ServerStatus.ONLINE,
        players_online=state["numConnectedPlayers"],
        players_max=state["playerLimit"],
        game_mode=state.get("gamePhase"),
        session_name=state["activeSessionName"],
        tech_tier=state["techTier"],
        game_phase=state["gamePhase"],
        total_game_duration=state["totalGameDuration"],
        avg_tick_rate=state["averageTickRate"],
        is_paused=state.get("isGamePaused"),
    )

"""Game artwork (poster and hero banner), downloaded once into a disk cache."""
import asyncio
import os
import time
from pathlib import Path

import aiohttp

from gamefleet_backend.models.game_server_type import GameServerType

STEAM_CDN = "https://cdn.cloudflare.steamstatic.com/steam/apps"

STEAM_APP_IDS: dict[GameServerType, int] = {
    GameServerType.factorio: 427520,
    GameServerType.satisfactory: 526870,
    GameServerType.ark_ase: 346110,
    GameServerType.ark_asa: 2399830,
    GameServerType.valheim: 892970,
    GameServerType.rust: 252490,
    GameServerType.seven_days_to_die: 251570,
    GameServerType.palworld: 1623730,
    GameServerType.project_zomboid: 108600,
    GameServerType.enshrouded: 1203620,
    GameServerType.v_rising: 1604030,
    GameServerType.conan_exiles: 440900,
    GameServerType.dayz: 221100,
    GameServerType.counter_strike: 730,
    GameServerType.team_fortress_2: 440,
    GameServerType.garrys_mod: 4000,
    GameServerType.unturned: 304930,
    GameServerType.left_4_dead_2: 550,
    GameServerType.squad: 393380,
    GameServerType.insurgency_sandstorm: 581320,
    GameServerType.mordhau: 629760,
    GameServerType.arma_reforger: 1874880,
    GameServerType.soulmask: 2646460,
    GameServerType.abiotic_factor: 427410,
    GameServerType.space_engineers: 244850,
    GameServerType.the_forest: 242760,
    GameServerType.sons_of_the_forest: 1326470,
}

# Games without a Steam page. Games in neither table have no artwork (the frontend shows a fallback).
CUSTOM_ASSETS: dict[GameServerType, dict[str, str]] = {
    GameServerType.minecraft: {
        "poster": "https://minecraft.wiki/images/Grass_Block_JE7_BE6.png",
        "hero": "https://minecraft.wiki/images/Trails_%26_Tales_key_art.jpg",
    },
    GameServerType.minecraft_bedrock: {
        "poster": "https://minecraft.wiki/images/Bedrock_JE2_BE2.png",
        "hero": "https://minecraft.wiki/images/Trails_%26_Tales_key_art.jpg",
    },
}

ASSET_KINDS = {"poster": "library_600x900.jpg", "hero": "library_hero.jpg"}  # file names on the Steam CDN
CACHE_DIR = Path(os.getenv("ASSET_CACHE_DIR", "data/assets"))
RETRY_FAILED_AFTER = 3600  # seconds
HTTP_TIMEOUT = aiohttp.ClientTimeout(total=20)

_failed: dict[Path, float] = {}
_locks: dict[Path, asyncio.Lock] = {}


def asset_url(game: GameServerType, kind: str) -> str | None:
    if game in CUSTOM_ASSETS:
        return CUSTOM_ASSETS[game].get(kind)
    if (app_id := STEAM_APP_IDS.get(game)) and kind in ASSET_KINDS:
        return f"{STEAM_CDN}/{app_id}/{ASSET_KINDS[kind]}"
    return None


async def get_asset_path(game: GameServerType, kind: str) -> Path | None:
    """The cached file, downloaded on first use. None if there is none."""
    if (url := asset_url(game, kind)) is None:
        return None
    extension = ".png" if url.lower().endswith(".png") else ".jpg"
    path = CACHE_DIR / f"{game.value}_{kind}{extension}"
    if path.exists():
        return path
    if _failed.get(path, 0) > time.monotonic():
        return None
    async with _locks.setdefault(path, asyncio.Lock()):
        if path.exists():
            return path
        try:
            async with (aiohttp.ClientSession(timeout=HTTP_TIMEOUT) as session,
                        session.get(url, headers={"User-Agent": "GameFleet/0.3"}) as response):
                response.raise_for_status()
                data = await response.read()
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(path.suffix + ".part")
            tmp.write_bytes(data)
            tmp.replace(path)
            return path
        except Exception:
            _failed[path] = time.monotonic() + RETRY_FAILED_AFTER
            return None

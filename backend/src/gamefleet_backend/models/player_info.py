from typing import Literal, Optional

from pydantic import BaseModel, Field

PlayerListName = Literal["whitelist", "ops", "banned"]


class PlayerEntry(BaseModel):
    name: str
    uuid: Optional[str] = None
    level: Optional[int] = None  # operators: permission level
    reason: Optional[str] = None  # bans
    created: Optional[str] = None  # bans, as the server wrote it
    expires: Optional[str] = None  # bans: "forever" or a date


class PlayerLists(BaseModel):
    """whitelist.json, ops.json and banned-players.json of a Minecraft (Java) server: the files are the
    source of truth, in-game commands and this page change the same lists."""
    supported: bool
    reason: Optional[str] = None
    # Changes go through the server console (RCON) while it runs, so they apply at once; else into the files.
    running: bool = False
    whitelist_enabled: Optional[bool] = None  # white-list in server.properties
    whitelist: list[PlayerEntry] = []
    ops: list[PlayerEntry] = []
    banned: list[PlayerEntry] = []
    # Container variables that rewrite the lists on start (WHITELIST, OPS, ...): what happens to changes here.
    warnings: list[str] = []


class PlayerChange(BaseModel):
    list: PlayerListName
    action: Literal["add", "remove"]
    # Java Edition account names: letters, digits and underscore.
    name: str = Field(pattern=r"^[A-Za-z0-9_]{1,16}$")

"""Stored security state of the logins: second factor, sessions, invited users (db/models/user_security.py)."""
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlmodel import delete, select

from gamefleet_backend.db.models.user_security import UserSecurity
from gamefleet_backend.db.session import async_session

# Every request checks its token against sessions_valid_after and, for an invited user, the password hash. Both
# are cached briefly: changes made here apply at once, those from the command line within CACHE_SECONDS.
CACHE_SECONDS = 10
MAX_CACHED = 1000
_cache: dict[str, tuple[int, str | None, float]] = {}


def _remember(row: UserSecurity) -> None:
    if len(_cache) >= MAX_CACHED:
        _cache.clear()  # tokens can name any user
    _cache[row.username] = (row.sessions_valid_after, row.password_hash, time.monotonic())


async def _cached(username: str) -> tuple[int, str | None]:
    if (hit := _cache.get(username)) and time.monotonic() - hit[2] < CACHE_SECONDS:
        return hit[0], hit[1]
    row = await get(username)
    _remember(row)
    return row.sessions_valid_after, row.password_hash


async def valid_after(username: str) -> int:
    """Session tokens of this user issued before this moment (milliseconds) are refused."""
    return (await _cached(username))[0]


async def password_hash(username: str) -> str | None:
    """The password hash of an invited user who accepted the invite. None for anyone else."""
    return (await _cached(username))[1]


async def get(username: str) -> UserSecurity:
    async with async_session() as session:
        return await session.get(UserSecurity, username) or UserSecurity(username=username)


async def find_invite(invite_hash: str) -> UserSecurity | None:
    async with async_session() as session:
        return await session.scalar(select(UserSecurity).where(UserSecurity.invite_hash == invite_hash))


async def all_rows() -> list[UserSecurity]:
    async with async_session() as session:
        return list(await session.scalars(select(UserSecurity).order_by(UserSecurity.username)))


async def remove(username: str) -> bool:
    """Forget the user entirely: password, authenticator, invite. Whether there was a row."""
    async with async_session.begin() as session:
        result = await session.execute(delete(UserSecurity).where(UserSecurity.username == username))
    _cache.pop(username, None)
    return result.rowcount > 0


@asynccontextmanager
async def locked(username: str) -> AsyncIterator[UserSecurity]:
    """The user's row (new if missing), locked until the block ends and then saved, so two requests with the
    same one-time code cannot both succeed."""
    async with async_session.begin() as session:
        if (row := await session.get(UserSecurity, username, with_for_update=True)) is None:
            session.add(row := UserSecurity(username=username))
        yield row
    _remember(row)

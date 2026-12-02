import asyncio
import socket
from typing import Type, TypeVar

from gamefleet_backend.models.server_info import BaseServerInfo, ServerStatus

T = TypeVar("T", bound=BaseServerInfo)

QUERY_TIMEOUT = 5.0


def info_from_exception(cls: Type[T], exc: BaseException) -> T:
    """Map a query exception to an OFFLINE/UNKNOWN info object with a readable message."""
    # mcstatus tries both Bedrock transports at once and raises a group when both fail: report the most telling one.
    while isinstance(exc, BaseExceptionGroup) and exc.exceptions:
        exc = next((e for e in exc.exceptions if not isinstance(e, TimeoutError)), exc.exceptions[0])
    if isinstance(exc, (asyncio.TimeoutError, TimeoutError, socket.timeout)):
        return cls(status=ServerStatus.OFFLINE, error_message="Connection timed out")
    if isinstance(exc, (ConnectionRefusedError, ConnectionResetError, OSError)):
        return cls(status=ServerStatus.OFFLINE, error_message=f"Server is offline or unreachable ({exc})".strip())
    return cls(status=ServerStatus.UNKNOWN, error_message=f"{type(exc).__name__}: {exc}")

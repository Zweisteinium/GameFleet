from gamefleet_backend.models.server_info import BaseServerInfo, ServerStatus

QUERY_TIMEOUT = 5.0


def info_from_exception[T: BaseServerInfo](cls: type[T], exc: BaseException) -> T:
    """OFFLINE for timeouts and network errors, UNKNOWN for anything else."""
    # mcstatus queries both Bedrock transports at once and raises a group when both fail: report the most telling one.
    while isinstance(exc, BaseExceptionGroup):
        exc = next((e for e in exc.exceptions if not isinstance(e, TimeoutError)), exc.exceptions[0])
    if isinstance(exc, TimeoutError):
        return cls(status=ServerStatus.OFFLINE, error_message="Connection timed out")
    if isinstance(exc, OSError):
        return cls(status=ServerStatus.OFFLINE, error_message=f"Server is offline or unreachable ({exc})")
    return cls(status=ServerStatus.UNKNOWN, error_message=f"{type(exc).__name__}: {exc}")

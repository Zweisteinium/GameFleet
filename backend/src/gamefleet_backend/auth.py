"""Dashboard sign-in: a password, then a code from an authenticator app.

Users come from GAMEFLEET_USERS (``name:password,...``, plain or scrypt hashes from ``python -m
gamefleet_backend.auth hash``) or are invited from the command line into the database. There is no registration.
An invite is a one-time link whose holder chooses a password and sets up an authenticator. Both take effect with
the first confirmed code. Inviting an invited user again replaces both.

The password yields a short-lived challenge, a code turns it into a session token. A user without an authenticator
sets one up in that step and gets single-use recovery codes. A lost one is reset on the host (``reset-2fa``).
Tokens are stateless HMACs keyed by GAMEFLEET_SECRET, the user and their password entry, so a new password ends
the user's sessions. "sign out everywhere" stores a cut-off time.

Visitors without a token see only public servers. Without configured users nobody can sign in: development mode
then opens everything, production stays read-only.
"""
import asyncio
import base64
import getpass
import hashlib
import hmac
import ipaddress
import json
import logging
import os
import re
import secrets
import sys
import time
import weakref
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from gamefleet_backend import totp
from gamefleet_backend.db.models.user_security import UserSecurity
from gamefleet_backend.services import account_service
from gamefleet_backend.settings import DEV

log = logging.getLogger(__name__)

SESSION_HOURS = int(os.getenv("GAMEFLEET_SESSION_HOURS", "24"))
TOKEN_TTL = SESSION_HOURS * 3600
CHALLENGE_TTL = 300  # seconds between the password and the code
ENROLL_TTL = 600  # seconds to scan the QR code and confirm it
DOWNLOAD_TTL = 600
INVITE_HOURS = 24
PASSWORD_MIN_LENGTH = 10  # for passwords chosen on the invite page
# Invited user names. GAMEFLEET_USERS is looser for compatibility.
INVITE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,31}")
# Only used to print complete invite links.
PUBLIC_URL = os.getenv("GAMEFLEET_URL", "").strip().rstrip("/")
HASH_PREFIX = "scrypt$"
SCRYPT = {"n": 2**14, "r": 8, "p": 1}

# Token kinds. The kind is signed and part of the key, so one kind never passes for another. INVITE is the
# enrollment challenge of the invite page.
SESSION, CHALLENGE, ENROLL, INVITE = "s", "mfa", "enroll", "invite"


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _mac(key: bytes, data: bytes) -> bytes:
    return hmac.digest(key, data, "sha256")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{HASH_PREFIX}{_b64(salt)}${_b64(hashlib.scrypt(password.encode(), salt=salt, **SCRYPT))}"


def verify_password(password: str, stored: str) -> bool:
    """Check against a hash from `hash_password`."""
    if not stored.startswith(HASH_PREFIX):
        return False
    try:
        salt, digest = stored.removeprefix(HASH_PREFIX).split("$", 1)
        return hmac.compare_digest(hashlib.scrypt(password.encode(), salt=_unb64(salt), **SCRYPT), _unb64(digest))
    except ValueError:
        return False


def _load_users() -> dict[str, str]:
    users: dict[str, str] = {}
    for index, entry in enumerate(os.getenv("GAMEFLEET_USERS", "").split(","), 1):
        if not (entry := entry.strip()):
            continue
        name, sep, password = entry.partition(":")
        name = name.strip()
        # Entries are logged by position only: a password containing ',' splits into pieces.
        if not sep or not name or not password:
            log.warning("Ignoring malformed GAMEFLEET_USERS entry %d (expected name:password)", index)
        elif "|" in name or len(name) > 100:
            log.warning("Ignoring GAMEFLEET_USERS entry %d: names must not contain | or exceed 100 characters", index)
        else:
            users[name] = password
    return users


USERS = _load_users()
AUTH_ENABLED = bool(USERS)
# Without users nobody can sign in. Only development mode then treats everyone as an admin.
OPEN_ACCESS = not AUTH_ENABLED and DEV
PLAIN_PASSWORDS = sorted(name for name, stored in USERS.items() if not stored.startswith(HASH_PREFIX))
# Plain passwords are checked against a hash made at startup, so every check costs the same scrypt time and a
# wrong user name cannot be told apart from a wrong password.
_CHECK = {name: stored if stored.startswith(HASH_PREFIX) else hash_password(stored) for name, stored in USERS.items()}
_DUMMY_HASH = hash_password(secrets.token_hex(8))

_secret = os.getenv("GAMEFLEET_SECRET")
SECRET_GENERATED = not _secret
SECRET = (_secret or secrets.token_urlsafe(32)).encode()


class ConfigurationError(RuntimeError):
    pass


def log_startup_state() -> None:
    """Called by the app on startup, not at import, so the CLI stays quiet."""
    if OPEN_ACCESS:
        log.warning("GAMEFLEET_USERS is not set: the dashboard and API are open to anyone who can reach them")
        return
    if not AUTH_ENABLED:
        log.error("GAMEFLEET_USERS is not set: nobody can log in, "
                  "the dashboard is read-only until users are configured")
        return
    if SECRET_GENERATED:
        # The secret also derives the authenticator keys: a new one on every start would lock everyone out.
        if not DEV:
            raise ConfigurationError("GAMEFLEET_SECRET must be set when GAMEFLEET_USERS is: it signs logins and "
                                     "derives the two-factor keys (generate one with: openssl rand -hex 32)")
        log.warning("GAMEFLEET_SECRET is not set; logins and authenticators will not survive a restart")
    elif len(SECRET) < 32:
        log.warning("GAMEFLEET_SECRET is short; use at least 32 random characters (openssl rand -hex 32)")
    if PLAIN_PASSWORDS:
        log.warning("Plain-text password in GAMEFLEET_USERS for %s; store an scrypt hash instead (make hash)",
                    ", ".join(PLAIN_PASSWORDS))
    log.info("Authentication with two factors enabled for %d user(s)", len(USERS))


@dataclass(frozen=True, slots=True)
class User:
    name: str


def _key(*parts: str) -> bytes:
    return _mac(SECRET, "|".join(parts).encode())


async def _binding(kind: str, username: str) -> str | None:
    """What a token is bound to. When it changes, the token dies. None for nobody. Invite challenges are bound
    to the open invite (using or replacing it ends them), all other tokens to the user's password entry."""
    if kind == INVITE:
        row = await account_service.get(username)
        return row.invite_hash if row.invite_hash and row.invite_expires > time.time() else None
    return USERS[username] if username in USERS else await account_service.password_hash(username)


def totp_key(username: str, nonce: str) -> bytes:
    """Derived, never stored (see UserSecurity.totp_nonce)."""
    return _key("totp", username, nonce)[:20]


def recovery_hash(username: str, code: str) -> str:
    return _mac(_key("recovery", username), totp.normalize_recovery(code).encode()).hex()


def now_ms() -> int:
    return time.time_ns() // 1_000_000


async def _sign(kind: str, username: str, fields: list[str], ttl: int) -> tuple[str, int]:
    if (binding := await _binding(kind, username)) is None:
        raise ValueError(f"No user {username!r} to sign a token for")
    expires_at = int(time.time()) + ttl
    payload = "|".join([kind, username, *fields, str(expires_at)]).encode()
    return f"{_b64(payload)}.{_b64(_mac(_key('token', kind, username, binding), payload))}", expires_at


async def _open(token: str, *kinds: str) -> tuple[str, str, list[str]] | None:
    """(kind, user name, fields) of a valid, unexpired token of one of these kinds."""
    try:
        payload_b64, signature_b64 = token.split(".", 1)
        payload, signature = _unb64(payload_b64), _unb64(signature_b64)
        kind, username, *fields, expires_at = payload.decode().split("|")
        if kind not in kinds or int(expires_at) < time.time():
            return None
    except ValueError:
        return None
    binding = await _binding(kind, username)
    if binding is None or not hmac.compare_digest(_mac(_key("token", kind, username, binding), payload), signature):
        return None
    return kind, username, fields


async def create_token(username: str) -> tuple[str, int]:
    """A session token. It carries its issue time, which "sign out everywhere" compares against."""
    return await _sign(SESSION, username, [str(now_ms())], TOKEN_TTL)


async def verify_token(token: str) -> User | None:
    if (opened := await _open(token, SESSION)) is None:
        return None
    _, username, fields = opened
    try:
        issued = int(fields[0])
    except IndexError, ValueError:
        return None
    return User(username) if issued >= await account_service.valid_after(username) else None


async def create_challenge(username: str) -> tuple[str, int]:
    """Proof of the right password for a few minutes, to be completed with a code."""
    return await _sign(CHALLENGE, username, [], CHALLENGE_TTL)


async def create_enrollment(username: str, kind: str = ENROLL) -> tuple[str, int, str]:
    """A challenge for setting up an authenticator: (token, expiry, nonce of the new key). ENROLL after the
    password of a user without one, INVITE on the invite page."""
    nonce = secrets.token_hex(16)
    token, expires_at = await _sign(kind, username, [nonce], ENROLL_TTL)
    return token, expires_at, nonce


async def open_challenge(token: str) -> tuple[str, str, str | None] | None:
    """(kind, user name, nonce of an enrollment) of a valid challenge token."""
    if (opened := await _open(token, CHALLENGE, ENROLL, INVITE)) is None:
        return None
    kind, username, fields = opened
    if kind == CHALLENGE:
        return (kind, username, None) if not fields else None
    return (kind, username, fields[0]) if len(fields) == 1 else None


def create_download_token(server_id: str, path: str) -> tuple[str, int]:
    """A short-lived link token for one backup of one server. Session tokens must stay out of URLs and logs."""
    expires_at = int(time.time()) + DOWNLOAD_TTL
    payload = f"dl|{server_id}|{expires_at}|{path}".encode()
    return f"{_b64(payload)}.{_b64(_mac(_key('download'), payload))}", expires_at


def verify_download_token(token: str, server_id: str, path: str) -> bool:
    try:
        payload_b64, signature_b64 = token.split(".", 1)
        payload = _unb64(payload_b64)
        if not hmac.compare_digest(_mac(_key("download"), payload), _unb64(signature_b64)):
            return False
        kind, token_server, expires_at, token_path = payload.decode().split("|", 3)
        return kind == "dl" and token_server == server_id and token_path == path and int(expires_at) >= time.time()
    except ValueError:
        return False


class AlreadyEnrolled(Exception):
    """An enrollment challenge of a user who has set up an authenticator meanwhile."""


def _new_recovery_codes(username: str) -> tuple[list[str], str]:
    codes = [totp.recovery_code() for _ in range(totp.RECOVERY_COUNT)]
    return codes, json.dumps([recovery_hash(username, c) for c in codes])


async def check_second_factor(username: str, code: str, allow_recovery: bool = True) -> bool:
    """Accept a current authenticator code (once) or an unused recovery code (which is used up)."""
    text = code.strip().replace(" ", "")
    async with account_service.locked(username) as row:
        if not row.totp_nonce:
            return False
        if totp.is_code(text):
            if (step := totp.match(totp_key(username, row.totp_nonce), text, row.totp_last_step)) is None:
                return False
            row.totp_last_step = step
            return True
        if not allow_recovery:
            return False
        stored = json.loads(row.recovery_codes or "[]")
        # Plain membership is fine: the codes are compared as HMACs, which a guesser cannot steer.
        if (digest := recovery_hash(username, text)) not in stored:
            return False
        stored.remove(digest)
        row.recovery_codes = json.dumps(stored)
        log.warning("User %r signed in with a recovery code; %d left", username, len(stored))
        return True


async def enroll(username: str, nonce: str, code: str) -> list[str] | None:
    """Store the authenticator after its first code: the recovery codes, None for a wrong code. Ends every
    earlier session of the user, all made without a second factor."""
    async with account_service.locked(username) as row:
        if row.totp_nonce:
            raise AlreadyEnrolled
        if (step := totp.match(totp_key(username, nonce), code, 0)) is None:
            return None
        codes, hashes = _new_recovery_codes(username)
        row.totp_nonce, row.totp_last_step, row.recovery_codes = nonce, step, hashes
        row.sessions_valid_after = now_ms()
    log.info("User %r set up an authenticator", username)
    return codes


async def renew_recovery_codes(username: str, code: str) -> list[str] | None:
    """Replace the recovery codes. Needs a current authenticator code, a recovery code is not enough."""
    if not await check_second_factor(username, code, allow_recovery=False):
        return None
    codes, hashes = _new_recovery_codes(username)
    async with account_service.locked(username) as row:
        row.recovery_codes = hashes
    return codes


async def security_state(username: str) -> tuple[bool, int]:
    """(authenticator set up, unused recovery codes)."""
    row = await account_service.get(username)
    return row.totp_nonce is not None, len(json.loads(row.recovery_codes or "[]"))


async def sign_out_everywhere(username: str) -> None:
    async with account_service.locked(username) as row:
        row.sessions_valid_after = now_ms()
    log.info("User %r ended all sessions", username)


class InviteError(Exception):
    """An invite that cannot be created or used, or a password the invite page refuses. The message is meant
    for the person in front of it."""


def _invite_hash(token: str) -> str:
    return _mac(_key("invite"), token.encode()).hex()


def invite_link(token: str) -> str:
    # Browsers do not send the part after '#', so the token stays out of proxy and access logs.
    return f"{PUBLIC_URL}/invite#{token}"


async def create_invite(username: str) -> tuple[str, int]:
    """A one-time invite for a new user, or a new password and authenticator for an invited one: (token for
    the link, expiry). Replaces any open invite of that user."""
    if not INVITE_NAME.fullmatch(username):
        raise InviteError("Names are 1-32 letters, digits, '.', '_' or '-', starting with a letter or digit")
    if username in USERS:
        raise InviteError(f"{username!r} is configured in GAMEFLEET_USERS; change the password there")
    token = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + INVITE_HOURS * 3600
    async with account_service.locked(username) as row:
        row.invite_hash, row.invite_expires, row.invite_password = _invite_hash(token), expires_at, None
    log.info("Invite for user %r created, valid for %d h", username, INVITE_HOURS)
    return token, expires_at


async def open_invite(token: str) -> tuple[str, int] | None:
    """(user name, expiry) of an open invite. None for an unknown, used or expired one."""
    if not token or len(token) > 200:
        return None
    row = await account_service.find_invite(_invite_hash(token))
    if row is None or row.invite_expires <= time.time():
        return None
    return row.username, row.invite_expires


def password_problem(username: str, password: str) -> str | None:
    if len(password) < PASSWORD_MIN_LENGTH:
        return f"Use at least {PASSWORD_MIN_LENGTH} characters."
    if password.strip().lower() == username.lower():
        return "The password must not be the user name."
    return None


async def accept_invite(token: str, password: str) -> tuple[str, str, int, str] | None:
    """First step on the invite page: keep the chosen password until the authenticator is confirmed and return
    (user name, INVITE challenge, its expiry, nonce of the new key). None for an unusable invite, InviteError
    for a refused password."""
    if (opened := await open_invite(token)) is None:
        return None
    username, _ = opened
    if problem := password_problem(username, password):
        raise InviteError(problem)
    hashed = await asyncio.to_thread(hash_password, password)
    digest = _invite_hash(token)
    async with account_service.locked(username) as row:
        if row.invite_hash != digest or row.invite_expires <= time.time():
            return None
        row.invite_password = hashed
    challenge, expires_at, nonce = await create_enrollment(username, INVITE)
    return username, challenge, expires_at, nonce


async def finish_invite(username: str, nonce: str, code: str) -> list[str] | None:
    """Last step on the invite page, the first code of the new authenticator: sets password and authenticator,
    closes the invite and ends earlier sessions. The recovery codes, None for a wrong code. InviteError when the
    invite was used, replaced or has expired meanwhile."""
    async with account_service.locked(username) as row:
        if not row.invite_hash or row.invite_expires <= time.time() or not row.invite_password:
            raise InviteError("This invite has expired or was already used.")
        if (step := totp.match(totp_key(username, nonce), code, 0)) is None:
            return None
        codes, hashes = _new_recovery_codes(username)
        row.password_hash, row.invite_password = row.invite_password, None
        row.invite_hash, row.invite_expires = None, 0
        row.totp_nonce, row.totp_last_step, row.recovery_codes = nonce, step, hashes
        row.sessions_valid_after = now_ms()
    log.info("User %r accepted the invite and set up an authenticator", username)
    return codes


_turns: weakref.WeakValueDictionary[tuple[str, str], asyncio.Lock] = weakref.WeakValueDictionary()


def in_turn(scope: str, key: str) -> asyncio.Lock:
    """Run the attempts of one client or user one at a time. A limit is checked before an await and counted
    after it, so parallel requests would otherwise all pass the check. Unused locks drop out of the table."""
    return _turns.setdefault((scope, key), asyncio.Lock())


# Failed sign-ins per client address: (count, window start). Slows down guessing without a database.
LOGIN_ATTEMPTS = int(os.getenv("GAMEFLEET_LOGIN_ATTEMPTS", "10"))
LOGIN_WINDOW = 600  # seconds
MAX_TRACKED = 10000
_failures: dict[str, tuple[int, float]] = {}


def login_blocked(client: str) -> int:
    """Seconds the client has to wait before another attempt, 0 when it may try."""
    now = time.time()
    count, since = _failures.get(client, (0, 0.0))
    if now - since > LOGIN_WINDOW:
        _failures.pop(client, None)
        return 0
    return int(since + LOGIN_WINDOW - now) + 1 if count >= LOGIN_ATTEMPTS else 0


def login_failed(client: str) -> None:
    now = time.time()
    count, since = _failures.get(client, (0, 0.0))
    if now - since > LOGIN_WINDOW:
        count, since = 0, now
    _failures[client] = (count + 1, since)
    if len(_failures) > MAX_TRACKED:
        # Bound what a flood of addresses can take: drop expired entries, then the oldest.
        for key in [k for k, (_, start) in _failures.items() if now - start > LOGIN_WINDOW]:
            del _failures[key]
        while len(_failures) > MAX_TRACKED:
            del _failures[next(iter(_failures))]


def login_succeeded(client: str) -> None:
    _failures.pop(client, None)


# Wrong codes per user once the password was right: (failures, locked until, lockouts so far). Each lockout
# doubles the next, so someone who has the password cannot keep guessing codes at a steady rate.
FACTOR_ATTEMPTS = 5
FACTOR_LOCK = 900  # seconds, for the first lockout
FACTOR_LOCK_MAX = 86400
_factor_failures: dict[str, tuple[int, float, int]] = {}


def factor_blocked(username: str) -> int:
    now = time.time()
    _, until, _ = _factor_failures.get(username, (0, 0.0, 0))
    return int(until - now) + 1 if until > now else 0


def factor_failed(username: str) -> None:
    failures, until, lockouts = _factor_failures.get(username, (0, 0.0, 0))
    failures += 1
    log.warning("Wrong second factor for user %r (the password was right)", username)
    if failures >= FACTOR_ATTEMPTS:
        lockouts += 1
        lock = min(FACTOR_LOCK * 2 ** (lockouts - 1), FACTOR_LOCK_MAX)
        until, failures = time.time() + lock, 0
        log.warning("Second factor of user %r locked for %d s after repeated wrong codes", username, lock)
    _factor_failures[username] = (failures, until, lockouts)


def factor_succeeded(username: str) -> None:
    _factor_failures.pop(username, None)


# The frontend forwards the browser's address in this header. It is believed only from the frontend container
# (GAMEFLEET_FRONTEND_HOST, resolved through Docker's DNS), so nobody else can use it to dodge the limit.
CLIENT_HEADER = "x-gamefleet-client"
FRONTEND_HOSTS = [h.strip() for h in os.getenv("GAMEFLEET_FRONTEND_HOST", "frontend").split(",") if h.strip()]
_frontend: tuple[frozenset[str], float] = (frozenset(), 0.0)


async def _frontend_addresses() -> frozenset[str]:
    global _frontend
    addresses, resolved_at = _frontend
    if time.monotonic() - resolved_at < 60:
        return addresses
    found: set[str] = set()
    loop = asyncio.get_running_loop()
    for host in FRONTEND_HOSTS:
        try:
            found.update(info[4][0] for info in await loop.getaddrinfo(host, None))
        except OSError:
            pass
    _frontend = (frozenset(found), time.monotonic())
    return _frontend[0]


async def client_address(request: Request) -> str:
    peer = request.client.host if request.client else "unknown"
    if (claimed := request.headers.get(CLIENT_HEADER)) and peer in await _frontend_addresses():
        try:
            return str(ipaddress.ip_address(claimed.strip()))
        except ValueError:
            pass
    return peer


def limit_key(address: str) -> str:
    """IPv6 clients usually own a whole /64, so they are limited as one."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if ip.version == 4:
        return str(ip)
    if ip.ipv4_mapped is not None:
        return str(ip.ipv4_mapped)
    return str(ipaddress.ip_network(f"{ip}/64", strict=False))


async def authenticate(username: str, password: str) -> User | None:
    """Check a password. Scrypt runs in a thread so it does not block other requests."""
    stored = _CHECK.get(username)
    if stored is None and username and "|" not in username and len(username) <= 100:
        stored = await account_service.password_hash(username)
    if stored is None:
        # Burn comparable time so a missing user cannot be told apart from a wrong password.
        await asyncio.to_thread(verify_password, password, _DUMMY_HASH)
        return None
    return User(username) if await asyncio.to_thread(verify_password, password, stored) else None


_bearer = HTTPBearer(auto_error=False)


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"})


async def optional_user(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> User | None:
    """The signed-in user, None for a visitor. A token that is sent but rejected is a 401, never a silent
    downgrade to public mode, so clients notice that their session ended."""
    if not AUTH_ENABLED or credentials is None:
        return None
    if (user := await verify_token(credentials.credentials)) is None:
        raise _unauthorized()
    return user


OptionalUser = Annotated[User | None, Depends(optional_user)]


async def is_admin(user: OptionalUser) -> bool:
    """Whether the caller may see and change everything: any signed-in user, or everyone in a development
    setup without users."""
    return OPEN_ACCESS or user is not None


async def current_user(user: OptionalUser) -> User | None:
    """Require a sign-in. None only for the open access of a development setup without users."""
    if user is None and not OPEN_ACCESS:
        raise _unauthorized()
    return user


CurrentUser = Annotated[User | None, Depends(current_user)]


async def download_user(server_id: str, path: str, user: OptionalUser, dl: str | None = None) -> User | None:
    """`current_user` for links the browser opens itself (file downloads), which cannot carry a header: a
    download token from `create_download_token` for this very server and path is accepted instead."""
    if user is None and dl is not None and AUTH_ENABLED:
        if not verify_download_token(dl, server_id, path):
            raise _unauthorized()
        return User("download")
    return await current_user(user)


USAGE = f"""usage:
  python -m gamefleet_backend.auth invite <user>       one-time link (valid {INVITE_HOURS} h) with which a new user chooses
                                                     a password and sets up an authenticator; for an invited
                                                     user it replaces both
  python -m gamefleet_backend.auth users               all users with their authenticator and invite state
  python -m gamefleet_backend.auth remove-user <user>  delete an invited user; their sessions end
  python -m gamefleet_backend.auth reset-2fa <user>    forget the user's authenticator and end their sessions;
                                                     the next login sets up a new one
  python -m gamefleet_backend.auth hash [password]     scrypt hash for GAMEFLEET_USERS"""


def _when(seconds: int) -> str:
    return time.strftime("%Y-%m-%d %H:%M %Z", time.localtime(seconds))


async def _cli_invite(username: str) -> int:
    if not AUTH_ENABLED or SECRET_GENERATED:
        print("Set GAMEFLEET_USERS and GAMEFLEET_SECRET first; invited users sign in next to those users.",
              file=sys.stderr)
        return 1
    try:
        token, expires_at = await create_invite(username)
    except InviteError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Invite for {username!r}, valid until {_when(expires_at)}:\n\n  {invite_link(token)}\n")
    if not PUBLIC_URL:
        print("Put the dashboard's address in front (set GAMEFLEET_URL to print the whole link).")
    print("Whoever opens it chooses the password and sets up the authenticator, so send it only to them.\n"
          "It works once; a new invite for the same name replaces it.")
    return 0


async def _cli_users() -> int:
    rows = {row.username: row for row in await account_service.all_rows()}
    names = [*USERS, *(n for n, r in rows.items() if n not in USERS and (r.password_hash or r.invite_hash))]
    if not names:
        print("No users.")
        return 0
    lines = [("NAME", "FROM", "AUTHENTICATOR", "STATE")]
    for name in names:
        row = rows.get(name) or UserSecurity(username=name)
        if name in USERS:
            source, state = "GAMEFLEET_USERS", "active"
        else:
            source = "invite"
            state = "active" if row.password_hash else "not accepted yet"
            if row.invite_hash:
                open_now = row.invite_expires > time.time()
                note = f"invite open until {_when(row.invite_expires)}" if open_now else "invite expired"
                state = f"{state}, {note}" if row.password_hash else note
        lines.append((name, source, "set up" if row.totp_nonce else "-", state))
    widths = [max(len(line[i]) for line in lines) for i in range(3)]
    for *cells, state in lines:
        print("  ".join(cell.ljust(width) for cell, width in zip(cells, widths, strict=True)) + "  " + state)
    return 0


async def _cli_remove(username: str) -> int:
    if username in USERS:
        print(f"{username!r} is configured in GAMEFLEET_USERS; remove it there.", file=sys.stderr)
        return 1
    if not await account_service.remove(username):
        print(f"No invited user {username!r}.", file=sys.stderr)
        return 1
    print(f"User {username!r} removed; their sessions end within {account_service.CACHE_SECONDS} seconds.")
    return 0


async def _cli_reset_2fa(username: str) -> int:
    if username not in USERS and not (await account_service.get(username)).password_hash:
        print(f"No user {username!r}.", file=sys.stderr)
        return 1
    async with account_service.locked(username) as row:
        row.totp_nonce, row.totp_last_step, row.recovery_codes = None, 0, "[]"
        row.sessions_valid_after = now_ms()
    print(f"Authenticator of {username!r} removed and sessions ended; the next login sets up a new one.")
    return 0


def main(argv: list[str]) -> int:
    match argv[1:]:
        case ["hash"]:
            print(hash_password(getpass.getpass("Password: ")))
            return 0
        case ["hash", password]:
            print(hash_password(password))
            return 0
        case ["invite", username]:
            return asyncio.run(_cli_invite(username))
        case ["users"]:
            return asyncio.run(_cli_users())
        case ["remove-user", username]:
            return asyncio.run(_cli_remove(username))
        case ["reset-2fa", username]:
            return asyncio.run(_cli_reset_2fa(username))
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

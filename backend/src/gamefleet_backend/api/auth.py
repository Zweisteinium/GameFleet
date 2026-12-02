from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from gamefleet_backend import auth, totp
from gamefleet_backend.settings import DEV

router = APIRouter()


class LoginRequest(BaseModel):
    username: str = Field(max_length=200)
    password: str = Field(max_length=1000)


class SecondFactorRequest(BaseModel):
    # The challenge from `login` or `acceptInvite`.
    challenge: str = Field(max_length=2000)
    # Six digits from the authenticator, or a recovery code.
    code: str = Field(max_length=40)


class LoginResult(BaseModel):
    """`totp`: send a code with the challenge to `loginSecondFactor`. `enroll`: no authenticator yet. Show
    `totp_uri` as a QR code (or `totp_secret` to type in) and send its first code with the challenge.
    `ok`: signed in with `token`. After an enrollment `recovery_codes` holds the codes, shown only this once."""
    status: Literal["ok", "totp", "enroll"]
    username: str
    token: str | None = None
    expires_at: int | None = None  # unix seconds, of the token or the challenge
    challenge: str | None = None
    totp_secret: str | None = None
    totp_uri: str | None = None
    recovery_codes: list[str] | None = None


class InviteRequest(BaseModel):
    # The part of the invite link after '#'.
    token: str = Field(max_length=200)


class InviteInfo(BaseModel):
    username: str
    expires_at: int  # unix seconds
    password_min_length: int


class AcceptInviteRequest(BaseModel):
    token: str = Field(max_length=200)
    password: str = Field(max_length=1000)


class SessionInfo(BaseModel):
    auth_enabled: bool
    username: str | None = None
    # False for a visitor in public mode. True when signed in, or for everyone in a dev setup without users.
    admin: bool
    # GAMEFLEET_DEV=true: API docs are served and the dashboard shows a banner.
    dev: bool


class SecurityInfo(BaseModel):
    totp_enabled: bool
    recovery_codes_left: int
    session_hours: int


class CodeRequest(BaseModel):
    code: str = Field(max_length=40)


class RecoveryCodes(BaseModel):
    recovery_codes: list[str]


def _too_many(wait: int, what: str) -> HTTPException:
    return HTTPException(status_code=429, detail=f"Too many {what}; try again in {max(1, round(wait / 60))} min.",
                         headers={"Retry-After": str(wait)})


async def _client(request: Request) -> str:
    return auth.limit_key(await auth.client_address(request))


def _enrollment(username: str, challenge: str, expires_at: int, nonce: str) -> LoginResult:
    key = auth.totp_key(username, nonce)
    return LoginResult(status="enroll", username=username, challenge=challenge, expires_at=expires_at,
                       totp_secret=totp.secret_text(key), totp_uri=totp.uri(key, username))


@router.post("/login", response_model=LoginResult, operation_id="login")
async def login(body: LoginRequest, request: Request):
    """First step: the password. Answers with a challenge for the second factor, never with a session.
    Ten failures from one address (an IPv6 /64) block it for ten minutes (429 with Retry-After)."""
    if not auth.AUTH_ENABLED:
        raise HTTPException(status_code=400, detail="No users are configured (GAMEFLEET_USERS is not set)")
    client = await _client(request)
    username = body.username.strip()
    async with auth.in_turn("client", client):
        if wait := auth.login_blocked(client):
            raise _too_many(wait, "failed sign-ins")
        if (user := await auth.authenticate(username, body.password)) is None:
            auth.login_failed(client)
            auth.log.warning("Failed login for user %r from %s", username, client)
            raise HTTPException(status_code=401, detail="Wrong username or password")
    enabled, _ = await auth.security_state(user.name)
    if enabled:
        challenge, expires_at = await auth.create_challenge(user.name)
        return LoginResult(status="totp", username=user.name, challenge=challenge, expires_at=expires_at)
    return _enrollment(user.name, *await auth.create_enrollment(user.name))


@router.post("/login/totp", response_model=LoginResult, operation_id="loginSecondFactor")
async def login_second_factor(body: SecondFactorRequest, request: Request):
    """Second step: a code from the authenticator (or a recovery code) for the challenge from `login`, or
    the first code of the new authenticator for the challenge from `acceptInvite`. Five wrong codes lock the
    user's second step for 15 minutes, doubling with every further lockout."""
    client = await _client(request)
    if wait := auth.login_blocked(client):
        raise _too_many(wait, "failed sign-ins")
    if (opened := await auth.open_challenge(body.challenge)) is None:
        raise HTTPException(status_code=401, detail="The sign-in has expired; enter your password again.")
    kind, username, nonce = opened
    codes = None
    async with auth.in_turn("user", username):
        if wait := auth.factor_blocked(username):
            raise _too_many(wait, "wrong codes")
        try:
            if kind == auth.CHALLENGE:
                ok = await auth.check_second_factor(username, body.code)
            else:
                finish = auth.enroll if kind == auth.ENROLL else auth.finish_invite
                ok = (codes := await finish(username, nonce, body.code)) is not None
        except auth.AlreadyEnrolled:
            raise HTTPException(status_code=409, detail="An authenticator is already set up; sign in again.")
        except auth.InviteError as error:
            raise HTTPException(status_code=410, detail=str(error))
        if not ok:
            auth.login_failed(client)
            auth.factor_failed(username)
            raise HTTPException(status_code=401, detail="Wrong code")
        auth.login_succeeded(client)
        auth.factor_succeeded(username)
    token, expires_at = await auth.create_token(username)
    return LoginResult(status="ok", username=username, token=token, expires_at=expires_at, recovery_codes=codes)


INVITE_GONE = "This invite link is not valid: it has expired, was used already or was replaced by a newer one."


async def _invite_attempt(request: Request) -> str:
    client = await _client(request)
    if wait := auth.login_blocked(client):
        raise _too_many(wait, "failed attempts")
    return client


def _invite_gone(client: str) -> HTTPException:
    auth.login_failed(client)
    return HTTPException(status_code=410, detail=INVITE_GONE)


@router.post("/invite", response_model=InviteInfo, operation_id="getInvite")
async def get_invite(body: InviteRequest, request: Request):
    """Who an invite link is for. 410 for a link that is unknown, used, replaced or expired. Such attempts
    count towards the per-address sign-in limit."""
    client = await _invite_attempt(request)
    if (opened := await auth.open_invite(body.token)) is None:
        raise _invite_gone(client)
    username, expires_at = opened
    return InviteInfo(username=username, expires_at=expires_at, password_min_length=auth.PASSWORD_MIN_LENGTH)


@router.post("/invite/accept", response_model=LoginResult, operation_id="acceptInvite")
async def accept_invite(body: AcceptInviteRequest, request: Request):
    """Choose the password for an invite. Answers like `login` for a user without authenticator (`enroll`
    with QR data). The password and the authenticator take effect once `loginSecondFactor` accepts the first
    code. 400 for a password that is too weak, 410 for an unusable invite."""
    client = await _invite_attempt(request)
    try:
        accepted = await auth.accept_invite(body.token, body.password)
    except auth.InviteError as error:
        raise HTTPException(status_code=400, detail=str(error))
    if accepted is None:
        raise _invite_gone(client)
    return _enrollment(*accepted)


@router.get("/me", response_model=SessionInfo, operation_id="getSession")
async def me(user: auth.OptionalUser):
    """Who the caller is: a visitor, a logged-in user, or anyone with login disabled. 401 for a rejected token."""
    return SessionInfo(
        auth_enabled=auth.AUTH_ENABLED,
        username=user.name if user else None,
        admin=auth.OPEN_ACCESS or user is not None,
        dev=DEV,
    )


def _signed_in(user: auth.User | None) -> auth.User:
    if user is None:  # development setup without users: no account to manage
        raise HTTPException(status_code=400, detail="No users are configured (GAMEFLEET_USERS is not set)")
    return user


@router.get("/security", response_model=SecurityInfo, operation_id="getSecurity")
async def security(user: auth.CurrentUser):
    """Second factor and session length of the signed-in user."""
    enabled, left = await auth.security_state(_signed_in(user).name)
    return SecurityInfo(totp_enabled=enabled, recovery_codes_left=left, session_hours=auth.SESSION_HOURS)


@router.post("/recovery-codes", response_model=RecoveryCodes, operation_id="renewRecoveryCodes")
async def renew_recovery_codes(body: CodeRequest, user: auth.CurrentUser):
    """Replace all recovery codes. Needs a current code from the authenticator."""
    name = _signed_in(user).name
    async with auth.in_turn("user", name):
        if wait := auth.factor_blocked(name):
            raise _too_many(wait, "wrong codes")
        if (codes := await auth.renew_recovery_codes(name, body.code)) is None:
            auth.factor_failed(name)
            raise HTTPException(status_code=400, detail="Wrong code")
        auth.factor_succeeded(name)
    return RecoveryCodes(recovery_codes=codes)


@router.post("/logout-all", status_code=204, operation_id="logoutEverywhere")
async def logout_everywhere(user: auth.CurrentUser):
    """End every session of the signed-in user, this one included."""
    await auth.sign_out_everywhere(_signed_in(user).name)

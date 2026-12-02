from sqlalchemy import BigInteger
from sqlmodel import Field, SQLModel


class UserSecurity(SQLModel, table=True):
    """Second factor and session state of a login. Users from GAMEFLEET_USERS keep their password there. Invited users (``make invite``) keep it here, in ``password_hash``."""
    username: str = Field(primary_key=True, max_length=100)
    # The authenticator key is HMAC(GAMEFLEET_SECRET, nonce) and never stored, so a copy of the database alone
    # cannot produce codes. None: no authenticator yet, the next sign-in sets one up.
    totp_nonce: str | None = Field(default=None, max_length=64)
    # Last step whose code was accepted. Codes of that step or earlier are refused (no replay).
    totp_last_step: int = Field(default=0, sa_type=BigInteger)
    # JSON list of HMACs of the unused recovery codes.
    recovery_codes: str = Field(default="[]")
    # Session tokens issued before this moment (milliseconds) are refused: "sign out everywhere".
    sessions_valid_after: int = Field(default=0, sa_type=BigInteger)
    # scrypt hash of an invited user's password, set once the invite is accepted.
    password_hash: str | None = Field(default=None, max_length=200)
    # Open invite: HMAC of the link's token (the token is not stored), its expiry in unix seconds, and the
    # password chosen on the invite page, which takes effect only once the authenticator is confirmed.
    invite_hash: str | None = Field(default=None, max_length=64)
    invite_expires: int = Field(default=0, sa_type=BigInteger)
    invite_password: str | None = Field(default=None, max_length=200)

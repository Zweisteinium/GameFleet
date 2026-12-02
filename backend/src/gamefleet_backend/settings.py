"""Process-wide switches from the environment (the package __init__ loads the root .env)."""
import os

# GAMEFLEET_DEV=true is for working on GameFleet: API docs are served, logging is verbose and a dashboard without
# users is open to everyone. Anything else is production.
DEV = os.getenv("GAMEFLEET_DEV", "").strip().lower() in ("1", "true", "yes", "on")

# GameFleet

GameFleet is a self-hosted dashboard for game servers. It started because I run a handful of Minecraft, Factorio and Valheim servers at home and wanted one page that tells me which of them are up, who is playing and what they are running. It works just as well for public servers you only play on.

Today it shows live status for more than 20 games, finds game servers that run in Docker on the same machine, starts and stops them and restores their backups. The long-term plan is a complete management panel for your own hardware, similar to what hosts like Nitrado offer: set up new servers in a few clicks, change their settings and keep them updated. Without renting anything :)

![GameFleet dashboard](docs/dashboard-dark.png)

<details>
<summary>More screenshots</summary>

![Light theme](docs/dashboard-light.png)
![Server detail](docs/server-detail.png)

</details>

## Quick start

Save this as `docker-compose.yml`, change the `change-me` values and run `docker compose up -d`:

```yaml
services:
  backend:
    image: lordlayer/gamefleet_backend:latest
    restart: unless-stopped
    environment:
      DB_HOST: postgres
      DB_PASSWORD: change-me
      GAMEFLEET_USERS: admin:change-me # name:password, comma separated for more
      GAMEFLEET_SECRET: change-me # any long random string, e.g. from: openssl rand -hex 32
      DOCKER_SERVER_ADDRESS: host.docker.internal
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - gamefleet-assets:/app/data/assets
      # Lets GameFleet find and control game servers in Docker on this host. Remove it to only monitor.
      - /var/run/docker.sock:/var/run/docker.sock
    depends_on:
      - postgres

  frontend:
    image: lordlayer/gamefleet_frontend:latest
    restart: unless-stopped
    environment:
      BACKEND_URL: http://backend:8000
    ports:
      - "3000:3000"

  postgres:
    image: postgres:16
    restart: unless-stopped
    environment:
      POSTGRES_DB: gamefleet
      POSTGRES_USER: gamefleet
      POSTGRES_PASSWORD: change-me # same as DB_PASSWORD
    volumes:
      - gamefleet-postgres:/var/lib/postgresql/data

volumes:
  gamefleet-assets:
  gamefleet-postgres:
```

Then open http://localhost:3000. Visitors see the servers you mark as public, and signing in lets you add, edit and control servers. The first sign-in asks you to set up an authenticator app. The database is set up on the first start.

**From source:** clone the repository, `cp .env.example .env`, adjust it, then `make db` (optional Postgres container) and `make up`.

## Features

- Live status, players, version, map, MOTD, mods and game-specific details for 30 games, refreshed every 30 seconds
- Search, filters, sorting, grid and list view, light and dark theme, real game artwork
- Public by default: visitors see the servers you mark as public, signing in unlocks the rest
- Two-factor sign-in: password plus a code from an authenticator app, with recovery codes and "sign out everywhere"
- Game servers in Docker on the same host are recognised automatically: start, stop, restart, CPU, memory and disk usage
- Deploy new servers from a template: Minecraft Java and Bedrock, Factorio, Valheim and Satisfactory
- Edit server settings in one form that writes each value where it lives (compose file or `server.properties`), and any config file in an editor with syntax highlighting and checks
- Minecraft whitelist, operators and bans, applied through the server console while it runs
- Modpack detection for Minecraft (Modrinth, CurseForge, FTB, GTNH)
- Restore from the backups your servers already make, or from an uploaded file
- Create new servers in a few clicks: Minecraft with Modrinth and CurseForge modpacks, written as plain compose projects you can still edit by hand

## Supported games

GameFleet asks every server directly with the game's own protocol, so there is no plugin or mod to install on the server.

| Game | How it is queried | Notes |
|------|-------------------|-------|
| Minecraft Java | Server list ping over TCP, the same request the multiplayer menu sends | MOTD with colors, server icon, version, player count and sample, Forge and NeoForge mods when the server lists them |
| Minecraft Bedrock | RakNet ping over UDP, as used by the Bedrock server list | MOTD, version, players, game mode, world name |
| Factorio | RCON, because Factorio has no public query protocol | Start the server with `--rcon-port` and `--rcon-password`. For Docker servers the password is read from the container. Shows players, version, game time, evolution, tags and seed |
| Satisfactory | HTTPS API of the dedicated server, with a passwordless client login | Session, tech tier, game phase, tick rate and players. Servers with a join password cannot be read yet |
| ARK: Survival Evolved | Steam A2S on the query port (default 27015) | In-game day, mods, PvE or PvP, cluster, BattlEye |
| ARK: Survival Ascended | Epic Online Services, found through ARK's official server lists | Official and public servers are found by name. Private servers need RCON (`ListPlayers`) |
| Valheim, Rust, 7 Days to Die, Palworld, Project Zomboid, Enshrouded, V Rising, Conan Exiles, DayZ, Counter-Strike, Team Fortress 2, Garry's Mod, Unturned, Left 4 Dead 2, Squad, Insurgency: Sandstorm, Mordhau, Arma Reforger, Soulmask, Abiotic Factor, Space Engineers, The Forest, Sons of the Forest | Steam A2S over UDP: server info, player list and rules | The default query port of each game is prefilled. Player names appear where the game reports them, and the raw rules are shown on the server page |
| Any other Steam game | Steam A2S | Pick "Steam game (A2S)" and enter the query port |

The port of a server is always the one players connect to. Query and RCON ports only need to be set when they differ from the game's defaults, and the add-server form shows those.

## Servers in Docker

With the Docker socket mounted, GameFleet looks at every container on the host and recognises game servers by their image (`itzg/minecraft-server`, `factoriotools/factorio`, `wolveix/satisfactory-server`, `lloesche/valheim-server` and many more). Container names and ports are used as a hint when the image is unknown. There is nothing to label or configure, because data paths, ports and RCON passwords are read from the container itself.

**Import from Docker** on the dashboard adds all running game servers at once. Single containers, stopped ones included, can be imported from the host panel. Several instances of one game on the same port are fine too: starting one whose port is taken offers to stop the other first.

## Settings

Servers in Docker get a **Settings** tab with the important options as one form: for Minecraft the `server.properties` keys such as MOTD, difficulty, game mode, PvP, whitelist and view distance plus the image's own options (version, memory), for Factorio the `server-settings.json` values. Each field is tagged with where its value lives and is saved there:

- `compose`: the variable in the compose file (itzg's `MOTD`, `MAX_PLAYERS`, ...). The image writes it into `server.properties` on every start, so it wins; it applies when the container is recreated (Restart does that).
- `server.properties` (or the game's ini or json file): kept across starts, and in-game commands change it too; it applies on the next start.

When a key that compose sets has another value in the file, it was changed in game (for example `/whitelist on`) and the next start would undo it. The field then offers to keep the game's value (written into compose), to hand the key over to the file (the variable is removed, so in-game changes stick), or to ignore it.

**Players** (Minecraft Java) edits the whitelist, operators and bans. `whitelist.json`, `ops.json` and `banned-players.json` are the source of truth: while the server runs, changes go through its console (`rcon-cli`) and apply at once; while it is stopped, the files are edited directly (UUIDs from Mojang, or derived from the name for offline-mode servers). It warns when `WHITELIST` or `OPS` in the compose file would rewrite the lists on start.

**Files** opens the known config files of each game (compose file, ops and whitelist, Paper and Spigot configs, Factorio map settings, Satisfactory and ARK ini files) in an editor with line numbers and highlighting for YAML, JSON, properties and ini. The backend checks the text while you type and marks the line and column of a problem; broken JSON or YAML is not saved. Tab indents, Ctrl+/ comments lines out, Ctrl+S saves.

## Backups

GameFleet restores from the backups your servers already write and lists them on each server's page:

| Game | Backups found in |
|------|------------------|
| Minecraft Java | `backups/` (ServerUtilities, FTB Backups), `simplebackups/`, `backup/` (Textile Backup) |
| Minecraft Bedrock | `backups/` (`.mcworld` or archives) |
| Factorio | the autosaves in `saves/` |
| Satisfactory | `/config/backups` and the server's save folder |
| Valheim | `/config/backups` (lloesche) or `/home/steam/backups` (mbround18) |
| ARK | timestamped `.ark` copies in `SavedArks` |

Other folders with "backup" in their name next to the server's data are searched too. A running server is stopped for the restore and started again afterwards. You can keep a copy of the current world first, so a restore can always be undone. You can also upload a backup from your computer. It is checked before anything is touched, but make sure it matches the server's game version and modpack.

## Creating servers

**Add server → Deploy a new server** walks through three steps: the game, the essentials (name, version or modpack, memory, the EULA where there is one, more behind "Advanced") and a review with the compose file it will write. Templates exist for Minecraft Java (`itzg/minecraft-server`, with Paper, Fabric, Forge, NeoForge, GT New Horizons and modpacks from Modrinth or CurseForge), Minecraft Bedrock, Factorio, Valheim and Satisfactory. GameFleet then creates `<servers folder>/<game>/<name>/` with `docker-compose.yml`, `.env` (secrets such as the RCON or join password) and `data/`, pulls the image, creates the container and starts it, showing the log until the server reports itself healthy.

The result is an ordinary compose project: `docker compose up -d` in that folder works as before, and you can edit the file by hand. Images use pinned tags (Java version, stable channel) instead of `latest` where the image offers them. Servers of one game share the game's default port unless you pick another, so only one of them runs at a time; GameFleet offers to stop the other one.

The servers folder is set on the **Settings** page, together with the owner of new folders, the public address and the defaults for memory, CPU, restart policy, stop grace period and time zone. The backend needs that folder mounted **at the same path** (`docker compose` hands the paths it sees to the Docker daemon), which `docker-compose.yml` does with `GAMEFLEET_SERVERS_DIR`. Games are described by small YAML templates in `backend/src/gamefleet_backend/templates/`.

## Signing in

A signed-in user controls the host: GameFleet edits compose files and talks to the Docker socket. So signing in always takes two factors, the password and a six-digit code from an authenticator app (Aegis, Google Authenticator, 1Password, Bitwarden and others):

- **First sign-in:** after the password, GameFleet shows a QR code. Scan it, enter the code the app shows, and save the ten recovery codes it gives you. Each of them signs you in once without the app.
- **Sessions** last `GAMEFLEET_SESSION_HOURS` (24 by default). **Settings → Sign-in** ends all sessions of your account at once and replaces the recovery codes. Changing a user's password in `GAMEFLEET_USERS` also ends that user's sessions.
- **Lost the app and the codes:** `make reset-2fa U=<name>` on the host (or `docker compose exec backend python -m gamefleet_backend.auth reset-2fa <name>`). The next sign-in sets up a new authenticator.
- **Guessing:** ten wrong passwords from one address (an IPv6 /64) block it for ten minutes. Five wrong codes lock that user's second step for 15 minutes, twice as long after every further lockout. Behind a reverse proxy, set `TRUSTED_PROXIES` to its address so attempts are counted per browser.

### More users

Users other than those in `GAMEFLEET_USERS` are invited from the host. User management stays out of the dashboard on purpose:

```sh
make invite U=alex        # prints a one-time link, valid for 24 hours
make users                # who exists, who has an authenticator, which invites are open
make remove-user U=alex   # deletes an invited user; their sessions end within seconds
```

Whoever opens the link chooses the password and sets up the authenticator in one go, and gets the recovery codes. Both take effect only once the first code is confirmed, so a half-finished invite changes nothing, and nobody else can set up that account in the meantime. Send the link only to that person. Inviting an existing invited user again lets them set a new password and authenticator; the old ones keep working until they do. Set `GAMEFLEET_URL` so the command prints the whole link. Invited users live in the database, so none of this needs a restart.

The authenticator keys are not stored: they are derived from `GAMEFLEET_SECRET`, which therefore must be set and must not change (a new secret signs everyone out and invalidates every authenticator).

## Configuration

Set these in `.env` when running from source, or in the compose file:

| Variable | Default | Purpose |
|----------|---------|---------|
| `GAMEFLEET_USERS` | – | Logins as `name:password,name2:password2`. `make hash` turns a password into a hash (write `$` as `$$` in `.env`) |
| `GAMEFLEET_SECRET` | – | Required with users. Signs sign-ins and derives the authenticator keys; keep it. Generate one with `openssl rand -hex 32` |
| `GAMEFLEET_SESSION_HOURS` | `24` | How long a sign-in lasts |
| `GAMEFLEET_URL` | – | The dashboard's address as browsers reach it, e.g. `https://games.example.com`. Only used to print invite links |
| `TRUSTED_PROXIES` | – | Reverse proxies in front of the frontend (addresses or CIDR ranges); their `X-Forwarded-For` names the browser for the sign-in limit |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | `postgres` service, `5432`, `gamefleet`, `gamefleet`, – | PostgreSQL connection. With `DB_HOST` unset, the backend uses the compose service and `DB_PORT` is only where it is published |
| `DATABASE_URL` | – | Full connection URL that replaces the `DB_*` values, e.g. `postgresql+asyncpg://gamefleet:secret@db.example.com:5432/gamefleet` |
| `FRONTEND_PORT`, `BACKEND_PORT` | `3000`, `8000` | Published ports when running from source. Browsers only need the frontend |
| `FRONTEND_BIND`, `BACKEND_BIND`, `DB_BIND` | `0.0.0.0`, `127.0.0.1`, `127.0.0.1` | Host addresses those ports are published on |
| `GAMEFLEET_SERVERS_DIR` | `/srv/gameservers` | Host folder new servers are created in, mounted into the backend at the same path. The Settings page can point to another folder below the mount |
| `DOCKER_SERVER_ADDRESS` | `host.docker.internal` | Address GameFleet uses to reach game servers in Docker |
| `GAMEFLEET_DEV` | `false` | Development mode with API docs at `/swagger` and verbose logs. Not meant for production |

## Development

You need [uv](https://docs.astral.sh/uv/), [pnpm](https://pnpm.io/) and Docker. Run `make install` and `make db`, then `make backend` and `make frontend` in two terminals (API on port 8000, dashboard on 3000, both reload on changes). `make check` type-checks and lints, `make test` runs the backend tests, and `make swagger` regenerates the API client after model changes.

## License

See [LICENSE](LICENSE).

# Build stage
FROM node:26-alpine AS build

WORKDIR /app
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
# Use exactly the pnpm version pinned in package.json ("packageManager") so Docker and local installs agree.
# Node 25 and later no longer bundle corepack, so it comes from npm.
RUN npm install -g corepack@0.36.0 && corepack enable && corepack install
RUN pnpm install --frozen-lockfile
COPY . .
RUN pnpm prepare
RUN pnpm build

# Runtime: the adapter-node server serves the app and proxies /api to BACKEND_URL (set by docker-compose.yml).
FROM node:26-alpine AS node-server

WORKDIR /app
COPY --from=build /app/build ./build
COPY --from=build /app/package.json ./
# BODY_SIZE_LIMIT: backup uploads pass through the proxy; the adapter's default would cap them at 512 KiB.
ENV NODE_ENV=production PORT=3000 BODY_SIZE_LIMIT=Infinity
EXPOSE 3000
# The server needs no privileges: the image's unprivileged "node" user runs it.
USER node
CMD ["node", "build"]

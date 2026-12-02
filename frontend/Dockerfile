FROM node:26-alpine AS build

WORKDIR /app
COPY package.json pnpm-lock.yaml ./
# pnpm exactly as pinned in package.json. Node 25+ no longer bundles corepack.
RUN npm install -g corepack@0.36.0 && corepack enable && corepack install
RUN pnpm install --frozen-lockfile
COPY . .
RUN pnpm build

# adapter-node serves the app and proxies /api to BACKEND_URL (docker-compose.yml).
FROM node:26-alpine AS node-server

WORKDIR /app
COPY --from=build /app/build ./build
COPY --from=build /app/package.json ./
# Backup uploads pass through the proxy; the adapter's default caps bodies at 512 KiB.
ENV NODE_ENV=production PORT=3000 BODY_SIZE_LIMIT=Infinity
EXPOSE 3000
USER node
CMD ["node", "build"]

FROM node:20-slim

RUN corepack enable && corepack prepare pnpm@latest --activate

WORKDIR /app

COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

COPY tsconfig.json tsconfig.app.json tsconfig.node.json vite.config.ts vitest.config.ts ./
COPY eslint.config.js .prettierrc ./
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh && chown -R node /app

ENV VITE_API_URL=http://localhost:8000
ENV LOG_DIR=/logs/ui

EXPOSE 5173

USER node
ENTRYPOINT ["docker-entrypoint.sh"]

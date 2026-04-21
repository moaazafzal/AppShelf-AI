FROM node:22-bookworm-slim AS base
WORKDIR /app

FROM base AS deps
COPY . .
RUN npm install

FROM base AS dev
COPY --from=deps /app/node_modules /app/node_modules
COPY . .
CMD ["npm", "run", "dev", "--workspace", "apps/web", "--", "--hostname", "0.0.0.0", "--port", "3000"]

FROM base AS build
COPY --from=deps /app/node_modules /app/node_modules
COPY . .
RUN npm run build --workspace apps/web

FROM base AS production
ENV NODE_ENV=production
COPY --from=deps /app/node_modules /app/node_modules
COPY --from=build /app/apps/web/.next /app/apps/web/.next
COPY --from=build /app/apps/web/public /app/apps/web/public
COPY --from=build /app/apps/web/package.json /app/apps/web/package.json
COPY --from=build /app/packages/shared /app/packages/shared
COPY package.json /app/package.json
CMD ["npm", "run", "start", "--workspace", "apps/web"]

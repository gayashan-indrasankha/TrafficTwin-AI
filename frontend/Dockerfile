FROM node:24.15.0-alpine3.23 AS build
WORKDIR /work/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY contracts /work/contracts
COPY data/fixtures/tt016_demo.json /work/data/fixtures/tt016_demo.json
COPY frontend ./
RUN npm run build

FROM node:24.15.0-alpine3.23
WORKDIR /work
ENV NODE_ENV=production
ENV HOSTNAME=0.0.0.0
ENV PORT=3000
ENV API_BASE_URL=http://api:8000
COPY --from=build /work/frontend/.next/standalone ./
COPY --from=build /work/frontend/.next/static ./frontend/.next/static
EXPOSE 3000
USER node
CMD ["node", "frontend/server.js"]

FROM node:22-alpine AS builder

WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci

COPY . .

ARG VITE_BACKEND_URL=""
ARG VITE_LIVEKIT_URL=""
ENV VITE_BACKEND_URL=${VITE_BACKEND_URL}
ENV VITE_LIVEKIT_URL=${VITE_LIVEKIT_URL}

RUN npm run build

FROM nginx:1.27-alpine AS runtime

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://0.0.0.0:80/ > /dev/null || exit 1

CMD ["nginx", "-g", "daemon off;"]

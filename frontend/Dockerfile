# EHS Frontend - Build stage
FROM localhost:5000/node:20-alpine AS builder

# 使用阿里云 Alpine 镜像源
RUN sed -i 's|dl-cdn.alpinelinux.org|mirrors.aliyun.com|g' /etc/apk/repositories

WORKDIR /app

COPY package*.json ./
# 使用淘宝 npm 镜像
RUN npm install --registry=https://registry.npmmirror.com

COPY . .
RUN npm run build

# Production stage with Nginx
FROM localhost:5000/nginx:alpine

# Copy custom nginx config
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy built assets
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD wget -q --spider http://localhost/health || exit 1

CMD ["nginx", "-g", "daemon off;"]

# Multi-stage build for browser extension
FROM node:18-alpine as builder

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci --only=production && \
    npm cache clean --force

# Copy source code
COPY . .

# Build the extension
RUN npm run build

# Nginx stage for serving static files (optional - for testing)
FROM nginx:alpine as server

LABEL maintainer="phishing-detection-team"
LABEL version="1.0"
LABEL description="Phishing Detection Browser Extension - Static Files"

# Copy built extension files
COPY --from=builder /app/dist /usr/share/nginx/html/extension

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://localhost:80/health || exit 1

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]

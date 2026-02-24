# Phase 01: Nginx Reverse Proxy Setup

## Context Links
- Parent plan: [plan.md](./plan.md)
- Docker config: [docker-compose.yml](../../docker-compose.yml)
- Nginx docs: https://nginx.org/en/docs/

## Overview
- **Date**: 2026-02-08
- **Description**: Add Nginx as reverse proxy in Docker, configure basic HTTP proxying to Flask app
- **Priority**: P1
- **Implementation Status**: Pending
- **Review Status**: Not started
- **Effort**: 1h

## Key Insights
- Flask app runs on port 8000 inside Docker network (ticket-network)
- Need to expose ports 80 and 443 to host
- Nginx container name: `ticket-nginx` for internal DNS
- Use nginx:alpine for smaller image size
- Start with HTTP only, add SSL in Phase 3

## Requirements

### Functional Requirements
- Nginx proxies HTTP requests to Flask app (port 8000)
- WebSocket connections pass through (for SocketIO)
- Static files served by Nginx (optional optimization)
- Health check endpoint accessible

### Non-Functional Requirements
- Nginx starts after Flask app (depends_on)
- Minimal container size (alpine image)
- Configuration externalized (volume mount)
- Logs accessible via docker logs

## Architecture

### Container Communication
```
Internet (port 80) → Nginx (ticket-nginx:80)
                      ↓
                Flask (ticket-flask-app:8000)
```

### Docker Network
- All containers on `ticket-network` bridge
- Internal DNS: `ticket-flask-app` resolves to Flask container IP
- Nginx config uses `http://ticket-flask-app:8000` as upstream

## Related Code Files

### Files to Modify
- `docker-compose.yml` - Add nginx service

### Files to Create
- `nginx/nginx.conf` - Main Nginx configuration
- `nginx/conf.d/default.conf` - Site configuration (HTTP only)

### Files to Delete
- None

## Implementation Steps

### Step 1: Create Nginx configuration directory
```bash
mkdir -p nginx/conf.d
```

### Step 2: Create basic Nginx config (`nginx/nginx.conf`)
```nginx
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for"';

    access_log /var/log/nginx/access.log main;

    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    client_max_body_size 10M;

    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types text/plain text/css text/xml text/javascript
               application/json application/javascript application/xml+rss;

    include /etc/nginx/conf.d/*.conf;
}
```

### Step 3: Create site config (`nginx/conf.d/default.conf`)
```nginx
upstream flask_app {
    server ticket-flask-app:8000;
}

server {
    listen 80;
    server_name ticket.oanhhong.xyz;

    # Client max body size for file uploads
    client_max_body_size 10M;

    # Proxy settings
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;

    # WebSocket support for SocketIO
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_buffering off;

    # Main application
    location / {
        proxy_pass http://flask_app;
        proxy_redirect off;
        proxy_read_timeout 120s;
        proxy_connect_timeout 120s;
    }

    # Health check
    location /health {
        proxy_pass http://flask_app/health;
        access_log off;
    }
}
```

### Step 4: Update `docker-compose.yml`
Add Nginx service:
```yaml
  nginx:
    image: nginx:alpine
    container_name: ticket-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - certbot_data:/etc/letsencrypt:ro
      - certbot_www:/var/www/certbot:ro
    depends_on:
      flask-app:
        condition: service_healthy
    networks:
      - ticket-network
    healthcheck:
      test: ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://localhost/health"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  certbot_data:
    driver: local
  certbot_www:
    driver: local
```

### Step 5: Test configuration
```bash
# Validate Nginx config
docker run --rm -v $(pwd)/nginx:/etc/nginx:ro nginx:alpine nginx -t

# Start services
docker-compose up -d nginx

# Check logs
docker logs ticket-nginx

# Test HTTP access (replace with your server IP)
curl -I http://YOUR_SERVER_IP
```

### Step 6: Verify internal DNS resolution
```bash
# Enter nginx container
docker exec -it ticket-nginx sh

# Test DNS resolution
ping ticket-flask-app

# Exit container
exit
```

## Todo List

- [ ] Create `nginx/` directory structure
- [ ] Write `nginx/nginx.conf` with worker config
- [ ] Write `nginx/conf.d/default.conf` with proxy rules
- [ ] Add WebSocket upgrade headers for SocketIO
- [ ] Update `docker-compose.yml` with nginx service
- [ ] Add certbot volume mounts (prepare for Phase 2)
- [ ] Validate nginx config with `nginx -t`
- [ ] Start nginx container
- [ ] Test HTTP access from external client
- [ ] Verify Flask app receives X-Forwarded-* headers
- [ ] Test health check endpoint
- [ ] Test WebSocket connection (SocketIO)

## Success Criteria

- ✅ Nginx container starts without errors
- ✅ HTTP requests to port 80 reach Flask app
- ✅ X-Forwarded-For headers present in Flask logs
- ✅ SocketIO WebSocket connections work
- ✅ Health check returns 200 OK
- ✅ docker logs shows no errors

## Risk Assessment

### Potential Issues
- **Port conflict**: Port 80 may be in use → Check with `netstat -tulpn | grep :80`
- **Network isolation**: Containers can't communicate → Verify same network
- **File permissions**: Nginx can't read config → Use `:ro` mount option
- **WebSocket upgrade fails**: Missing headers → Verify `Upgrade` and `Connection` headers

### Mitigation Strategies
- Stop conflicting services before starting nginx
- Ensure all containers on `ticket-network`
- Set correct file permissions (644 for configs)
- Test SocketIO with browser dev tools (check WebSocket frames)

## Security Considerations

- **HTTP only**: No encryption yet (Phase 3 adds SSL)
- **Exposing headers**: X-Forwarded-* headers added (Flask must trust proxy)
- **File upload size**: Limited to 10MB (configurable)
- **Access logs**: Contains client IPs (GDPR consideration)

## Next Steps

- Phase 2: Obtain Let's Encrypt SSL certificate
- Update Flask app to trust proxy headers (Phase 4)
- Add SSL configuration (Phase 3)

# Phase 03: Nginx SSL Configuration

## Context Links
- Parent plan: [plan.md](./plan.md)
- Previous phase: [phase-02-ssl-certificate-acquisition.md](./phase-02-ssl-certificate-acquisition.md)
- SSL best practices: https://ssl-config.mozilla.org/

## Overview
- **Date**: 2026-02-08
- **Description**: Configure Nginx with SSL certificate, enable HTTP/2, add security headers
- **Priority**: P1
- **Implementation Status**: Pending
- **Review Status**: Not started
- **Effort**: 1.5h

## Key Insights
- Use Mozilla SSL Configuration Generator for best practices
- TLS 1.2 and 1.3 only (disable older versions)
- HTTP/2 requires SSL (enabled automatically with HTTPS)
- HSTS header improves security (prevents downgrade attacks)
- Redirect HTTP to HTTPS (301 permanent redirect)

## Requirements

### Functional Requirements
- HTTPS accessible on port 443
- HTTP (port 80) redirects to HTTPS
- Valid SSL certificate served
- HTTP/2 enabled for performance
- WebSocket connections work over HTTPS

### Non-Functional Requirements
- SSL Labs rating: A or A+
- Modern cipher suites only
- HSTS enabled (max-age 31536000)
- Security headers: X-Frame-Options, X-Content-Type-Options, CSP
- OCSP stapling for certificate validation

## Architecture

### SSL Termination Flow
```
Client (HTTPS) → Nginx:443 (SSL termination)
                   ↓ (HTTP)
                Flask:8000 (unencrypted internal)
```

### Security Headers
- `Strict-Transport-Security`: Force HTTPS for 1 year
- `X-Frame-Options`: Prevent clickjacking
- `X-Content-Type-Options`: Prevent MIME sniffing
- `Content-Security-Policy`: XSS protection
- `X-XSS-Protection`: Legacy XSS protection

## Related Code Files

### Files to Modify
- `nginx/conf.d/default.conf` - Add SSL server block

### Files to Create
- `nginx/conf.d/ssl-params.conf` - Reusable SSL parameters

### Files to Delete
- None

## Implementation Steps

### Step 1: Create SSL parameters file (`nginx/conf.d/ssl-params.conf`)
```nginx
# SSL Configuration
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384;
ssl_prefer_server_ciphers off;

# SSL Session Cache
ssl_session_cache shared:SSL:10m;
ssl_session_timeout 10m;
ssl_session_tickets off;

# OCSP Stapling
ssl_stapling on;
ssl_stapling_verify on;
resolver 8.8.8.8 8.8.4.4 valid=300s;
resolver_timeout 5s;

# Security Headers
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Content-Security-Policy "default-src 'self' 'unsafe-inline' 'unsafe-eval' https: data: blob:;" always;
```

### Step 2: Update `nginx/conf.d/default.conf` with SSL
```nginx
upstream flask_app {
    server ticket-flask-app:8000;
}

# HTTP server - Redirect to HTTPS
server {
    listen 80;
    server_name ticket.oanhhong.xyz;

    # ACME challenge for Let's Encrypt
    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }

    # Redirect all other traffic to HTTPS
    location / {
        return 301 https://$server_name$request_uri;
    }
}

# HTTPS server
server {
    listen 443 ssl http2;
    server_name ticket.oanhhong.xyz;

    # SSL Certificate
    ssl_certificate /etc/letsencrypt/live/ticket.oanhhong.xyz/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/ticket.oanhhong.xyz/privkey.pem;

    # Include SSL parameters
    include /etc/nginx/conf.d/ssl-params.conf;

    # Client max body size for file uploads
    client_max_body_size 10M;

    # Proxy settings
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-Host $server_name;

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

    # Static files (optional optimization)
    location /static/ {
        proxy_pass http://flask_app/static/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
```

### Step 3: Validate Nginx configuration
```bash
# Test config syntax
docker exec ticket-nginx nginx -t

# If valid, reload Nginx
docker-compose restart nginx
```

### Step 4: Test HTTPS access
```bash
# Test HTTPS connection
curl -I https://ticket.oanhhong.xyz

# Test HTTP redirect
curl -I http://ticket.oanhhong.xyz
# Should return 301 redirect to https://

# Test with SSL verification
curl -v https://ticket.oanhhong.xyz
```

### Step 5: Verify HTTP/2
```bash
# Check HTTP/2 support
curl -I --http2 https://ticket.oanhhong.xyz | grep HTTP
# Should show "HTTP/2 200"
```

### Step 6: Check security headers
```bash
# View all response headers
curl -I https://ticket.oanhhong.xyz

# Should include:
# Strict-Transport-Security: max-age=31536000; includeSubDomains
# X-Frame-Options: SAMEORIGIN
# X-Content-Type-Options: nosniff
```

## Todo List

- [ ] Create `nginx/conf.d/ssl-params.conf` with SSL settings
- [ ] Configure TLS 1.2 and 1.3 only
- [ ] Add modern cipher suites
- [ ] Enable OCSP stapling
- [ ] Update `nginx/conf.d/default.conf` with HTTPS server block
- [ ] Add SSL certificate paths
- [ ] Configure HTTP to HTTPS redirect (301)
- [ ] Add security headers (HSTS, X-Frame-Options, CSP)
- [ ] Ensure WebSocket headers present for SocketIO
- [ ] Validate Nginx config with `nginx -t`
- [ ] Reload Nginx
- [ ] Test HTTPS access
- [ ] Test HTTP redirect
- [ ] Verify HTTP/2 enabled
- [ ] Verify security headers in response

## Success Criteria

- ✅ HTTPS accessible at https://ticket.oanhhong.xyz
- ✅ Valid SSL certificate served (no browser warnings)
- ✅ HTTP redirects to HTTPS (301 status)
- ✅ HTTP/2 protocol active
- ✅ HSTS header present (1 year max-age)
- ✅ All security headers present
- ✅ No Nginx configuration errors

## Risk Assessment

### Potential Issues
- **Certificate path wrong**: Nginx can't find cert → Verify volume mount
- **Cipher mismatch**: Old clients can't connect → Use broader cipher list if needed
- **HSTS too aggressive**: Can't rollback to HTTP → Start with shorter max-age for testing
- **CSP blocks resources**: JavaScript/CSS blocked → Adjust CSP policy
- **WebSocket fails**: HTTPS breaks SocketIO → Ensure upgrade headers present

### Mitigation Strategies
- Double-check certificate paths match Let's Encrypt default
- Test with multiple browsers (Chrome, Firefox, Safari)
- Use shorter HSTS max-age during testing (e.g., 300)
- Test CSP policy thoroughly before deployment
- Test SocketIO connection in browser console

## Security Considerations

- **HSTS preload**: Consider adding to HSTS preload list (optional)
- **Certificate pinning**: Not recommended (breaks on cert renewal)
- **CSP policy**: May need adjustment based on external resources used
- **OCSP privacy**: OCSP stapling improves privacy vs. direct OCSP
- **TLS 1.2**: Keep for compatibility, but prefer TLS 1.3

## Next Steps

- Phase 4: Update Flask app to trust proxy headers
- Configure SocketIO for HTTPS environment
- Test real-time features over HTTPS

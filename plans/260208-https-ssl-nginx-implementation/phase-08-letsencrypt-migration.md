# Phase 08: Let's Encrypt Migration (Production)

## Context Links
- Parent plan: [plan.md](./plan.md)
- Previous phase: [phase-07-pre-migration-prep.md](./phase-07-pre-migration-prep.md)
- Let's Encrypt docs: https://letsencrypt.org/docs/

## Overview
- **Date**: 2026-02-08
- **Description**: Migrate from self-signed certificate to Let's Encrypt for production
- **Priority**: P1 (when server goes public)
- **Implementation Status**: Pending
- **Review Status**: Not started
- **Effort**: 1h

## ⚠️ Prerequisites (MUST COMPLETE BEFORE THIS PHASE)

**CRITICAL**: This phase can ONLY be executed when:
- [ ] Server has public IP address
- [ ] Firewall ports 80 and 443 are open to internet
- [ ] DNS ticket.oanhhong.xyz points to server public IP
- [ ] Domain is accessible from internet (test with curl from external network)
- [ ] Phase 7 (Pre-migration Prep) completed successfully

## Key Insights
- Let's Encrypt requires HTTP-01 challenge verification from internet
- Nginx must serve `.well-known/acme-challenge/` during acquisition
- Certificate replaces self-signed cert (zero downtime transition)
- Auto-renewal setup happens in Phase 9
- Test with `--dry-run` first to avoid rate limits

## Requirements

### Functional Requirements
- Obtain valid SSL certificate from Let's Encrypt
- Certificate trusted by all major browsers
- Replace self-signed certificate in Nginx config
- Zero downtime during transition
- Backup old self-signed cert before replacement

### Non-Functional Requirements
- Certificate valid for 90 days (Let's Encrypt standard)
- Automated renewal possible (setup in Phase 9)
- No manual intervention after initial setup
- Certificate chain includes intermediate CA

## Architecture

### Migration Flow
```
1. Backup self-signed cert
2. Update Nginx: Add .well-known location
3. Run Certbot (HTTP-01 challenge)
4. Let's Encrypt verifies domain ownership
5. Certificate issued
6. Update Nginx: Point to Let's Encrypt cert
7. Reload Nginx → Trusted HTTPS ✅
```

### Certificate Locations
**Before (self-signed)**:
- `nginx/ssl/selfsigned.key`
- `nginx/ssl/selfsigned.crt`

**After (Let's Encrypt)**:
- `/etc/letsencrypt/live/ticket.oanhhong.xyz/privkey.pem`
- `/etc/letsencrypt/live/ticket.oanhhong.xyz/fullchain.pem`

## Related Code Files

### Files to Modify
- `nginx/conf.d/default.conf` - Update cert paths, add .well-known
- `docker-compose.yml` - Add certbot service

### Files to Create
- Certbot volumes (auto-created by Certbot)

### Files to Backup
- `nginx/ssl/selfsigned.key` → `nginx/ssl/selfsigned.key.backup`
- `nginx/ssl/selfsigned.crt` → `nginx/ssl/selfsigned.crt.backup`

## Implementation Steps

### Step 1: Backup existing self-signed certificate
```bash
# Backup self-signed cert and key
cp nginx/ssl/selfsigned.crt nginx/ssl/selfsigned.crt.backup
cp nginx/ssl/selfsigned.key nginx/ssl/selfsigned.key.backup

echo "Self-signed certificate backed up"
```

### Step 2: Update Nginx config for ACME challenge
Edit `nginx/conf.d/default.conf`, add to HTTP server block:
```nginx
# HTTP server (port 80)
server {
    listen 80;
    server_name ticket.oanhhong.xyz;

    # ACME challenge for Let's Encrypt (ADD THIS)
    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }

    # Redirect other traffic to HTTPS
    location / {
        return 301 https://$server_name$request_uri;
    }
}
```

### Step 3: Reload Nginx with updated config
```bash
docker-compose restart nginx

# Verify nginx is running
docker ps | grep nginx
```

### Step 4: Add Certbot volumes to docker-compose.yml
```yaml
# Add to nginx service volumes:
  nginx:
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - certbot_data:/etc/letsencrypt:ro      # ADD THIS
      - certbot_www:/var/www/certbot:ro       # ADD THIS

# Add certbot service:
  certbot:
    image: certbot/certbot:latest
    container_name: ticket-certbot
    volumes:
      - certbot_data:/etc/letsencrypt
      - certbot_www:/var/www/certbot
    networks:
      - ticket-network

# Add volumes at bottom:
volumes:
  mysql_data:
    driver: local
  redis_data:
    driver: local
  uploads_data:
    driver: local
  certbot_data:     # ADD THIS
    driver: local
  certbot_www:      # ADD THIS
    driver: local
```

### Step 5: Test with dry-run (IMPORTANT - avoids rate limits)
```bash
# Dry run - doesn't actually obtain certificate
docker-compose run --rm certbot certonly \
  --webroot \
  --webroot-path=/var/www/certbot \
  --email YOUR_EMAIL@example.com \
  --agree-tos \
  --no-eff-email \
  --dry-run \
  -d ticket.oanhhong.xyz

# Expected output:
# "The dry run was successful."
# "Congratulations, all simulated renewals succeeded"
```

### Step 6: Obtain real Let's Encrypt certificate
```bash
# Real certificate acquisition
docker-compose run --rm certbot certonly \
  --webroot \
  --webroot-path=/var/www/certbot \
  --email YOUR_EMAIL@example.com \
  --agree-tos \
  --no-eff-email \
  -d ticket.oanhhong.xyz

# Expected output:
# "Successfully received certificate"
# "Certificate is saved at: /etc/letsencrypt/live/ticket.oanhhong.xyz/fullchain.pem"
# "Key is saved at: /etc/letsencrypt/live/ticket.oanhhong.xyz/privkey.pem"
```

### Step 7: Verify certificate files exist
```bash
# List certificate files
docker run --rm -v ticket_certbot_data:/etc/letsencrypt alpine \
  ls -la /etc/letsencrypt/live/ticket.oanhhong.xyz/

# Should show:
# fullchain.pem -> ../../archive/ticket.oanhhong.xyz/fullchain1.pem
# privkey.pem -> ../../archive/ticket.oanhhong.xyz/privkey1.pem
```

### Step 8: Update Nginx SSL configuration
Edit `nginx/conf.d/default.conf`, update HTTPS server block:
```nginx
# HTTPS server
server {
    listen 443 ssl http2;
    server_name ticket.oanhhong.xyz;

    # UPDATE THESE LINES - Point to Let's Encrypt cert
    ssl_certificate /etc/letsencrypt/live/ticket.oanhhong.xyz/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/ticket.oanhhong.xyz/privkey.pem;

    # OLD (remove or comment out):
    # ssl_certificate /etc/nginx/ssl/selfsigned.crt;
    # ssl_certificate_key /etc/nginx/ssl/selfsigned.key;

    # ... rest of config stays the same ...
}
```

### Step 9: Test Nginx configuration
```bash
# Test config syntax
docker exec ticket-nginx nginx -t

# Expected: "configuration file /etc/nginx/nginx.conf test is successful"
```

### Step 10: Reload Nginx to use new certificate
```bash
# Reload Nginx (zero downtime)
docker-compose restart nginx

# Check logs for errors
docker logs ticket-nginx --tail 20
```

### Step 11: Verify Let's Encrypt certificate in browser
```bash
# Test HTTPS with curl
curl -I https://ticket.oanhhong.xyz

# Check certificate details
echo | openssl s_client -servername ticket.oanhhong.xyz \
  -connect ticket.oanhhong.xyz:443 2>/dev/null | \
  openssl x509 -noout -issuer -subject -dates

# Expected issuer: Let's Encrypt Authority X3 (or R3)
```

## Todo List

- [ ] Verify prerequisites completed (public access, DNS, firewall)
- [ ] Backup self-signed certificate
- [ ] Add `.well-known/acme-challenge/` location to Nginx
- [ ] Add certbot volumes to docker-compose.yml
- [ ] Reload Nginx with updated config
- [ ] Replace YOUR_EMAIL with real email address
- [ ] Run dry-run test first (avoid rate limits)
- [ ] Verify dry-run succeeds
- [ ] Obtain real Let's Encrypt certificate
- [ ] Verify certificate files in volume
- [ ] Update Nginx config to point to Let's Encrypt cert
- [ ] Test Nginx config syntax
- [ ] Reload Nginx
- [ ] Access site in browser (no warning ✅)
- [ ] Verify certificate issuer is Let's Encrypt

## Success Criteria

- ✅ Let's Encrypt certificate obtained without errors
- ✅ Certificate files exist in `/etc/letsencrypt/live/ticket.oanhhong.xyz/`
- ✅ Nginx serves Let's Encrypt certificate
- ✅ Browser shows green padlock (no warnings)
- ✅ Certificate issuer is Let's Encrypt
- ✅ Certificate valid for 90 days
- ✅ All functionality still works

## Risk Assessment

### Potential Issues
- **DNS not propagated**: Let's Encrypt can't verify → Wait 24h, check DNS
- **Port 80 blocked**: HTTP-01 challenge fails → Open firewall port 80
- **Rate limit hit**: Too many failures → Use --dry-run first
- **Nginx reload fails**: New cert not loaded → Check config syntax
- **Certificate path wrong**: Nginx can't find cert → Verify volume mount

### Mitigation Strategies
- Verify DNS with external tools (dig, nslookup from different network)
- Test port 80 accessibility with telnet from external network
- ALWAYS test with --dry-run first
- Keep self-signed cert backup for rollback
- Double-check certificate paths in nginx config

## Rollback Procedure (If Migration Fails)

### Emergency rollback to self-signed cert:
```bash
# 1. Restore self-signed cert in nginx config
# Edit nginx/conf.d/default.conf:
ssl_certificate /etc/nginx/ssl/selfsigned.crt;
ssl_certificate_key /etc/nginx/ssl/selfsigned.key;

# 2. Reload nginx
docker-compose restart nginx

# 3. Site accessible again (with self-signed warning)
```

## Security Considerations

- **Email address**: Used for expiration notices (use valid email)
- **Certificate visibility**: Public certificate (safe to expose)
- **Private key**: Kept secure in Docker volume
- **Rate limits**: 5 failures/hour, 50 certs/week per domain
- **Certificate transparency**: Let's Encrypt certs logged publicly

## Next Steps

- Phase 9: Setup certificate auto-renewal
- Configure monitoring for certificate expiration
- Test renewal process with --dry-run

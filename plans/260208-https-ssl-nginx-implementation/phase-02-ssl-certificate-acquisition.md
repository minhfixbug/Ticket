# Phase 02: SSL Certificate Acquisition

## Context Links
- Parent plan: [plan.md](./plan.md)
- Previous phase: [phase-01-nginx-reverse-proxy-setup.md](./phase-01-nginx-reverse-proxy-setup.md)
- Let's Encrypt docs: https://letsencrypt.org/docs/

## Overview
- **Date**: 2026-02-08
- **Description**: Obtain SSL certificate from Let's Encrypt using Certbot
- **Priority**: P1
- **Implementation Status**: Pending
- **Review Status**: Not started
- **Effort**: 1h

## Key Insights
- Let's Encrypt requires domain verification (HTTP-01 or DNS-01 challenge)
- HTTP-01 challenge needs port 80 accessible (already done in Phase 1)
- Certbot webroot method: Place verification file in `.well-known/acme-challenge/`
- CloudFlare DNS must point A record to server public IP
- Test with `--dry-run` first (avoid rate limits)

## Requirements

### Functional Requirements
- Obtain valid SSL certificate for ticket.oanhhong.xyz
- Certificate includes both www and non-www variants (if needed)
- Certificate stored in Docker volume (persistent)
- Verification via HTTP-01 challenge

### Non-Functional Requirements
- Certificate valid for 90 days (Let's Encrypt standard)
- Automated renewal possible (setup in Phase 5)
- No manual intervention required after setup
- Backup strategy for certificate files

## Architecture

### Certificate Acquisition Flow
```
Certbot → Let's Encrypt CA (HTTP-01 challenge)
  ↓
Place file: /var/www/certbot/.well-known/acme-challenge/{token}
  ↓
Let's Encrypt verifies: http://ticket.oanhhong.xyz/.well-known/acme-challenge/{token}
  ↓
Certificate issued: /etc/letsencrypt/live/ticket.oanhhong.xyz/
```

### File Locations
- Certificates: `/etc/letsencrypt/live/ticket.oanhhong.xyz/`
  - `fullchain.pem` - Certificate + chain
  - `privkey.pem` - Private key
- Webroot: `/var/www/certbot/` (for HTTP-01 challenge)

## Related Code Files

### Files to Modify
- `nginx/conf.d/default.conf` - Add .well-known location
- `docker-compose.yml` - Add certbot service

### Files to Create
- None (Certbot auto-generates certificates)

### Files to Delete
- None

## Implementation Steps

### Step 1: Verify DNS configuration
```bash
# Check DNS A record (replace with your server IP)
nslookup ticket.oanhhong.xyz
# Should return your server's public IP

# Alternative with dig
dig +short ticket.oanhhong.xyz
```

### Step 2: Update Nginx config for ACME challenge
Add to `nginx/conf.d/default.conf` (inside server block):
```nginx
# ACME challenge for Let's Encrypt
location /.well-known/acme-challenge/ {
    root /var/www/certbot;
}
```

### Step 3: Reload Nginx
```bash
docker-compose restart nginx
```

### Step 4: Add Certbot service to `docker-compose.yml`
```yaml
  certbot:
    image: certbot/certbot:latest
    container_name: ticket-certbot
    volumes:
      - certbot_data:/etc/letsencrypt
      - certbot_www:/var/www/certbot
    command: certonly --webroot --webroot-path=/var/www/certbot --email YOUR_EMAIL@example.com --agree-tos --no-eff-email -d ticket.oanhhong.xyz
    depends_on:
      - nginx
    networks:
      - ticket-network
```

### Step 5: Test with dry-run first
```bash
# Dry run (doesn't actually obtain certificate)
docker-compose run --rm certbot certonly --webroot --webroot-path=/var/www/certbot --email YOUR_EMAIL@example.com --agree-tos --no-eff-email --dry-run -d ticket.oanhhong.xyz
```

### Step 6: Obtain real certificate
```bash
# Real certificate acquisition
docker-compose run --rm certbot certonly --webroot --webroot-path=/var/www/certbot --email YOUR_EMAIL@example.com --agree-tos --no-eff-email -d ticket.oanhhong.xyz

# Check certificate files
docker run --rm -v ticket_certbot_data:/etc/letsencrypt alpine ls -la /etc/letsencrypt/live/ticket.oanhhong.xyz/
```

### Step 7: Verify certificate details
```bash
# View certificate expiration
docker run --rm -v ticket_certbot_data:/etc/letsencrypt certbot/certbot certificates
```

## Todo List

- [ ] Verify DNS A record points to server IP
- [ ] Test port 80 accessible from internet (`curl http://YOUR_IP`)
- [ ] Add `.well-known/acme-challenge/` location to Nginx config
- [ ] Reload Nginx configuration
- [ ] Add certbot service to docker-compose.yml
- [ ] Replace YOUR_EMAIL with real email address
- [ ] Run dry-run test (avoid rate limits)
- [ ] Verify dry-run succeeds
- [ ] Obtain real SSL certificate
- [ ] Verify certificate files exist in volume
- [ ] Check certificate expiration date (90 days)
- [ ] Document certificate location for Phase 3

## Success Criteria

- ✅ DNS resolves to correct server IP
- ✅ Port 80 accessible from internet
- ✅ Dry-run test completes successfully
- ✅ Real certificate obtained without errors
- ✅ Certificate files exist in `/etc/letsencrypt/live/ticket.oanhhong.xyz/`
- ✅ Certificate valid for 90 days
- ✅ No rate limit errors from Let's Encrypt

## Risk Assessment

### Potential Issues
- **DNS not propagated**: Domain doesn't resolve → Wait 24-48h or check CloudFlare
- **Port 80 blocked**: Firewall blocks HTTP → Open port in firewall rules
- **Rate limit hit**: 5 failed attempts/hour → Use --dry-run first
- **Email validation fails**: Invalid email → Use real, accessible email
- **Webroot permission error**: Nginx can't write → Check volume permissions

### Mitigation Strategies
- Verify DNS with multiple tools (nslookup, dig, online DNS checkers)
- Test port 80 with telnet/nc from external network
- Always test with --dry-run first
- Use company email or admin email
- Ensure certbot_www volume has correct permissions

## Security Considerations

- **Email address**: Used for certificate expiration notices (keep valid)
- **Private key**: Stored in Docker volume (protect volume backups)
- **Challenge files**: Temporary files in webroot (auto-deleted by Certbot)
- **Rate limiting**: 50 certificates/week per domain (shouldn't hit this)

## Next Steps

- Phase 3: Configure Nginx with SSL certificate
- Setup HTTPS on port 443
- Configure HTTP to HTTPS redirect

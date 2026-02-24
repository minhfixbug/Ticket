---
title: "HTTPS SSL Implementation (Local → Production)"
description: "Self-signed cert for local testing, migration path to Let's Encrypt for production"
status: pending
priority: P1
effort: 4h (local) + 2h (production migration)
branch: main
tags: [https, ssl, nginx, self-signed, letsencrypt, security, docker, websocket]
created: 2026-02-08
updated: 2026-02-08
---

# HTTPS SSL Implementation Plan (Updated)

## Executive Summary

**Current Situation**: Server running locally, NOT exposed to internet yet

**Implementation Strategy**:
- **Part A (NOW)**: Self-signed certificate for local HTTPS testing
- **Part B (LATER)**: Migration to Let's Encrypt when server goes public

## Current State

- Flask app: Port 8000 (Docker container `ticket-flask-app`)
- Database: MySQL on port 3306
- Redis: Port 6379 for SocketIO
- Domain: ticket.oanhhong.xyz (CloudFlare DNS configured)
- **Server**: Local network, firewall NOT open to internet
- Environment: Development/Staging

## Part A: Local HTTPS Testing (Self-signed Certificate)

### Phase 1: Nginx Reverse Proxy Setup
**File**: [phase-01-nginx-reverse-proxy-setup.md](./phase-01-nginx-reverse-proxy-setup.md)
- Add Nginx service to docker-compose.yml
- Create basic Nginx config
- Configure proxy to Flask app
- **Status**: Pending | **Effort**: 1h

### Phase 2A: Self-signed Certificate Generation
**File**: [phase-02a-self-signed-certificate.md](./phase-02a-self-signed-certificate.md)
- Generate self-signed SSL certificate
- Configure certificate for ticket.oanhhong.xyz
- No Let's Encrypt needed (server not public)
- **Status**: Pending | **Effort**: 0.5h

### Phase 3: Nginx SSL Configuration
**File**: [phase-03-nginx-ssl-configuration.md](./phase-03-nginx-ssl-configuration.md)
- Update Nginx config with self-signed cert
- Enable HTTP/2
- Add security headers
- Configure HTTP to HTTPS redirect
- **Status**: Pending | **Effort**: 1h

### Phase 4: Flask Proxy Integration
**File**: [phase-04-flask-proxy-integration.md](./phase-04-flask-proxy-integration.md)
- Add ProxyFix middleware
- Configure SocketIO for HTTPS
- Test WebSocket over HTTPS
- **Status**: Pending | **Effort**: 1h

### Phase 5: Testing & Validation (Local)
**File**: [phase-05-testing-validation-local.md](./phase-05-testing-validation-local.md)
- Accept browser security warnings
- Test HTTPS functionality
- Test SocketIO over WSS
- **Status**: Pending | **Effort**: 0.5h

### Phase 6: Documentation (Local Setup)
**File**: [phase-06-documentation-local.md](./phase-06-documentation-local.md)
- Document self-signed cert setup
- Browser certificate trust guide
- **Status**: Pending | **Effort**: 0.5h

**Part A Total Effort**: ~4 hours

---

## Part B: Production Migration (Let's Encrypt)

### Prerequisites for Part B
- [ ] Server has public IP address
- [ ] Firewall ports 80 and 443 open to internet
- [ ] DNS ticket.oanhhong.xyz points to public IP
- [ ] Domain accessible from internet

### Phase 7: Pre-Migration Preparation
**File**: [phase-07-pre-migration-prep.md](./phase-07-pre-migration-prep.md)
- Open firewall ports 80, 443
- Verify DNS propagation
- Test public accessibility
- **Effort**: 0.5h

### Phase 8: Let's Encrypt Certificate Acquisition
**File**: [phase-08-letsencrypt-migration.md](./phase-08-letsencrypt-migration.md)
- Setup Certbot container
- Obtain Let's Encrypt certificate
- Replace self-signed cert
- **Effort**: 1h

### Phase 9: Auto-Renewal Setup
**File**: [phase-09-auto-renewal-setup.md](./phase-09-auto-renewal-setup.md)
- Configure Certbot auto-renewal
- Setup cron job
- Test renewal process
- **Effort**: 0.5h

### Phase 10: Production Testing & Validation
**File**: [phase-10-testing-validation-production.md](./phase-10-testing-validation-production.md)
- SSL Labs test (A+ rating)
- No browser warnings
- Full production testing
- **Effort**: 0.5h

**Part B Total Effort**: ~2.5 hours

---

## Quick Start (Local Testing)

```bash
# 1. Generate self-signed certificate
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/selfsigned.key \
  -out nginx/ssl/selfsigned.crt \
  -subj "/CN=ticket.oanhhong.xyz"

# 2. Update docker-compose.yml (add nginx)
# 3. Configure nginx with self-signed cert
# 4. Start services
docker-compose up -d nginx

# 5. Access https://ticket.oanhhong.xyz
# Accept browser warning (self-signed cert)
```

## Migration Path (When Ready for Production)

```bash
# 1. Open firewall ports
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# 2. Verify DNS
dig +short ticket.oanhhong.xyz

# 3. Obtain Let's Encrypt cert
docker-compose run --rm certbot certonly --webroot ...

# 4. Update nginx config (point to Let's Encrypt cert)
# 5. Reload nginx
docker-compose restart nginx
```

## Success Criteria

### Part A (Local)
- ✅ HTTPS accessible locally at https://ticket.oanhhong.xyz
- ✅ SocketIO works over WSS
- ⚠️ Browser shows "Not Secure" warning (expected for self-signed)
- ✅ All functionality works

### Part B (Production)
- ✅ HTTPS accessible from internet (no warnings)
- ✅ Valid Let's Encrypt certificate
- ✅ SSL Labs rating: A+
- ✅ Auto-renewal configured

## Key Differences: Self-signed vs Let's Encrypt

| Feature | Self-signed | Let's Encrypt |
|---------|-------------|---------------|
| Browser trust | ❌ Not trusted | ✅ Trusted |
| Cost | Free | Free |
| Validity | 365 days (custom) | 90 days |
| Renewal | Manual | Automatic |
| Public access required | No | Yes (for acquisition) |
| Use case | Local/dev | Production |

## Important Notes

⚠️ **Self-signed Certificate Limitations**:
- Browser will show "Your connection is not private" warning
- Users must manually accept security exception
- Not suitable for production deployment
- Only for internal testing

✅ **When to Migrate to Let's Encrypt**:
- Server ready to expose to internet
- Domain DNS configured correctly
- Firewall rules configured
- Production deployment

## Timeline

- **Now**: Implement Part A (4 hours)
- **Later**: When server goes public, implement Part B (2.5 hours)
- **Total**: 6.5 hours across two phases

# Phase 07: Documentation

## Context Links
- Parent plan: [plan.md](./plan.md)
- Previous phase: [phase-06-testing-and-validation.md](./phase-06-testing-and-validation.md)
- Deployment guide: [docs/deployment-guide.md](../../docs/)

## Overview
- **Date**: 2026-02-08
- **Description**: Document HTTPS deployment process and troubleshooting guide
- **Priority**: P1
- **Implementation Status**: Pending
- **Review Status**: Not started
- **Effort**: 0.5h

## Key Insights
- Documentation helps future deployments and troubleshooting
- Include both success path and common errors
- CloudFlare SSL modes need explanation
- Renewal process should be documented
- Troubleshooting guide saves debugging time

## Requirements

### Functional Requirements
- Step-by-step deployment guide
- CloudFlare configuration instructions
- Troubleshooting common issues
- Certificate renewal documentation
- Rollback procedure

### Non-Functional Requirements
- Clear, concise language
- Code examples included
- Screenshots where helpful
- Links to external resources
- Searchable format (Markdown)

## Architecture

### Documentation Structure
```
docs/
├── deployment-guide.md (update)
│   ├── Prerequisites
│   ├── HTTPS Setup
│   ├── CloudFlare Configuration
│   ├── Certificate Renewal
│   └── Troubleshooting
└── https-implementation.md (new)
    ├── Architecture Overview
    ├── Security Configuration
    └── Monitoring & Maintenance
```

## Related Code Files

### Files to Modify
- `docs/deployment-guide.md` - Add HTTPS section

### Files to Create
- `docs/https-implementation.md` - Detailed HTTPS documentation
- `docs/troubleshooting-https.md` - Common issues and solutions

### Files to Delete
- None

## Implementation Steps

### Step 1: Update `docs/deployment-guide.md`
Add HTTPS deployment section:

```markdown
## HTTPS Setup with Let's Encrypt

### Prerequisites
- Domain pointing to server public IP
- Ports 80 and 443 open in firewall
- Docker and docker-compose installed

### Step 1: Configure DNS
1. Log in to CloudFlare dashboard
2. Add A record: `ticket.oanhhong.xyz` → `YOUR_SERVER_IP`
3. Wait for DNS propagation (check with `nslookup ticket.oanhhong.xyz`)

### Step 2: Deploy Nginx Reverse Proxy
```bash
# Create nginx config directory
mkdir -p nginx/conf.d

# Copy nginx configs from plan
cp plans/260208-https-ssl-nginx-implementation/configs/* nginx/

# Update docker-compose.yml (add nginx service)
# See phase-01 for configuration
```

### Step 3: Obtain SSL Certificate
```bash
# Test with dry-run first
docker-compose run --rm certbot certonly --webroot --webroot-path=/var/www/certbot --email YOUR_EMAIL --agree-tos --no-eff-email --dry-run -d ticket.oanhhong.xyz

# Get real certificate
docker-compose run --rm certbot certonly --webroot --webroot-path=/var/www/certbot --email YOUR_EMAIL --agree-tos --no-eff-email -d ticket.oanhhong.xyz
```

### Step 4: Configure SSL in Nginx
```bash
# Update nginx config with SSL
# See phase-03 for SSL configuration

# Reload nginx
docker-compose restart nginx
```

### Step 5: Configure Flask for Proxy
```bash
# Add ProxyFix middleware to app/__init__.py
# See phase-04 for implementation

# Rebuild and restart Flask
docker-compose build flask-app
docker-compose up -d flask-app
```

### Step 6: Setup Auto-Renewal
```bash
# Create renewal script
./scripts/renew-certs.sh

# Add to crontab
crontab -e
# Add: 0 2 * * * cd /path/to/ticket && ./scripts/renew-certs.sh >> /var/log/certbot-renew.log 2>&1
```

### CloudFlare SSL Configuration
1. Navigate to SSL/TLS settings in CloudFlare
2. Set SSL/TLS encryption mode: **Full** (not Full Strict for staging)
3. For production: Use **Full (strict)** after verifying cert works
4. Enable "Always Use HTTPS" (optional, Nginx already redirects)

### Verification
```bash
# Test HTTPS
curl -I https://ticket.oanhhong.xyz

# Test HTTP redirect
curl -I http://ticket.oanhhong.xyz

# Check SSL Labs rating
# Visit: https://www.ssllabs.com/ssltest/analyze.html?d=ticket.oanhhong.xyz
```
```

### Step 2: Create `docs/https-implementation.md`
```markdown
# HTTPS Implementation Documentation

## Architecture Overview

### Components
- **Nginx**: Reverse proxy handling SSL termination
- **Let's Encrypt**: Free SSL certificate provider
- **Certbot**: Certificate management tool
- **CloudFlare**: DNS provider and CDN

### Request Flow
```
Client → CloudFlare (DNS) → Server:443 (Nginx SSL termination)
                                ↓ (HTTP)
                             Flask:8000 (unencrypted internal)
```

## Security Configuration

### TLS Protocol Versions
- Enabled: TLS 1.2, TLS 1.3
- Disabled: TLS 1.0, TLS 1.1, SSLv3

### Cipher Suites
```
ECDHE-ECDSA-AES128-GCM-SHA256
ECDHE-RSA-AES128-GCM-SHA256
ECDHE-ECDSA-AES256-GCM-SHA384
ECDHE-RSA-AES256-GCM-SHA384
```

### Security Headers
- `Strict-Transport-Security`: Forces HTTPS for 1 year
- `X-Frame-Options: SAMEORIGIN`: Prevents clickjacking
- `X-Content-Type-Options: nosniff`: Prevents MIME sniffing
- `X-XSS-Protection: 1; mode=block`: XSS protection
- `Content-Security-Policy`: Restricts resource loading

## Certificate Management

### Certificate Locations
- Certificates: `/etc/letsencrypt/live/ticket.oanhhong.xyz/`
- Private key: `privkey.pem`
- Certificate: `fullchain.pem`
- Archive: `/etc/letsencrypt/archive/`

### Renewal Process
- Frequency: Daily check (renews if < 30 days remaining)
- Method: Automated via cron or Docker timer
- Post-renewal: Nginx reload required

## Monitoring & Maintenance

### Health Checks
```bash
# Certificate expiration
echo | openssl s_client -servername ticket.oanhhong.xyz -connect ticket.oanhhong.xyz:443 2>/dev/null | openssl x509 -noout -dates

# SSL Labs score
# https://www.ssllabs.com/ssltest/

# Nginx status
docker exec ticket-nginx nginx -t
```

### Log Locations
- Nginx access: `docker logs ticket-nginx`
- Certbot renewal: `/var/log/certbot-renew.log`
- Flask app: `docker logs ticket-flask-app`
```

### Step 3: Create `docs/troubleshooting-https.md`
```markdown
# HTTPS Troubleshooting Guide

## Common Issues

### 1. Certificate Acquisition Failed
**Symptom**: Certbot returns error during certificate request

**Possible Causes**:
- DNS not pointing to server
- Port 80 blocked by firewall
- Nginx not serving .well-known/acme-challenge/

**Solutions**:
```bash
# Verify DNS
nslookup ticket.oanhhong.xyz

# Test port 80
curl http://YOUR_SERVER_IP

# Check Nginx config
docker exec ticket-nginx nginx -t

# Check firewall
sudo ufw status
sudo firewall-cmd --list-all
```

### 2. HTTPS Not Accessible
**Symptom**: Browser shows "This site can't be reached"

**Possible Causes**:
- Port 443 blocked
- Nginx not running
- Certificate paths incorrect

**Solutions**:
```bash
# Check Nginx running
docker ps | grep nginx

# Test port 443
telnet YOUR_SERVER_IP 443

# Check certificate paths in nginx config
docker exec ticket-nginx cat /etc/nginx/conf.d/default.conf | grep ssl_certificate
```

### 3. Mixed Content Warnings
**Symptom**: Browser shows padlock with warning

**Possible Causes**:
- HTTP resources loaded on HTTPS page
- Hardcoded http:// URLs in templates

**Solutions**:
```bash
# Check browser console for mixed content errors
# Update URLs to use HTTPS or protocol-relative URLs (//)
```

### 4. SocketIO Connection Failed
**Symptom**: Real-time features not working

**Possible Causes**:
- WebSocket upgrade headers missing
- CORS configuration incorrect
- ProxyFix not configured

**Solutions**:
```bash
# Check Nginx WebSocket headers
docker exec ticket-nginx cat /etc/nginx/conf.d/default.conf | grep -A2 "Upgrade"

# Check Flask ProxyFix
grep -n "ProxyFix" app/__init__.py

# Test SocketIO in browser console
console.log(socket.connected)
```

### 5. Certificate Renewal Failed
**Symptom**: Certbot renewal returns error

**Possible Causes**:
- Webroot path incorrect
- Nginx blocking .well-known
- Let's Encrypt API down

**Solutions**:
```bash
# Test renewal
docker-compose run --rm certbot renew --dry-run

# Check webroot permissions
docker exec ticket-nginx ls -la /var/www/certbot

# Manual renewal
docker-compose run --rm certbot renew --force-renewal
```

### 6. SSL Labs Rating Below A
**Symptom**: SSL Labs test shows rating B or lower

**Possible Causes**:
- Weak cipher suites enabled
- Old TLS protocols enabled
- Missing security headers

**Solutions**:
```bash
# Verify SSL config
docker exec ticket-nginx cat /etc/nginx/conf.d/ssl-params.conf

# Check protocols
# Should only have TLSv1.2 and TLSv1.3

# Verify security headers
curl -I https://ticket.oanhhong.xyz | grep -i "strict-transport-security"
```

## Emergency Rollback

### Disable HTTPS (Emergency Only)
```bash
# Comment out SSL server block in nginx config
docker exec ticket-nginx vi /etc/nginx/conf.d/default.conf

# Remove HTTPS redirect, keep HTTP server block only
# Reload nginx
docker-compose restart nginx
```

### Restore Previous Configuration
```bash
# If you have backups
cp nginx/conf.d/default.conf.backup nginx/conf.d/default.conf
docker-compose restart nginx
```

## Getting Help

### Useful Commands
```bash
# View certificate details
docker run --rm -v ticket_certbot_data:/etc/letsencrypt certbot/certbot certificates

# Test SSL connection
openssl s_client -connect ticket.oanhhong.xyz:443 -servername ticket.oanhhong.xyz

# Check Nginx error logs
docker logs ticket-nginx --tail 100

# Check Let's Encrypt status
https://letsencrypt.status.io/
```

### External Resources
- Let's Encrypt Community: https://community.letsencrypt.org/
- Nginx Documentation: https://nginx.org/en/docs/
- SSL Labs Test: https://www.ssllabs.com/ssltest/
- CloudFlare Support: https://support.cloudflare.com/
```

## Todo List

- [ ] Update `docs/deployment-guide.md` with HTTPS section
- [ ] Add CloudFlare SSL configuration guide
- [ ] Document certificate acquisition steps
- [ ] Document SSL configuration in Nginx
- [ ] Document Flask ProxyFix setup
- [ ] Create `docs/https-implementation.md`
- [ ] Document architecture overview
- [ ] Document security configuration
- [ ] Document certificate management
- [ ] Create `docs/troubleshooting-https.md`
- [ ] Document common issues and solutions
- [ ] Add emergency rollback procedure
- [ ] Review documentation for clarity
- [ ] Add links to external resources

## Success Criteria

- ✅ Deployment guide updated with HTTPS section
- ✅ CloudFlare configuration documented
- ✅ Troubleshooting guide created
- ✅ Architecture documented
- ✅ All steps have code examples
- ✅ Emergency rollback procedure included
- ✅ Links to external resources added

## Risk Assessment

### Potential Issues
- **Documentation outdated**: Process changes → Keep docs updated with code
- **Missing steps**: Deployment fails → Test docs with fresh install
- **Unclear instructions**: Users confused → Get feedback, improve clarity

### Mitigation Strategies
- Review docs after each deployment
- Test deployment steps on clean server
- Include screenshots where helpful
- Link to external authoritative sources

## Security Considerations

- **Sensitive information**: Don't include passwords/keys in docs
- **Email addresses**: Use placeholders (YOUR_EMAIL)
- **IP addresses**: Use placeholders (YOUR_SERVER_IP)
- **Production secrets**: Reference environment variables

## Next Steps

- Implementation complete!
- Review plan with user
- Begin implementation following phases sequentially

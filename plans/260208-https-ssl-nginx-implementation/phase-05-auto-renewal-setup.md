# Phase 05: Auto-Renewal Setup

## Context Links
- Parent plan: [plan.md](./plan.md)
- Previous phase: [phase-04-flask-proxy-integration.md](./phase-04-flask-proxy-integration.md)
- Certbot docs: https://eff-certbot.readthedocs.io/en/stable/using.html#automated-renewals

## Overview
- **Date**: 2026-02-08
- **Description**: Configure automatic SSL certificate renewal with Certbot
- **Priority**: P1
- **Implementation Status**: Pending
- **Review Status**: Not started
- **Effort**: 0.5h

## Key Insights
- Let's Encrypt certificates expire after 90 days
- Certbot recommends renewing at 60 days (30-day safety margin)
- Renewal uses same validation method (HTTP-01 webroot)
- Nginx must reload after renewal to use new certificate
- Certbot renew command checks all certificates and renews if needed

## Requirements

### Functional Requirements
- Certificates automatically renewed before expiration
- Nginx reloads after successful renewal
- Failed renewals logged and alerted
- Manual renewal possible for testing
- No downtime during renewal process

### Non-Functional Requirements
- Renewal runs daily (Certbot checks if renewal needed)
- Logs stored for troubleshooting
- Email notifications on renewal failure (Let's Encrypt sends to registered email)
- Backup of old certificates before renewal

## Architecture

### Renewal Workflow
```
Cron/Systemd Timer (daily)
  ↓
certbot renew (checks all certs)
  ↓
If < 30 days remaining:
  - Perform HTTP-01 challenge
  - Renew certificate
  - Run post-renewal hook (reload Nginx)
```

### Certificate Rotation
- Old certificate backed up to `/etc/letsencrypt/archive/`
- New certificate symlinked in `/etc/letsencrypt/live/`
- Nginx uses symlink (auto-updates on renewal)

## Related Code Files

### Files to Modify
- `docker-compose.yml` - Update certbot service for renewal

### Files to Create
- `scripts/renew-certs.sh` - Renewal script with Nginx reload
- Cron job configuration (on host system)

### Files to Delete
- None

## Implementation Steps

### Step 1: Create renewal script (`scripts/renew-certs.sh`)
```bash
#!/bin/bash
# SSL Certificate Renewal Script

echo "Starting certificate renewal check - $(date)"

# Run certbot renew
docker-compose run --rm certbot renew --quiet

# Check if renewal happened (certbot renew exits 0 even if no renewal)
if [ $? -eq 0 ]; then
    echo "Certbot renewal check completed successfully"

    # Reload Nginx to use new certificate
    docker-compose exec nginx nginx -s reload

    if [ $? -eq 0 ]; then
        echo "Nginx reloaded successfully"
    else
        echo "ERROR: Nginx reload failed!" >&2
        exit 1
    fi
else
    echo "ERROR: Certbot renewal failed!" >&2
    exit 1
fi

echo "Certificate renewal process completed - $(date)"
```

### Step 2: Make script executable
```bash
chmod +x scripts/renew-certs.sh
```

### Step 3: Test renewal script
```bash
# Dry run (doesn't actually renew)
docker-compose run --rm certbot renew --dry-run

# If successful, test the full script
./scripts/renew-certs.sh
```

### Step 4: Setup cron job (Option A: Host cron)
```bash
# Edit crontab
crontab -e

# Add daily renewal check at 2 AM
0 2 * * * cd /path/to/ticket && ./scripts/renew-certs.sh >> /var/log/certbot-renew.log 2>&1
```

### Step 5: Alternative - Docker compose timer (Option B)
Update `docker-compose.yml` to add renewal service:
```yaml
  certbot-renew:
    image: certbot/certbot:latest
    container_name: ticket-certbot-renew
    volumes:
      - certbot_data:/etc/letsencrypt
      - certbot_www:/var/www/certbot
    entrypoint: "/bin/sh -c 'trap exit TERM; while :; do certbot renew --quiet; sleep 12h & wait $${!}; done;'"
    depends_on:
      - nginx
    networks:
      - ticket-network
    restart: unless-stopped
```

### Step 6: Verify renewal configuration
```bash
# Check Certbot renewal config
docker run --rm -v ticket_certbot_data:/etc/letsencrypt certbot/certbot renew --dry-run

# Expected output: "Congratulations, all simulated renewals succeeded"
```

### Step 7: Setup monitoring (optional)
Create health check script (`scripts/check-cert-expiry.sh`):
```bash
#!/bin/bash
# Check SSL certificate expiration

DOMAIN="ticket.oanhhong.xyz"
EXPIRY_DATE=$(echo | openssl s_client -servername $DOMAIN -connect $DOMAIN:443 2>/dev/null | openssl x509 -noout -enddate | cut -d= -f2)
EXPIRY_EPOCH=$(date -d "$EXPIRY_DATE" +%s)
CURRENT_EPOCH=$(date +%s)
DAYS_REMAINING=$(( ($EXPIRY_EPOCH - $CURRENT_EPOCH) / 86400 ))

echo "Certificate expires in $DAYS_REMAINING days ($EXPIRY_DATE)"

if [ $DAYS_REMAINING -lt 30 ]; then
    echo "WARNING: Certificate expires in less than 30 days!"
    exit 1
elif [ $DAYS_REMAINING -lt 7 ]; then
    echo "CRITICAL: Certificate expires in less than 7 days!"
    exit 2
fi

exit 0
```

## Todo List

- [ ] Create `scripts/renew-certs.sh` renewal script
- [ ] Make script executable (`chmod +x`)
- [ ] Test renewal with `--dry-run` flag
- [ ] Choose renewal method (cron or Docker timer)
- [ ] If cron: Setup host crontab for daily renewal
- [ ] If Docker: Update docker-compose.yml with renew service
- [ ] Test Nginx reload after renewal
- [ ] Verify logs are written correctly
- [ ] Create expiry monitoring script (optional)
- [ ] Setup email alerts for renewal failures (optional)
- [ ] Document renewal process in deployment guide
- [ ] Test full renewal cycle (wait for actual renewal or force)

## Success Criteria

- ✅ Renewal script runs without errors
- ✅ Dry-run test succeeds
- ✅ Cron job or Docker timer configured
- ✅ Nginx reloads automatically after renewal
- ✅ Logs show successful renewal checks
- ✅ Certificate expiration monitoring in place

## Risk Assessment

### Potential Issues
- **Renewal fails silently**: Cron job errors not noticed → Setup email alerts
- **Nginx reload fails**: New cert not used → Add error handling in script
- **Cron not running**: Server reboot clears cron → Use systemd timer instead
- **Volume permissions**: Certbot can't write renewed cert → Check volume ownership
- **Rate limiting**: Too many renewal attempts → Use --dry-run for testing

### Mitigation Strategies
- Send cron output to log file and email
- Add exit code checks in renewal script
- Use systemd timer (persists across reboots)
- Ensure Docker volumes have correct permissions
- Test renewal process before relying on it

## Security Considerations

- **Backup old certificates**: Keep in case renewal fails
- **Log rotation**: Prevent renewal logs from filling disk
- **Alert on failure**: Email notification for renewal errors
- **Grace period**: 30-day safety margin before expiration
- **Monitoring**: Regular checks of certificate expiration date

## Next Steps

- Phase 6: Test and validate entire HTTPS setup
- Run SSL Labs test
- Verify all functionality works over HTTPS

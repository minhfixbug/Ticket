# Cloudflare Tunnel HTTPS Implementation Plan

---
title: "Cloudflare Tunnel HTTPS Setup"
description: "Connect Flask app to Cloudflare with HTTPS using Cloudflare Tunnel (no port forwarding)"
status: pending
priority: P1
effort: 2h
branch: main
tags: [cloudflare, https, ssl, tunnel, security, websocket]
created: 2026-02-11
---

## Overview

Implement HTTPS for ticket.oanhhong.xyz using **Cloudflare Tunnel** (cloudflared). This eliminates need for:
- Opening firewall ports
- Managing SSL certificates manually
- Port forwarding configuration
- Self-signed certificate warnings

**Key Benefit**: Cloudflare Tunnel creates secure outbound connection from your server to Cloudflare's edge network. All traffic routes through this tunnel - no inbound firewall rules needed.

## How Cloudflare Tunnel Works

```
User Browser (HTTPS)
    ↓
Cloudflare Edge (SSL termination)
    ↓
Encrypted Tunnel (outbound connection from your server)
    ↓
cloudflared (running on Windows)
    ↓
Flask App (HTTP on localhost:4444)
```

**Flow**:
1. User visits https://ticket.oanhhong.xyz
2. Cloudflare handles SSL/TLS termination with valid certificate
3. Request routes through secure tunnel to your server
4. cloudflared daemon forwards to localhost:4444 (HTTP is fine - traffic is internal)
5. Flask app receives request, sends response back through tunnel
6. User receives HTTPS response (no browser warnings)

**WebSocket Support**: Cloudflare Tunnel natively supports WebSocket connections - your SocketIO will work without changes.

## Implementation Phases

### Phase 1: Install cloudflared on Windows
- Download cloudflared binary for Windows
- Place in system PATH or dedicated folder
- Verify installation

### Phase 2: Authenticate with Cloudflare
- Run cloudflared login
- Authorize via browser
- Verify cert.pem created

### Phase 3: Configure Tunnel
- Create named tunnel
- Create config file (config.yml)
- Configure tunnel route to localhost:4444

### Phase 4: Update Flask Application
- Remove SSL certificate parameters from run.py
- Update APP_URL in config.py
- Add ProxyFix middleware for correct client IP
- Update session cookie settings
- Adjust CORS if needed

### Phase 5: Update Cloudflare DNS
- Change A record to CNAME record
- Point to tunnel endpoint

### Phase 6: Test & Validate
- Test HTTPS access
- Test WebSocket/SocketIO
- Verify session persistence
- Check client IP logging
- Security validation

### Phase 7: Production Setup
- Configure cloudflared as Windows service
- Set up PM2 to restart Flask without SSL
- Document rollback procedure

---

## Detailed Phase Breakdown

See individual phase files:
- [Phase 1: Install cloudflared](./phase-01-install-cloudflared.md)
- [Phase 2: Authenticate](./phase-02-authenticate-cloudflare.md)
- [Phase 3: Configure Tunnel](./phase-03-configure-tunnel.md)
- [Phase 4: Update Flask App](./phase-04-update-flask-app.md)
- [Phase 5: Update DNS](./phase-05-update-dns.md)
- [Phase 6: Testing](./phase-06-testing.md)
- [Phase 7: Production Setup](./phase-07-production-setup.md)

---

## Quick Reference: Key Changes

### Files to Modify
1. **run.py** - Remove certfile/keyfile params
2. **config.py** - Update APP_URL to https://ticket.oanhhong.xyz
3. **app/__init__.py** - Add ProxyFix, update session cookie settings
4. **.env** - Update APP_URL environment variable

### Files to Create
1. **C:\cloudflared\config.yml** - Tunnel configuration
2. **Phase documentation** - Detailed implementation steps

### Cloudflare Changes
1. **DNS**: A record → CNAME record
2. **Tunnel**: Create and configure new tunnel

---

## Prerequisites Checklist

- [ ] Cloudflare account with access to oanhhong.xyz domain
- [ ] Flask app currently running on localhost:4444
- [ ] Windows server with internet access (outbound on ports 443, 7844)
- [ ] Administrator access to Windows server
- [ ] PM2 currently managing Flask process

---

## Success Criteria

- [ ] https://ticket.oanhhong.xyz accessible without SSL warnings
- [ ] WebSocket connections working (real-time features functional)
- [ ] Session cookies working correctly
- [ ] Client IP addresses logged correctly (via X-Forwarded-For)
- [ ] No inbound firewall rules required
- [ ] cloudflared running as Windows service
- [ ] Flask app running on HTTP (localhost:4444)
- [ ] PM2 managing Flask process

---

## Rollback Plan

If issues occur:
1. Stop cloudflared service: `sc stop cloudflared`
2. Revert DNS to A record: `14.161.21.49`
3. Restart Flask with SSL: Update run.py to re-add certfile/keyfile
4. Revert APP_URL in .env to `https://14.161.21.49:4444`

---

## Security Considerations

1. **SSL/TLS**: Cloudflare handles with valid certificate
2. **Firewall**: No inbound ports needed (tunnel is outbound)
3. **Authentication**: Cloudflare Access can add auth layer (future)
4. **DDoS Protection**: Cloudflare provides built-in protection
5. **Session Security**: Ensure SESSION_COOKIE_SECURE=True for HTTPS
6. **CORS**: Review cors_allowed_origins (currently "*")

---

## Estimated Timeline

- Phase 1-3 (Setup): 30 minutes
- Phase 4 (Code changes): 20 minutes
- Phase 5 (DNS): 5 minutes (+ propagation time)
- Phase 6 (Testing): 30 minutes
- Phase 7 (Production): 15 minutes

**Total**: ~2 hours (excluding DNS propagation)

---

## Next Steps

1. Review this plan
2. Confirm Cloudflare account access
3. Begin Phase 1: Install cloudflared
4. Follow phases sequentially
5. Test after each phase

---

## Resources

- [Cloudflare Tunnel Docs](https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/)
- [cloudflared Downloads](https://github.com/cloudflare/cloudflared/releases)
- [WebSocket Support](https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/configuration/websockets/)
- [Windows Service Setup](https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/run-tunnel/as-a-service/windows/)

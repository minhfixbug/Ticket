# Phase 04: Flask Proxy Integration

## Context Links
- Parent plan: [plan.md](./plan.md)
- Previous phase: [phase-03-nginx-ssl-configuration.md](./phase-03-nginx-ssl-configuration.md)
- Flask app: [app/__init__.py](../../app/__init__.py)
- ProxyFix docs: https://flask.palletsprojects.com/en/3.0.x/deploying/proxy_fix/

## Overview
- **Date**: 2026-02-08
- **Description**: Configure Flask to trust proxy headers, test SocketIO over HTTPS
- **Priority**: P1
- **Implementation Status**: Pending
- **Review Status**: Not started
- **Effort**: 1h

## Key Insights
- Flask behind proxy needs X-Forwarded-* header handling
- ProxyFix middleware adjusts request environment
- SocketIO needs `async_mode='eventlet'` for production
- HTTPS requires SocketIO client to use `wss://` protocol
- Session cookies need `secure=True` for HTTPS

## Requirements

### Functional Requirements
- Flask recognizes HTTPS from X-Forwarded-Proto header
- Session cookies marked as Secure (HTTPS only)
- SocketIO connections work over WSS (secure WebSocket)
- Correct client IP logged (from X-Forwarded-For)
- CORS headers allow HTTPS domain

### Non-Functional Requirements
- No code changes to SocketIO event handlers
- Backward compatible with local development
- Environment-based configuration (dev vs prod)
- Logging shows real client IP, not proxy IP

## Architecture

### Request Flow with Proxy Headers
```
Client → Nginx (sets X-Forwarded-*)
          ↓
        Flask (ProxyFix middleware)
          ↓
        App (sees HTTPS as original protocol)
```

### SocketIO Connection
```
Client (wss://ticket.oanhhong.xyz/socket.io)
  ↓
Nginx (upgrades to WebSocket, forwards to Flask)
  ↓
Flask-SocketIO (eventlet async mode)
```

## Related Code Files

### Files to Modify
- `app/__init__.py` - Add ProxyFix middleware
- `config.py` - Update session cookie settings
- `app/templates/base.html` - Update SocketIO client URL (if hardcoded)

### Files to Create
- None

### Files to Delete
- None

## Implementation Steps

### Step 1: Install ProxyFix middleware (if not already installed)
Check `requirements.txt` for `werkzeug` (includes ProxyFix):
```bash
# Werkzeug should already be installed as Flask dependency
# No additional package needed
```

### Step 2: Update `app/__init__.py` - Add ProxyFix
```python
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix
# ... other imports ...

def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')

    # Trust proxy headers (Nginx sets 1 proxy layer)
    app.wsgi_app = ProxyFix(
        app.wsgi_app,
        x_for=1,      # X-Forwarded-For
        x_proto=1,    # X-Forwarded-Proto
        x_host=1,     # X-Forwarded-Host
        x_port=1,     # X-Forwarded-Port
        x_prefix=0    # X-Forwarded-Prefix (not used)
    )

    # ... rest of initialization ...

    return app
```

### Step 3: Update `config.py` - Secure cookies for HTTPS
```python
import os
from datetime import timedelta

class Config:
    # ... existing config ...

    # Session Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # Enable Secure cookies in production (HTTPS only)
    SESSION_COOKIE_SECURE = os.getenv('FLASK_ENV') == 'production'

    # Session lifetime
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
```

### Step 4: Update SocketIO client in templates
Check `app/templates/base.html` for SocketIO initialization:
```html
<script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
<script>
    // Auto-detect protocol (http/https) and use appropriate WebSocket
    const socket = io({
        transports: ['websocket', 'polling'],
        upgrade: true,
        rememberUpgrade: true
    });

    // Connection events
    socket.on('connect', function() {
        console.log('SocketIO connected (secure: ' + socket.io.engine.transport.name + ')');
    });

    socket.on('connect_error', function(error) {
        console.error('SocketIO connection error:', error);
    });
</script>
```

### Step 5: Verify SocketIO server config
Check `app/__init__.py` for SocketIO initialization:
```python
# Ensure SocketIO is configured correctly
socketio = SocketIO(
    app,
    cors_allowed_origins="*",  # Or specify https://ticket.oanhhong.xyz
    async_mode='eventlet',
    logger=True,
    engineio_logger=True,
    ping_timeout=60,
    ping_interval=25
)
```

### Step 6: Update environment variables
Update `.env` file:
```bash
# Set to production when deploying
FLASK_ENV=production

# Or keep as development for staging
FLASK_ENV=development
```

### Step 7: Restart Flask container
```bash
# Rebuild and restart Flask app
docker-compose build flask-app
docker-compose up -d flask-app

# Check logs for ProxyFix initialization
docker logs ticket-flask-app
```

### Step 8: Test proxy headers
```bash
# Check Flask logs for X-Forwarded-For
docker logs ticket-flask-app | grep "X-Forwarded"

# Access app and check logs show real IP, not 172.x.x.x (Docker network IP)
curl https://ticket.oanhhong.xyz
docker logs ticket-flask-app --tail 10
```

## Todo List

- [ ] Add ProxyFix middleware to `app/__init__.py`
- [ ] Configure ProxyFix with x_for=1, x_proto=1, x_host=1
- [ ] Update `config.py` with SESSION_COOKIE_SECURE setting
- [ ] Set FLASK_ENV=production in `.env` (or keep development for staging)
- [ ] Verify SocketIO client uses auto-detect protocol
- [ ] Check SocketIO server async_mode='eventlet'
- [ ] Update CORS allowed origins (if needed)
- [ ] Rebuild Flask container
- [ ] Test HTTPS redirects work correctly
- [ ] Verify session cookies have Secure flag
- [ ] Test SocketIO connection over WSS
- [ ] Check Flask logs show real client IP

## Success Criteria

- ✅ Flask recognizes HTTPS requests (request.is_secure == True)
- ✅ Session cookies have `Secure` flag set
- ✅ SocketIO connects via WSS protocol
- ✅ Flask logs show real client IP (not Docker network IP)
- ✅ No SocketIO connection errors in browser console
- ✅ Real-time features work (ticket updates, notifications)

## Risk Assessment

### Potential Issues
- **ProxyFix config wrong**: Too many/few proxy levels → Verify x_for=1 (single Nginx)
- **CORS errors**: Origin mismatch → Update cors_allowed_origins
- **SocketIO protocol mismatch**: Client uses ws:// instead of wss:// → Fix client auto-detect
- **Session loss**: Secure cookies not sent over HTTP → Ensure HTTPS redirect works
- **IP logging broken**: Logs show 172.x.x.x → ProxyFix not applied correctly

### Mitigation Strategies
- Use exactly 1 for each ProxyFix parameter (single reverse proxy)
- Test CORS with browser dev tools (check console errors)
- Verify SocketIO client library version (4.5+)
- Test session persistence across requests
- Add debug logging to verify ProxyFix headers

## Security Considerations

- **Trust proxy headers**: Only trust if Nginx is only proxy (x_for=1)
- **Secure cookies**: Prevent session hijacking over HTTP
- **CORS policy**: Restrict to specific domain in production
- **IP logging**: Useful for security auditing and rate limiting
- **Session hijacking**: HTTPS + Secure cookies + SameSite prevent attacks

## Next Steps

- Phase 5: Setup certificate auto-renewal
- Configure monitoring for certificate expiration
- Test renewal process

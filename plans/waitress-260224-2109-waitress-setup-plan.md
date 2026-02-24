# Waitress Setup Plan
## Windows Production Server for Flask Ticket System

**Date:** 2026-02-24
**Target:** Upgrade from pythonw.exe to Waitress (production WSGI server)
**System:** Service Ticket System on Windows VM (WinVM1)

---

## Executive Summary

| Current State | Target State |
|---------------|--------------|
| `pythonw.exe` + `socketio.run()` | `waitress-serve` (multi-threaded) |
| Single process (1 request at a time) | 4+ threads (concurrent requests) |
| Development mode (`debug=True`) | Production mode |
| ~57 MB memory | Optimized memory usage |

**Benefits:**
- ✅ Better performance (concurrent request handling)
- ✅ Production-ready server
- ✅ Windows-native (no compatibility issues)
- ✅ Works with Flask-SocketIO
- ✅ Minimal code changes

---

## Prerequisites Checklist

| Item | Required | Check |
|------|----------|-------|
| Windows VM access | ✅ Yes | WinVM1: 10.10.73.3 |
| Python 3.12 installed | ✅ Yes | Already running |
| Flask app working | ✅ Yes | Port 4444 active |
| pip access | ✅ Yes | For installing Waitress |
| Admin privileges | ✅ Yes | For Windows Service setup |
| cloudflared running | ✅ Yes | Service active |

---

## Architecture: Before vs After

### Before (Current)
```
┌─────────────────────────────────────────────────────────────┐
│                    Windows VM (WinVM1)                       │
│                                                              │
│  pythonw.exe (PID 10972)                                    │
│       │                                                      │
│       └─→ socketio.run(app, port=4444)                      │
│            │                                                 │
│            └─→ Single process, 1 request at a time          │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### After (Waitress)
```
┌─────────────────────────────────────────────────────────────┐
│                    Windows VM (WinVM1)                       │
│                                                              │
│  pythonw.exe                                                │
│       │                                                      │
│       └─→ waitress.serve(app, port=4444, threads=4)         │
│            │                                                 │
│            ├─→ Thread 1 ──→ Request 1                       │
│            ├─→ Thread 2 ──→ Request 2                       │
│            ├─→ Thread 3 ──→ Request 3                       │
│            └─→ Thread 4 ──→ Request 4                       │
│                                                              │
│  Result: 4 concurrent requests handled simultaneously        │
└─────────────────────────────────────────────────────────────┘
```

---

## Implementation Plan

### Phase 1: Install Waitress
**Time:** 5 minutes
**Risk:** Low

```cmd
REM On Windows VM (WinVM1)
REM Open Command Prompt as Administrator

cd C:\path\to\your\ticket\project

REM Install Waitress
pip install waitress

REM Verify installation
pip show waitress
```

**Expected output:**
```
Name: waitress
Version: 3.0.0
Summary: Waitress WSGI server
```

---

### Phase 2: Create Waitress Runner Script
**Time:** 10 minutes
**Risk:** Low

Create new file: `run_waitress.py` in project root

```python
"""
Waitress WSGI server for Flask ticket system.

Production server for Windows with multi-threading support.
Run with: python run_waitress.py
"""

from waitress import serve
from app import create_app

def main():
    """Start Waitress server with production settings."""
    app = create_app()

    # Waitress configuration
    # https://waitress.readthedocs.io/en/stable/arguments.html

    serve(
        app,
        host="0.0.0.0",
        port=4444,
        threads=4,              # Number of worker threads
        url_prefix="",
        ident="Waitress/3.0",   # Server identification string

        # Connection settings
        recv_bytes=1048576,     # Max request body size (1MB)
        send_bytes=1048576,     # Max response body size (1MB)

        # Timeout settings
        channel_timeout=120,     # Seconds to keep idle connections

        # Logging
        url_logging=True,        # Log each request

        # Security headers
        clear_untrusted_proxy_headers=True,  # Don't trust X- headers from clients
    )

if __name__ == "__main__":
    main()
```

---

### Phase 3: Test Waitress Manually
**Time:** 10 minutes
**Risk:** Low

```cmd
REM Stop current Flask app (if running)
REM Find and kill the process
tasklist | findstr python
taskkill /PID 10972 /F

REM Start with Waitress
python run_waitress.py
```

**Expected output:**
```
INFO:waitress:Serving on http://0.0.0.0:4444
```

**Verification:**
```cmd
REM Test the application
REM Open browser: https://ticket.oanhhong.xyz

REM OR use curl
curl http://localhost:4444/health
```

**Expected response:**
```json
{"status":"ok","env":"prod","db_host":"localhost","db_port":"3636","db_name":"ticket_system"}
```

---

### Phase 4: Create Windows Service Wrapper
**Time:** 20 minutes
**Risk:** Medium

**Option A: Using NSSM (Non-Sucking Service Manager)** ✅ **Recommended**

```cmd
REM 1. Download NSSM
REM https://nssm.cc/download

REM 2. Install service
nssm install TicketSystem C:\Python312\pythonw.exe "C:\path\to\project\run_waitress.py"

REM 3. Configure service
nssm set TicketSystem AppDirectory "C:\path\to\project"
nssm set TicketSystem DisplayName "Ticket System - Waitress Server"
nssm set TicketSystem Description "Flask ticket system with Waitress WSGI server"
nssm set TicketSystem Start SERVICE_AUTO_START

REM 4. Set up log files
nssm set TicketSystem StdoutLog "C:\ticket-system\logs\waitress.log"
nssm set TicketSystem StderrLog "C:\ticket-system\logs\waitress-error.log"

REM 5. Start service
nssm start TicketSystem

REM 6. Verify
sc query TicketSystem
```

**Option B: Using Python Service Wrapper (pywin32)**

```cmd
REM Install pywin32
pip install pywin32
```

Create `win_service.py`:
```python
"""
Windows Service wrapper for Waitress server.

Install: python win_service.py install
Start:   python win_service.py start
Stop:    python win_service.py stop
Remove:  python win_service.py remove
"""

import sys
import win32service
import win32serviceutil
import win32event
import servicemanager
from waitress import serve
from app import create_app


class TicketSystemService(win32serviceutil.ServiceFramework):
    """Windows Service for Ticket System."""

    _svc_name_ = "TicketSystemWaitress"
    _svc_display_name_ = "Ticket System - Waitress Server"
    _svc_description_ = "Flask ticket system with Waitress WSGI server"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self.is_alive = True

    def SvcStop(self):
        """Stop the service."""
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)
        self.is_alive = False
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STOPPED,
            ("Ticket System service stopped",),
        )

    def SvcDoRun(self):
        """Start the service."""
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            ("Ticket System service started",),
        )

        app = create_app()

        # Run Waitress in a way that can be stopped
        self.main(app)

    def main(self, app):
        """Main service loop."""
        import threading

        def run_waitress():
            serve(
                app,
                host="0.0.0.0",
                port=4444,
                threads=4,
                url_prefix="",
            )

        # Run Waitress in a separate thread
        server_thread = threading.Thread(target=run_waitress, daemon=True)
        server_thread.start()

        # Wait for stop event
        win32event.WaitForSingleObject(self.hWaitStop, win32event.INFINITE)

        # Note: Waitress doesn't have a clean shutdown mechanism
        # The thread will be terminated when service stops


if __name__ == "__main__":
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(TicketSystemService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(TicketSystemService)
```

Install service:
```cmd
python win_service.py install
python win_service.py start

REM Verify
sc query TicketSystemWaitress
```

---

### Phase 5: Update Configuration Files
**Time:** 5 minutes
**Risk:** Low

**Update `requirements.txt`:**
```
# Add Waitress
waitress==3.0.0
```

**Update deployment diagram documentation:**
- Change "pythonw.exe" to "pythonw.exe + Waitress"
- Add "threads=4" specification
- Update "WSGI Server" field

---

### Phase 6: Switch Over from Old to New
**Time:** 15 minutes
**Risk:** Medium (downtime expected)

**Steps:**

1. **Prepare maintenance window** (notify users if needed)

2. **Stop old service:**
```cmd
REM Stop old pythonw.exe process
tasklist | findstr python
taskkill /PID <old_pid> /F
```

3. **Stop old cloudflared (temporarily):**
```cmd
net stop cloudflared
```

4. **Start new Waitress service:**
```cmd
REM Option A: NSSM service
nssm start TicketSystem

REM Option B: Python service
python win_service.py start

REM Verify service is running
sc query TicketSystem
```

5. **Verify application:**
```cmd
REM Test health endpoint
curl http://localhost:4444/health

REM Test via tunnel
curl https://ticket.oanhhong.xyz/health
```

6. **Start cloudflared:**
```cmd
net start cloudflared
```

7. **Full end-to-end test:**
   - Open https://ticket.oanhhong.xyz in browser
   - Log in with test account
   - Create a ticket
   - Send a message
   - Verify real-time updates work

---

## Configuration Options

### Waitress Thread Count

| Traffic Level | Recommended Threads |
|---------------|---------------------|
| Low (1-10 concurrent users) | 2-4 |
| Medium (10-50 concurrent users) | 4-8 |
| High (50+ concurrent users) | 8-16 |

**For your internal ticket system:** Start with **4 threads**

### Memory Considerations

| Threads | Estimated Memory | Notes |
|---------|------------------|-------|
| 2 | ~100 MB | Minimal usage |
| 4 | ~150 MB | Good starting point |
| 8 | ~250 MB | Higher concurrency |
| 16 | ~450 MB | Heavy traffic |

---

## Rollback Plan

If something goes wrong:

### Quick Rollback (5 minutes)
```cmd
REM 1. Stop Waitress service
nssm stop TicketSystem
REM or
python win_service.py stop

REM 2. Start old way
python run.py

REM 3. Verify
curl http://localhost:4444/health
```

### Complete Rollback
```cmd
REM 1. Remove Waitress service
nssm remove TicketSystem confirm
REM or
python win_service.py remove

REM 2. Restore original run.py
REM (keep backup before modifications)

REM 3. Start original
python run.py
```

---

## Testing Checklist

| Test | Command | Expected Result |
|------|---------|-----------------|
| Health check | `curl localhost:4444/health` | `{"status":"ok"...}` |
| Via tunnel | `curl https://ticket.oanhhong.xyz/health` | `{"status":"ok"...}` |
| Login | Browser login page | Successful login |
| Create ticket | Create new ticket | Ticket created |
| Real-time chat | Send message in ticket | Message appears immediately |
| File upload | Upload attachment | Upload succeeds |
| PDF report | Download service report | PDF downloads |
| Concurrent load | Open 4 browsers, click simultaneously | All requests handled |
| Service restart | `nssm restart TicketSystem` | Service restarts successfully |

---

## Monitoring & Logging

### Log Files Location
```
C:\ticket-system\logs\
├── waitress.log          # Access logs
├── waitress-error.log    # Error logs
└── application.log       # Flask app logs
```

### Key Metrics to Monitor
- Response time
- Error rate
- Thread utilization
- Memory usage
- CPU usage

### Check Service Status
```cmd
REM Service status
sc query TicketSystem

REM Recent log entries
type C:\ticket-system\logs\waitress.log | more

REM Check for errors
findstr /i "error" C:\ticket-system\logs\waitress-error.log
```

---

## Troubleshooting

### Issue: Port 4444 already in use
```cmd
REM Find what's using the port
netstat -ano | findstr :4444

REM Kill the process
taskkill /PID <pid> /F
```

### Issue: Service won't start
```cmd
REM Check event viewer
eventvwr.msc

REM Check logs
type C:\ticket-system\logs\waitress-error.log

REM Test manually first
python run_waitress.py
```

### Issue: SocketIO not working
```cmd
REM Verify eventlet is installed
pip list | findstr eventlet

REM Check if WebSocket connections work
REM Open browser DevTools → Network → WS
```

---

## Post-Implementation Tasks

### Update Documentation
- [ ] Update deployment diagram with Waitress
- [ ] Update runbook with new service commands
- [ ] Document rollback procedure
- [ ] Update system architecture document

### Update Monitoring
- [ ] Add Waitress service to monitoring dashboard
- [ ] Set up log rotation for log files
- [ ] Configure alerts for service failures

### Performance Testing
- [ ] Load test with concurrent users
- [ ] Monitor memory usage over time
- [ ] Adjust thread count if needed

---

## Summary

| Phase | Task | Time | Risk |
|-------|------|------|------|
| 1 | Install Waitress | 5 min | Low |
| 2 | Create runner script | 10 min | Low |
| 3 | Manual testing | 10 min | Low |
| 4 | Windows Service setup | 20 min | Medium |
| 5 | Update configs | 5 min | Low |
| 6 | Cutover | 15 min | Medium |
| **Total** | | **65 min** | **Medium** |

---

## Success Criteria

- ✅ Waitress service running as Windows Service
- ✅ Application accessible via https://ticket.oanhhong.xyz
- ✅ All features working (login, tickets, chat, uploads)
- ✅ Concurrent requests handled (test with 4+ simultaneous users)
- ✅ Service auto-starts on Windows boot
- ✅ Logs being written

---

## Files to Create/Modify

| File | Action | Location |
|------|--------|----------|
| `run_waitress.py` | Create | Project root |
| `win_service.py` | Create | Project root |
| `requirements.txt` | Modify | Add `waitress==3.0.0` |
| `deployment-diagram.md` | Modify | Update WSGI server info |

---

**Document:** Waitress Setup Plan
**Date:** 2026-02-24
**Status:** Ready for Implementation
**Estimated Duration:** 1-2 hours

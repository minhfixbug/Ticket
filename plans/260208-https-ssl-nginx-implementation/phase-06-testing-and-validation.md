# Phase 06: Testing & Validation

## Context Links
- Parent plan: [plan.md](./plan.md)
- Previous phase: [phase-05-auto-renewal-setup.md](./phase-05-auto-renewal-setup.md)
- SSL Labs: https://www.ssllabs.com/ssltest/

## Overview
- **Date**: 2026-02-08
- **Description**: Comprehensive testing of HTTPS implementation and validation
- **Priority**: P1
- **Implementation Status**: Pending
- **Review Status**: Not started
- **Effort**: 0.5h

## Key Insights
- SSL Labs provides detailed security analysis (aim for A+ rating)
- Browser dev tools show WebSocket protocol (ws:// vs wss://)
- Security headers visible in HTTP response
- Certificate chain validation ensures trust
- Real-world testing across browsers/devices important

## Requirements

### Functional Requirements
- HTTPS accessible from all major browsers
- HTTP auto-redirects to HTTPS
- SocketIO real-time features work over HTTPS
- All security headers present
- Certificate chain valid and trusted

### Non-Functional Requirements
- SSL Labs rating: A or A+ (target: A+)
- No mixed content warnings (HTTP resources on HTTPS page)
- WebSocket connections stable over WSS
- Performance acceptable (HTTP/2 should improve speed)
- Mobile browser compatibility

## Architecture

### Testing Layers
1. **SSL/TLS Layer**: Certificate validity, protocol version, cipher suites
2. **HTTP Layer**: Redirects, headers, HSTS
3. **Application Layer**: Flask app functionality, session cookies
4. **WebSocket Layer**: SocketIO connections, real-time updates

## Related Code Files

### Files to Modify
- None (testing only)

### Files to Create
- `tests/https-test-checklist.md` - Test results documentation

### Files to Delete
- None

## Implementation Steps

### Step 1: SSL Labs Test
```bash
# Visit SSL Labs (manual test)
# https://www.ssllabs.com/ssltest/analyze.html?d=ticket.oanhhong.xyz

# Expected results:
# - Overall Rating: A or A+
# - Certificate: 100%
# - Protocol Support: TLS 1.2, TLS 1.3
# - Key Exchange: Strong
# - Cipher Strength: Strong
```

### Step 2: Test HTTPS Access
```bash
# Test HTTPS with curl
curl -I https://ticket.oanhhong.xyz

# Expected:
# HTTP/2 200
# strict-transport-security: max-age=31536000; includeSubDomains
# x-frame-options: SAMEORIGIN
# x-content-type-options: nosniff
# content-security-policy: ...

# Test HTTP redirect
curl -I http://ticket.oanhhong.xyz
# Expected: HTTP/1.1 301 Moved Permanently
# Location: https://ticket.oanhhong.xyz/
```

### Step 3: Verify Certificate
```bash
# Check certificate details
echo | openssl s_client -servername ticket.oanhhong.xyz -connect ticket.oanhhong.xyz:443 2>/dev/null | openssl x509 -noout -text

# Verify expiration date
echo | openssl s_client -servername ticket.oanhhong.xyz -connect ticket.oanhhong.xyz:443 2>/dev/null | openssl x509 -noout -dates

# Check certificate chain
echo | openssl s_client -servername ticket.oanhhong.xyz -connect ticket.oanhhong.xyz:443 -showcerts
```

### Step 4: Test Security Headers
```bash
# Full header inspection
curl -I https://ticket.oanhhong.xyz

# Check specific headers
curl -s -D- https://ticket.oanhhong.xyz -o /dev/null | grep -i "strict-transport-security"
curl -s -D- https://ticket.oanhhong.xyz -o /dev/null | grep -i "x-frame-options"
curl -s -D- https://ticket.oanhhong.xyz -o /dev/null | grep -i "x-content-type-options"
curl -s -D- https://ticket.oanhhong.xyz -o /dev/null | grep -i "content-security-policy"
```

### Step 5: Test SocketIO over HTTPS
```javascript
// Open browser console on https://ticket.oanhhong.xyz
// Check SocketIO connection

// In browser dev tools console:
console.log('SocketIO transport:', socket.io.engine.transport.name);
console.log('SocketIO connected:', socket.connected);

// Network tab -> WS filter
// Should see: wss://ticket.oanhhong.xyz/socket.io/?EIO=4&transport=websocket
```

### Step 6: Browser Compatibility Test
Test on multiple browsers:
- **Chrome/Edge**: Check for any warnings
- **Firefox**: Verify certificate trust
- **Safari**: Test on macOS/iOS
- **Mobile browsers**: Test responsive + HTTPS

### Step 7: Functional Testing Checklist
```
[ ] Login page loads over HTTPS
[ ] User can log in successfully
[ ] Session cookies have Secure flag set
[ ] Dashboard loads without mixed content warnings
[ ] Create new ticket works
[ ] Real-time chat messages appear instantly (SocketIO)
[ ] File uploads work
[ ] Notifications appear in real-time
[ ] Logout works correctly
[ ] HTTP URLs redirect to HTTPS
```

### Step 8: Performance Testing
```bash
# Test page load time
curl -w "@curl-format.txt" -o /dev/null -s https://ticket.oanhhong.xyz

# Create curl-format.txt:
time_namelookup:  %{time_namelookup}s\n
time_connect:     %{time_connect}s\n
time_appconnect:  %{time_appconnect}s\n
time_pretransfer: %{time_pretransfer}s\n
time_starttransfer: %{time_starttransfer}s\n
time_total:       %{time_total}s\n
```

### Step 9: Edge Cases Testing
```
[ ] Test with expired session
[ ] Test with invalid SSL (should fail gracefully)
[ ] Test concurrent SocketIO connections
[ ] Test large file upload over HTTPS
[ ] Test session persistence across page reloads
[ ] Test WebSocket reconnection after network interruption
```

## Todo List

- [ ] Run SSL Labs test (aim for A+ rating)
- [ ] Test HTTPS access from external network
- [ ] Verify HTTP to HTTPS redirect works
- [ ] Check certificate validity and expiration
- [ ] Verify all security headers present
- [ ] Test SocketIO over WSS protocol
- [ ] Check browser dev tools for mixed content warnings
- [ ] Test on Chrome, Firefox, Safari
- [ ] Test on mobile browsers (iOS, Android)
- [ ] Verify session cookies have Secure flag
- [ ] Test all main user flows (login, create ticket, chat)
- [ ] Test file uploads over HTTPS
- [ ] Verify real-time notifications work
- [ ] Check performance (page load times)
- [ ] Document test results

## Success Criteria

- ✅ SSL Labs rating: A or A+
- ✅ HTTPS loads without warnings in all browsers
- ✅ HTTP redirects to HTTPS (301)
- ✅ All security headers present
- ✅ Certificate chain valid
- ✅ SocketIO connects via WSS
- ✅ No mixed content warnings
- ✅ Real-time features work correctly
- ✅ Session persistence works
- ✅ All user flows functional

## Risk Assessment

### Potential Issues
- **Mixed content**: HTTP resources on HTTPS page → Audit all resource URLs
- **SocketIO fails**: WebSocket upgrade issues → Check Nginx proxy headers
- **Session loss**: Secure cookies not sent → Verify HTTPS everywhere
- **Browser warnings**: Certificate trust issues → Check certificate chain
- **Performance degradation**: SSL overhead → HTTP/2 should compensate

### Mitigation Strategies
- Use browser dev tools to identify mixed content
- Test SocketIO with verbose logging enabled
- Verify all cookies have Secure flag
- Use certificate chain validation tools
- Monitor performance metrics before/after HTTPS

## Security Considerations

- **Certificate validation**: Ensure full chain trusted by browsers
- **HSTS header**: Prevents downgrade attacks
- **Security headers**: Protect against XSS, clickjacking
- **Secure cookies**: Prevent session hijacking
- **Protocol versions**: Only TLS 1.2+ (no older protocols)

## Next Steps

- Phase 7: Document deployment process
- Update docs/deployment-guide.md
- Create troubleshooting guide

# Phase 02A: Self-signed Certificate Generation (Local Testing)

## Context Links
- Parent plan: [plan.md](./plan.md)
- Previous phase: [phase-01-nginx-reverse-proxy-setup.md](./phase-01-nginx-reverse-proxy-setup.md)
- OpenSSL docs: https://www.openssl.org/docs/

## Overview
- **Date**: 2026-02-08
- **Description**: Generate self-signed SSL certificate for local HTTPS testing
- **Priority**: P1
- **Implementation Status**: Pending
- **Review Status**: Not started
- **Effort**: 0.5h

## Key Insights
- Self-signed certs are NOT trusted by browsers (security warning expected)
- Quick to generate, no internet access needed
- Valid for testing HTTPS functionality locally
- Will be replaced with Let's Encrypt cert when going public
- No automatic renewal needed (long validity period)

## Requirements

### Functional Requirements
- Generate SSL certificate for ticket.oanhhong.xyz
- Certificate includes private key
- Valid for 365 days (1 year)
- Works with Nginx SSL configuration
- Supports domain name in CN (Common Name)

### Non-Functional Requirements
- Quick generation (no external dependencies)
- No verification process needed
- Works without internet access
- Stored in Docker volume for persistence

## Architecture

### Certificate Generation Flow
```
OpenSSL → Generate RSA 2048-bit key pair
  ↓
Create X.509 certificate (self-signed)
  ↓
Store in nginx/ssl/ directory
  ↓
Mount to Nginx container
```

### File Locations
- Private key: `nginx/ssl/selfsigned.key`
- Certificate: `nginx/ssl/selfsigned.crt`
- Nginx mount: `/etc/nginx/ssl/`

## Related Code Files

### Files to Modify
- `docker-compose.yml` - Add SSL volume mount for nginx

### Files to Create
- `nginx/ssl/selfsigned.key` - Private key
- `nginx/ssl/selfsigned.crt` - Certificate

### Files to Delete
- None

## Implementation Steps

### Step 1: Create SSL directory
```bash
mkdir -p nginx/ssl
```

### Step 2: Generate self-signed certificate
```bash
# Generate certificate and private key in one command
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/selfsigned.key \
  -out nginx/ssl/selfsigned.crt \
  -subj "/C=VN/ST=HoChiMinh/L=HoChiMinh/O=TicketSystem/OU=IT/CN=ticket.oanhhong.xyz"

# Explanation:
# -x509: Output self-signed certificate instead of certificate request
# -nodes: Don't encrypt private key (no passphrase)
# -days 365: Valid for 1 year
# -newkey rsa:2048: Generate 2048-bit RSA key
# -keyout: Output private key file
# -out: Output certificate file
# -subj: Certificate subject info (CN must match domain)
```

### Step 3: Set correct permissions
```bash
# Private key should be readable only by owner
chmod 600 nginx/ssl/selfsigned.key

# Certificate can be world-readable
chmod 644 nginx/ssl/selfsigned.crt

# Verify permissions
ls -la nginx/ssl/
```

### Step 4: Verify certificate details
```bash
# View certificate information
openssl x509 -in nginx/ssl/selfsigned.crt -text -noout

# Check important fields:
# - Issuer: Should match Subject (self-signed)
# - Subject: CN=ticket.oanhhong.xyz
# - Validity: Not Before / Not After dates
# - Public Key: RSA 2048 bit
```

### Step 5: Test certificate with OpenSSL
```bash
# Verify certificate matches private key
openssl x509 -noout -modulus -in nginx/ssl/selfsigned.crt | openssl md5
openssl rsa -noout -modulus -in nginx/ssl/selfsigned.key | openssl md5

# If hashes match, certificate and key are paired correctly
```

### Step 6: Update docker-compose.yml
Add SSL volume mount to nginx service:
```yaml
  nginx:
    image: nginx:alpine
    container_name: ticket-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro  # Self-signed cert mount
    depends_on:
      flask-app:
        condition: service_healthy
    networks:
      - ticket-network
```

### Step 7: Create DH parameters (optional, for better security)
```bash
# Generate Diffie-Hellman parameters (takes 1-5 minutes)
openssl dhparam -out nginx/ssl/dhparam.pem 2048

# This improves SSL security but is optional for self-signed testing
```

## Todo List

- [ ] Create `nginx/ssl/` directory
- [ ] Generate self-signed certificate with OpenSSL
- [ ] Set CN to ticket.oanhhong.xyz
- [ ] Set validity to 365 days
- [ ] Set correct file permissions (600 for key, 644 for cert)
- [ ] Verify certificate details with OpenSSL
- [ ] Verify key and cert are paired correctly
- [ ] Update docker-compose.yml with SSL volume mount
- [ ] Optional: Generate DH parameters
- [ ] Document certificate location for Phase 3

## Success Criteria

- ✅ Certificate file exists at `nginx/ssl/selfsigned.crt`
- ✅ Private key exists at `nginx/ssl/selfsigned.key`
- ✅ Certificate CN matches ticket.oanhhong.xyz
- ✅ Certificate valid for 365 days
- ✅ Key and certificate modulus hashes match
- ✅ Correct file permissions set
- ✅ Volume mount configured in docker-compose.yml

## Risk Assessment

### Potential Issues
- **Wrong CN**: Browser shows different domain warning → Set CN=ticket.oanhhong.xyz
- **Permission errors**: Nginx can't read key → Set chmod 644 on cert
- **Key mismatch**: Cert doesn't match key → Regenerate both together
- **Browser trust**: Browser shows warning → Expected for self-signed, users must accept

### Mitigation Strategies
- Use exact domain name in CN field
- Set proper file permissions (600 for key, 644 for cert)
- Generate key and cert in single OpenSSL command
- Document browser warning acceptance process

## Security Considerations

### For Local Testing (Current)
- ⚠️ **Not trusted**: Browser will show security warning
- ⚠️ **No verification**: Anyone can create self-signed cert
- ✅ **Encryption**: Traffic still encrypted (protects against passive eavesdropping)
- ⚠️ **No identity proof**: Doesn't prove you own the domain

### What Self-signed Certificate Provides
- ✅ Encryption in transit (TLS/SSL)
- ✅ HTTPS functionality testing
- ✅ WebSocket Secure (WSS) testing
- ❌ Browser trust (will show warnings)
- ❌ Public credibility

### Browser Warning Example
```
⚠️ Your connection is not private
Attackers might be trying to steal your information from
ticket.oanhhong.xyz (for example, passwords, messages, or credit cards).

NET::ERR_CERT_AUTHORITY_INVALID

[Back to safety] [Advanced] → [Proceed to ticket.oanhhong.xyz (unsafe)]
```

Users must click "Advanced" → "Proceed to ... (unsafe)" to access site.

## Browser Certificate Trust (Optional)

### Trust self-signed cert in browser (for easier testing)

**Chrome/Edge (Windows)**:
1. Click padlock → Certificate → Details → Copy to File
2. Import to: Trusted Root Certification Authorities
3. Restart browser

**Firefox**:
1. Click padlock → Connection not secure → More information
2. View Certificate → Details → Export
3. Settings → Privacy & Security → Certificates → Import
4. Trust for websites

**Note**: This is optional and only for development convenience.

## Next Steps

- Phase 3: Configure Nginx to use self-signed certificate
- Setup HTTPS on port 443
- Configure HTTP to HTTPS redirect

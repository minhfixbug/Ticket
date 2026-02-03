# Docker Security and Production Deployment Research Report

**Research Date:** 2026-02-03
**Work Context:** D:/ticket
**Focus:** Production-ready Docker deployment with security hardening

---

## Executive Summary

This report consolidates best practices for deploying Docker containers in production with emphasis on security hardening, secrets management, network isolation, SSL/TLS termination, logging/monitoring, backup strategies, resource limits, and production configuration overrides.

Key findings prioritize: non-root users, read-only filesystems, dedicated secrets management, user-defined bridge networks, nginx reverse proxy for SSL termination, centralized logging with rotation, MySQL volume backup strategies with 3-2-1 rule, container resource limits via cgroups, and security-first Docker Compose configurations.

---

## 1. Docker Security Best Practices

### 1.1 Non-Root Users

**Principle of Least Privilege**
Running containers as non-root is fundamental security practice in 2026. If attacker compromises container, they won't automatically have root access on host system.

**Key Benefits:**
- Mitigates privilege escalation risks
- Reduces attack surface (no unrestricted filesystem access)
- Prevents unauthorized modifications/deletions of critical system files

**Implementation:**
```dockerfile
# Dockerfile example
RUN groupadd -r appuser && useradd -r -g appuser appuser
USER appuser
```

**Docker Compose:**
```yaml
services:
  web:
    user: "1000:1000"  # non-root UID:GID
```

**Advanced: Rootless Mode**
Run Docker daemon itself without root privileges on host for maximum security isolation.

**Caution:** Adding users to `docker` Unix group grants root-level privileges - consider security implications.

### 1.2 Read-Only Filesystems

**Immutability Benefits:**
- Prevents write/modification operations during runtime
- Attackers cannot alter system binaries, inject scripts, or overwrite configs
- Significantly hinders persistent foothold establishment

**Implementation:**
```yaml
services:
  web:
    read_only: true
    tmpfs:
      - /tmp
      - /var/log
```

**Best Practice:** Mount specific writable volumes for logs, cache, temp data while keeping core system protected.

**Testing Tip:** Use system tracing tools during testing to discover all write paths applications need.

---

## 2. Secrets Management

### 2.1 Why Environment Variables Are Insecure

**Critical Vulnerabilities:**
- Stored in plain text in container environment/memory
- Easily accessed via `docker inspect` or `docker exec <container> env`
- Prone to accidental commits to source code repositories
- Leaked in CI/CD pipeline logs
- Easily dumped in compromised containers

### 2.2 Recommended Secrets Management Solutions

**Docker Secrets (Swarm Mode):**
- Encrypted at rest and in transit within Swarm cluster
- Mounted as files in `/run/secrets/` directory
- Only accessible to explicitly granted services

**Docker Compose Secrets (Standalone):**
```yaml
secrets:
  db_password:
    file: ./secrets/db_password.txt

services:
  web:
    secrets:
      - db_password
```

**External Secrets Managers (Production-Grade):**
- HashiCorp Vault
- AWS Secrets Manager
- Azure Key Vault
- Doppler
- Kubernetes Secrets

**File-Based Secret Pattern:**
```yaml
services:
  wordpress:
    environment:
      WORDPRESS_DB_PASSWORD_FILE: /run/secrets/db_password
```

Many official Docker images support `_FILE` variants for environment variables.

### 2.3 Best Practices

- Separate non-sensitive configs from sensitive secrets
- Read secrets from files, not environment variables
- Rotate secrets regularly
- Never embed secrets in Dockerfiles or docker-compose.yml
- Use runtime secret injection, not build-time

---

## 3. Network Isolation

### 3.1 Bridge Network Security

**Default Bridge Network:**
- Basic isolation between host and container network spaces
- Containers communicate via IP addresses
- No DNS resolution by default
- Limited security controls

**User-Defined Bridge Networks (Recommended):**
```yaml
networks:
  frontend:
  backend:

services:
  web:
    networks:
      - frontend

  db:
    networks:
      - backend
```

**Benefits:**
- DNS-based container discovery
- Better isolation and security
- Automatic service name resolution
- Granular network segmentation

### 3.2 Network Security Best Practices

**Limit Port Exposure:**
```yaml
services:
  web:
    ports:
      - "127.0.0.1:8080:80"  # Bind to localhost only
```

**Disable Inter-Container Communication (if not needed):**
```yaml
networks:
  isolated:
    driver: bridge
    driver_opts:
      com.docker.network.bridge.enable_icc: "false"
```

**Network Isolation Strategy:**
- Place web and database on separate private networks
- Limit database network to no internet access
- Apply principle of least privilege

**Firewall Rules:**
Implement firewall rules on host for additional network security layer.

**Avoid `--network host`:**
Removes network namespace isolation - only use when absolutely essential.

### 3.3 When to Avoid Bridge Networks

- Multi-host container deployments
- Kubernetes/orchestrator environments
- Large-scale distributed systems (use overlay networks)
- Service discovery between nodes requirements

---

## 4. SSL/TLS Termination Strategies

### 4.1 Nginx Reverse Proxy Architecture

**Production Setup Components:**
- Nginx exposed on ports 80 (HTTP) and 443 (HTTPS)
- SSL termination at reverse proxy layer
- Path-based routing to backend services
- Load balancing across container replicas
- Health checks for reliability
- Certbot container for Let's Encrypt certificate management

**Benefits:**
- Single public entry point for multiple services
- Offloads encryption/decryption from backend services
- Backend services communicate over plain HTTP
- Simplified backend configuration
- Automated certificate management
- Centralized security headers

### 4.2 Docker Compose Configuration

```yaml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - ./certbot/conf:/etc/letsencrypt:ro
      - ./certbot/www:/var/www/certbot:ro
    networks:
      - frontend
    restart: unless-stopped

  certbot:
    image: certbot/certbot
    volumes:
      - ./certbot/conf:/etc/letsencrypt
      - ./certbot/www:/var/www/certbot
    entrypoint: "/bin/sh -c 'trap exit TERM; while :; do certbot renew; sleep 12h & wait $${!}; done;'"
```

### 4.3 Nginx Configuration Examples

**HTTP to HTTPS Redirect:**
```nginx
server {
    listen 80;
    server_name example.com;
    location / {
        return 301 https://$host$request_uri;
    }
}
```

**SSL Configuration with Path Routing:**
```nginx
server {
    listen 443 ssl http2;
    server_name example.com;

    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;

    location /api/ {
        proxy_pass http://backend:5000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**WebSocket Support:**
```nginx
location /ws/ {
    proxy_pass http://backend:5000/;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
}
```

### 4.4 Alternative: Traefik

For greater automation, Traefik can automatically discover and configure routes for Docker containers with label-based configuration.

---

## 5. Logging and Monitoring

### 5.1 Logging Driver Selection

**Simple Deployments:**
- `json-file` (default, stores logs on host)
- `local` (optimized for performance)

**Centralized Logging (Production):**
- `fluentd`
- `syslog`
- `journald`
- Splunk driver
- ELK Stack (Elasticsearch, Logstash, Kibana)
- Graylog

### 5.2 Log Configuration Best Practices

**Always Configure Log Rotation:**
```yaml
services:
  web:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

**Structured Logging:**
Applications should output JSON-formatted logs for better parsing, filtering, and analysis.

**Direct Logs to stdout/stderr:**
```dockerfile
# Don't write to files inside container
# CMD ["python", "app.py"]  # Logs go to stdout
```

Never write logs to files within container (e.g., `/var/log`). Let Docker/orchestrator handle log collection.

### 5.3 Docker Compose Logging Standardization

**YAML Anchors for Consistency:**
```yaml
x-logging: &default-logging
  driver: "json-file"
  options:
    max-size: "10m"
    max-file: "3"

services:
  web:
    logging: *default-logging

  db:
    logging: *default-logging
```

### 5.4 Monitoring Best Practices

- Monitor log disk usage continuously
- Implement emergency log truncation procedures
- Set up health checks (verify actual functionality, not just HTTP 200)
- Configure resource monitoring alerts
- Use centralized dashboards (Prometheus + Grafana)

---

## 6. MySQL Backup Strategies

### 6.1 Backup Types

**Logical Backups (mysqldump):**
```bash
docker exec mysql-container mysqldump \
  --single-transaction \
  --routines \
  --triggers \
  --all-databases \
  -u root -p > /backup/mysql-backup-$(date +%Y%m%d).sql
```

**Advantages:** Portable across versions, suitable for migrations
**Disadvantages:** Slower for large databases
**Critical Flag:** `--single-transaction` for InnoDB consistency

**Physical Backups:**
- Direct file copying from data directory
- Faster for large databases
- Supports point-in-time recovery with binary logs

**Binary Log Backups:**
Essential for point-in-time recovery in mission-critical systems.

### 6.2 Docker Volume Backup

**Direct Volume Backup:**
```bash
docker run --rm \
  -v mysql-data:/data \
  -v $HOME/mysql-backup:/backup \
  ubuntu tar czf /backup/mysql-data-$(date +%Y%m%d).tar.gz -C /data .
```

**Docker Compose Volume Definition:**
```yaml
volumes:
  mysql-data:
    driver: local
  mysql-backup:
    driver: local

services:
  mysql:
    volumes:
      - mysql-data:/var/lib/mysql
      - mysql-backup:/backup
```

### 6.3 The 3-2-1 Backup Rule (Mandatory)

**3 copies** of data
**2 different** storage types
**1 copy** off-site

**Example Implementation:**
1. Local backup on server (production volume)
2. NAS/network storage (daily dumps)
3. Cloud storage (S3, Google Cloud Storage, Azure Blob)

### 6.4 Backup Best Practices

**Retention Policy Example:**
- Daily backups: Keep 7 days
- Weekly backups: Keep 4 weeks
- Monthly backups: Keep 12 months

**Automation:**
```yaml
services:
  mysql-backup:
    image: mysql:8.0
    volumes:
      - mysql-data:/var/lib/mysql:ro
      - mysql-backup:/backup
      - ./scripts/backup.sh:/backup.sh:ro
    entrypoint: /bin/sh -c "while true; do /backup.sh; sleep 86400; done"
```

**Security:**
- Encrypt backups with AES-256
- Store encryption keys separately
- Use secure transfer protocols (SFTP, HTTPS)
- Restrict backup file permissions
- Rotate encryption keys periodically

**Testing:**
Regularly test backup restoration process to ensure viability.

**Cloud-Hosted MySQL:**
Use native backup solutions (AWS RDS, Google Cloud SQL) with automated backups, point-in-time recovery, and cross-region replication.

---

## 7. Container Resource Limits

### 7.1 Why Resource Limits Are Critical

Without limits, single misbehaving container can:
- Consume excessive CPU/memory
- Cause performance degradation across system
- Trigger system-wide outages
- Affect other containers and host

Docker uses Linux cgroups to enforce resource constraints.

### 7.2 Memory Limits

**Hard Limit:**
```yaml
services:
  web:
    deploy:
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 256M
```

**CLI Equivalent:**
```bash
docker run -m 512m --memory-reservation=256m nginx
```

**Memory Options:**
- `--memory` / `-m`: Hard limit (OOM killer terminates if exceeded)
- `--memory-reservation`: Soft limit (encourages staying below)
- `--memory-swap`: Total memory (RAM + swap)
- `--kernel-memory`: Max kernel memory
- `--memory-swappiness`: Swap usage percentage (0-100)

**Minimum:** 6MB for all memory limits

### 7.3 CPU Limits

**Hard Limit (CPU Cores):**
```yaml
services:
  web:
    deploy:
      resources:
        limits:
          cpus: '1.5'
        reservations:
          cpus: '0.5'
```

**CLI Equivalent:**
```bash
docker run --cpus="1.5" nginx
```

**CPU Options:**
- `--cpus`: Hard limit on CPU cores
- `--cpu-shares`: Relative weight (default 1024)
- `--cpu-period`: CPU cycle length in microseconds
- `--cpu-quota`: Microseconds per period

**Example (50% of single core):**
```bash
docker run --cpu-period=50000 --cpu-quota=25000 nginx
```

### 7.4 Production Best Practices

**Resource limits are not optional** - mandatory for production stability.

**Monitoring-Based Tuning:**
1. Set initial conservative limits
2. Monitor actual resource consumption
3. Adjust limits based on real usage patterns
4. Leave headroom for traffic spikes

**Docker Compose Example:**
```yaml
services:
  web:
    image: nginx:alpine
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 1G
        reservations:
          cpus: '0.5'
          memory: 256M
      restart_policy:
        condition: on-failure
        max_attempts: 3
```

---

## 8. Docker Compose Production Overrides

### 8.1 Security Hardening Checklist

**Image Hardening:**
- Minimal base images (Alpine, Distroless, Chainguard)
- Multi-stage builds (remove build tools from production)
- Non-root user execution
- Vulnerability scanning (Trivy, Grype, Snyk) in CI/CD
- Trusted images only (Docker Official Images)
- Pin specific versions (never use `latest` tag)

**Runtime Hardening:**
```yaml
services:
  web:
    cap_drop:
      - ALL
    cap_add:
      - NET_BIND_SERVICE
    security_opt:
      - no-new-privileges:true
      - apparmor=docker-default
    read_only: true
    tmpfs:
      - /tmp
      - /var/run
```

**Linux Capabilities:**
Drop unnecessary capabilities, grant only essential ones.

**Security Profiles:**
- AppArmor
- Seccomp
- SELinux

### 8.2 Development vs Production Overrides

**Development (docker-compose.override.yml):**
```yaml
services:
  web:
    build: .
    ports:
      - "8000:8000"  # Expose for debugging
    environment:
      - DEBUG=true
    volumes:
      - ./app:/app  # Live reloading
```

**Production (docker-compose.prod.yml):**
```yaml
services:
  web:
    image: registry.example.com/app:v1.2.3  # Pre-built image
    environment:
      - DEBUG=false
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 1G
      restart_policy:
        condition: on-failure
    read_only: true
    cap_drop:
      - ALL
```

**Usage:**
```bash
# Development
docker compose up

# Production
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### 8.3 Production Configuration Patterns

**Network Isolation:**
```yaml
networks:
  frontend:
    driver: bridge
  backend:
    driver: bridge
    internal: true  # No external access

services:
  web:
    networks:
      - frontend

  db:
    networks:
      - backend  # Isolated from internet
```

**Health Checks:**
```yaml
services:
  web:
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
```

**Restart Policies:**
```yaml
services:
  web:
    restart: unless-stopped

  db:
    restart: always
```

### 8.4 Advanced Security (2026 Standards)

**Mutual TLS (mTLS):**
For critical services handling sensitive data, implement mTLS between services (often via service mesh).

**Runtime Secret Injection:**
```yaml
services:
  web:
    environment:
      DB_HOST: db
      DB_NAME: app
    secrets:
      - db_password
      - api_key
    env_file:
      - .env.production  # Non-sensitive configs only
```

**Host Hardening (Critical):**
Container security depends on host security:
- Apply CIS Benchmarks
- Disable unnecessary services
- Configure host firewalls
- Regular OS kernel/package updates
- Protect Docker daemon with TLS certificates
- Bind daemon to secure interfaces only

---

## Implementation Recommendations

### Priority 1 (Security Fundamentals)
1. Non-root users in all containers
2. Read-only filesystems where possible
3. External secrets manager integration
4. User-defined bridge networks
5. Resource limits on all services

### Priority 2 (Production Readiness)
1. Nginx reverse proxy with Let's Encrypt
2. Centralized logging with rotation
3. MySQL backup automation (3-2-1 rule)
4. Health checks and restart policies
5. Vulnerability scanning in CI/CD

### Priority 3 (Advanced Hardening)
1. Security profiles (AppArmor/Seccomp)
2. Capability dropping
3. Network policies/firewall rules
4. mTLS for inter-service communication
5. Rootless Docker deployment

---

## Unresolved Questions

1. **Secrets Management Choice:** Which external secrets manager best fits the project (Vault vs AWS Secrets Manager vs Doppler)?
2. **Certificate Authority:** Let's Encrypt vs commercial CA for SSL certificates?
3. **Logging Infrastructure:** Should we deploy ELK stack in-house or use managed service (Datadog, New Relic)?
4. **Backup Storage:** Cloud provider preference for off-site backups (AWS S3, Google Cloud Storage, Azure Blob)?
5. **Monitoring Stack:** Prometheus + Grafana self-hosted vs managed observability platform?
6. **Container Registry:** Docker Hub, AWS ECR, Google Container Registry, or self-hosted Harbor?
7. **Orchestration Future:** Stay with Docker Compose or plan Kubernetes migration path?

---

## Sources

- [Docker Security Best Practices - Dev.to](https://dev.to)
- [Docker Security Documentation - Docker.com](https://docker.com)
- [Docker Secrets Management - Spacelift](https://spacelift.io)
- [Docker Secrets - Doppler](https://doppler.com)
- [Docker Network Security - CyberPanel](https://cyberpanel.net)
- [Docker Bridge Networks - GitHub](https://github.com)
- [Network Isolation - OneUptime](https://oneuptime.com)
- [SSL/TLS with Nginx - Medium](https://medium.com)
- [Nginx Reverse Proxy - MiguelAbate.com](https://miguelabate.com)
- [Docker Logging Best Practices - Semaphore](https://semaphore.io)
- [MySQL Backup Strategies - Medium](https://medium.com)
- [MySQL Docker Backups - DevOps.dev](https://devops.dev)
- [Docker Resource Limits - Docker.com](https://docker.com)
- [Container Resource Management - GitConnected](https://gitconnected.com)
- [Docker Security Hardening - ValeByte](https://valebyte.com)
- [Production Docker - ThinkSys](https://thinksys.com)

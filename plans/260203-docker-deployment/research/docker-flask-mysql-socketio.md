# Docker Best Practices Research: Flask + MySQL + SocketIO Application

**Research Date:** 2026-02-03
**Context:** Production deployment of Flask-SocketIO ticketing system with MySQL database
**Target:** Multi-container orchestration with security, scalability, and reliability

---

## 1. Flask Application Containerization with Gunicorn

### Core Principles

Flask's built-in dev server NOT suitable for production due to performance/scalability limitations. Gunicorn required as production-grade WSGI server.

### Dockerfile Best Practices

**Base Image**
- Use `python:3.x-slim` for minimal attack surface and smaller image size
- Slim variants prioritize security and efficiency

**Non-Root User (MANDATORY)**
- Create dedicated user/group in Dockerfile
- Switch to non-root user with `USER` instruction
- Example:
```dockerfile
RUN groupadd -r appuser && useradd -r -g appuser appuser
USER appuser
```
- Reduces attack surface if container compromised
- Aligns with principle of least privilege
- Required by most 2026 security standards

**Dependency Management**
- Copy `requirements.txt` first for better build cache utilization
- Use pip cache mounts for CI/CD pipeline efficiency
```dockerfile
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
```

**Port Exposure**
- Document exposed ports with `EXPOSE 8000`
- Gunicorn typically binds to 8000 internally

**Entrypoint/CMD**
```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "app:app"]
```

### Gunicorn Configuration

**Critical Settings**
- Workers: Calculate based on CPU cores (2-4 workers per core)
- Threads: For I/O-bound operations
- Binding: `0.0.0.0:8000` to listen on all container interfaces
- Config file: `gunicorn_config.py` for centralized management

**Production Deployment**
- Place Nginx reverse proxy in front of Gunicorn
- Nginx handles: static files, SSL termination, load balancing, direct internet protection

---

## 2. Flask-SocketIO with Eventlet/Gevent in Docker

### Asynchronous Communication Architecture

**Greenlet-Based Concurrency**
- Flask-SocketIO uses "greenlets" from eventlet/gevent
- Lightweight user-space coroutines replace heavy OS threads
- Single OS thread handles thousands of concurrent WebSocket connections
- Efficient for real-time ticketing system chat/notifications

### Deployment Strategy Options

**1. Embedded Server (Development Only)**
```python
socketio.run(app, host='0.0.0.0', port=5000)
```
- Auto-detects eventlet/gevent if installed
- Falls back to Flask dev server (NEVER use in production)

**2. Gunicorn + Eventlet (RECOMMENDED)**
```bash
gunicorn --worker-class eventlet -w 1 module:app
```
- Single worker sufficient due to greenlet efficiency
- Production-grade WSGI server

**3. Gunicorn + Gevent**
```bash
gunicorn -k gevent -w 1 module:app
```
- Alternative to eventlet
- For gevent-websocket support:
```bash
gunicorn -k geventwebsocket.gunicorn.workers.GeventWebSocketWorker -w 1 module:app
```

**4. Threaded Workers (CPU-Heavy Applications)**
- Use with `simple-websocket` package
- For applications incompatible with greenlets

### Docker-Specific Configuration

**Host Binding (CRITICAL)**
- Must bind to `0.0.0.0` for container networking
```python
socketio.run(app, host='0.0.0.0', port=5000)
```

**Port Exposure in docker-compose**
- Use `--service-ports` flag to expose container ports externally
- Map ports correctly: `"5000:5000"`

### Horizontal Scaling with Message Queues

**Redis Message Queue (REQUIRED for multi-instance)**
```python
socketio = SocketIO(app, message_queue='redis://{redis_host}:{redis_port}')
```
- Essential for Docker Swarm, Kubernetes, multi-container deployments
- Enables inter-process communication
- Broadcasts events across all connected clients regardless of instance

**Container Orchestration Scenarios**
- Docker Swarm
- Kubernetes
- Google Cloud Run
- Multiple docker-compose replicas

### Monkey Patching Considerations

While Flask-SocketIO doesn't auto-apply monkey patching, other libraries (especially message queue clients) may require it:

```python
import eventlet
eventlet.monkey_patch()
# Must be at top of application file
```

Prevents blocking operations in greenlet-based execution model.

### Development vs Production

**Development:** Threading acceptable for debugger compatibility
**Production:** eventlet/gevent MANDATORY for scalability

---

## 3. MySQL 8.0 Container Setup and Data Persistence

### Docker Volumes (MANDATORY for Production)

**Why Volumes Over Bind Mounts**
- Managed by Docker, higher portability/stability
- Designed to outlive container lifecycle
- Better performance for database operations
- Preferred for production workloads

**Volume Creation and Mounting**
```bash
docker volume create mysql-data

docker run -d \
  --name mysql-container \
  -e MYSQL_ROOT_PASSWORD=mysecretpassword \
  -v mysql-data:/var/lib/mysql \
  mysql:8.0
```

**Data Directory**
- MySQL data stored in `/var/lib/mysql` inside container
- Volume mount ensures data persists across container stop/remove/recreate

### Security Best Practices

**Read-Only Mounts**
- Use for volumes where container doesn't need write access
- Reduces attack surface

**Avoid Sensitive Host Directories**
- Never mount sensitive host paths directly into containers
- Use Docker volumes abstraction

**File Permissions**
- Implement proper ownership within volume
- Restrict access to database files

**Encryption**
- Regularly back up volume data
- Encrypt sensitive data stored in volumes

### Performance Optimization

**Volume Performance**
- Volumes offer optimized I/O for persistent storage
- Superior to bind mounts for database workloads

**Temporary Data**
- Use `tmpfs` mounts for non-persistent temp data
- Avoid mounting large directories with many files

**Development Caching**
- Consider volume caching options for dev environments
- Not recommended for production databases

### Backup and Recovery

**Volume-Based Backup Strategy**
- Volumes simplify backup/restore operations
- Abstract data location from container
- Enable hot backups without container downtime

**Container Independence**
- Data survives container updates/replacements
- Easy MySQL version upgrades without data loss

---

## 4. Multi-Container Orchestration with Docker Compose

### Architecture Overview

**Service Components**
- Flask application (web service)
- MySQL database
- Redis (for SocketIO message queue)
- Nginx (optional reverse proxy)

### docker-compose.yml Structure

```yaml
version: '3.8'

services:
  flask-app:
    build: ./app
    container_name: flask-app
    ports:
      - "5000:5000"
    environment:
      MYSQL_HOST: mysql-db  # Service name as hostname
      MYSQL_USER: user
      MYSQL_PASSWORD: password
      MYSQL_DB: mydatabase
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - mysql-db
      - redis
    networks:
      - app-network
    volumes:
      - uploads:/app/static/uploads

  mysql-db:
    image: mysql:8.0
    container_name: mysql-db
    environment:
      MYSQL_ROOT_PASSWORD: root_password
      MYSQL_DATABASE: mydatabase
      MYSQL_USER: user
      MYSQL_PASSWORD: password
    ports:
      - "3306:3306"  # Optional for external access
    volumes:
      - mysql_data:/var/lib/mysql
    networks:
      - app-network

  redis:
    image: redis:7-alpine
    container_name: redis
    ports:
      - "6379:6379"
    networks:
      - app-network

networks:
  app-network:
    driver: bridge

volumes:
  mysql_data:
  uploads:
```

### Key Configuration Elements

**Service Names as Hostnames**
- Within Docker network, service names resolve to container IPs
- `MYSQL_HOST: mysql-db` uses service name for database connection
- No hardcoded IPs needed

**depends_on Directive**
- Ensures mysql-db/redis start before flask-app
- Does NOT wait for service readiness (use health checks)

**Networks**
- Custom bridge network for service isolation
- Enables inter-service communication via service names
- Default driver sufficient for most cases

**Volumes**
- Named volumes for data persistence
- Declared in top-level `volumes:` section
- Managed by Docker, survives `docker-compose down`

**Port Mapping**
- `"host:container"` format
- External port exposure optional for internal services

### Orchestration Commands

**Start All Services**
```bash
docker compose up -d
# -d for detached mode (background)
```

**Stop and Remove**
```bash
docker compose down
# Add -v to remove volumes (DESTRUCTIVE)
```

**View Logs**
```bash
docker compose logs -f flask-app
```

**Scale Services**
```bash
docker compose up -d --scale flask-app=3
```

### Production Considerations

**Service Dependencies**
- Use health checks for true readiness detection
- `depends_on` only controls start order, not readiness

**Load Balancing**
- Multiple Flask instances behind Nginx
- Redis message queue for SocketIO broadcast

**Database Initialization**
- Use init scripts in `/docker-entrypoint-initdb.d/` for MySQL
- Seed data on first container start

---

## 5. Environment Variable Management for Secrets

### Docker Secrets vs Environment Variables

**Environment Variables (Non-Sensitive Only)**
- Acceptable for non-sensitive configuration
- Visible to all container processes
- Can leak in logs during debugging
- **NEVER use for passwords, API keys, certificates**

**Docker Secrets (REQUIRED for Production)**
- Encrypted at rest and in transit (Docker Swarm)
- Only accessible to services explicitly granted access
- Mounted as files at `/run/secrets/<secret_name>`
- Granular access control via filesystem permissions

### Security Best Practices

**Never Hardcode Secrets**
- No secrets in Dockerfiles
- No secrets in source code
- No secrets in version control

**Docker Swarm Secrets**
```bash
echo "mysecretpassword" | docker secret create mysql_root_password -
```

```yaml
services:
  mysql-db:
    image: mysql:8.0
    secrets:
      - mysql_root_password
    environment:
      MYSQL_ROOT_PASSWORD_FILE: /run/secrets/mysql_root_password

secrets:
  mysql_root_password:
    external: true
```

**External Secret Managers (Recommended for Complex Deployments)**
- HashiCorp Vault
- AWS Secrets Manager
- Azure Key Vault
- Google Cloud Secret Manager

### Development vs Production

**Development**
- `.env` files acceptable (add to `.gitignore`)
- Plaintext secrets for local testing only

**Production**
- Docker Swarm secrets for orchestrated deployments
- External secret managers for Kubernetes/cloud
- Consistent secret names across environments
- Application code references secrets by name, not value

### Implementation Strategy

**Environment Abstraction**
- Containers reference secret names consistently
- Underlying values differ per environment
- No code changes between dev/staging/prod

**Secret Rotation**
- External managers enable automated rotation
- Update secrets without container rebuilds

---

## 6. Health Checks and Container Restart Policies

### Docker Restart Policies

**Policy Options**
- `no`: Never auto-restart (default)
- `on-failure[:max-retries]`: Restart on non-zero exit code
- `always`: Always restart (even after manual stop on daemon restart)
- `unless-stopped`: Restart unless explicitly stopped

**Best Practice for Flask Apps**
- Use `always` or `unless-stopped` for continuous operation
- Restart policy preferred over external process managers

**Activation Requirements**
- Container must run successfully for 10+ seconds before monitoring
- Prevents immediate failure restart loops
- Manual stops temporarily ignore policy until daemon restart

### Docker Health Checks

**Purpose**
- Monitor service health INSIDE container
- Container can be "running" but application unresponsive
- Mark containers as "unhealthy" when checks fail

**HTTP Health Check for Flask**

**1. Define Health Endpoint in Flask**
```python
@app.route('/health')
def health():
    # Check database connection, Redis, etc.
    return {'status': 'healthy'}, 200
```

**2. Dockerfile HEALTHCHECK**
```dockerfile
HEALTHCHECK --interval=40s --timeout=30s --retries=3 --start-period=60s \
  CMD curl --fail http://localhost:5000/health || exit 1
```

**3. docker-compose.yml Alternative**
```yaml
services:
  flask-app:
    healthcheck:
      test: ["CMD", "curl", "--fail", "http://localhost:5000/health"]
      interval: 40s
      timeout: 30s
      retries: 3
      start_period: 60s
```

### Health Check Parameters

**interval**
- How often to run check (e.g., 40s)
- Balance between responsiveness and overhead

**timeout**
- Max time for check command to complete (e.g., 30s)
- Exceeding timeout = failure

**retries**
- Consecutive failures before marking unhealthy (e.g., 3)
- Prevents false positives from transient issues

**start_period**
- Grace period during application boot (e.g., 60s)
- Failures don't count toward retries during this period
- Allows slow-starting apps to initialize
- Can have higher check frequency for quick readiness detection

### Combining Health Checks with Restart Policies

**Automatic Recovery Strategy**

1. Define HEALTHCHECK that eventually causes container exit on persistent failure
2. Set restart policy to `always` or `unless-stopped`
3. When health check fails repeatedly, container exits
4. Restart policy triggers container restart

**Example: Self-Healing Container**
```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --retries=5 --start-period=90s \
  CMD curl --retry 3 --fail http://localhost:5000/health || kill 1
```

**Kill PID 1 on failure**
- Forces container exit
- Restart policy takes over
- Container restarts fresh

### MySQL Health Checks

```yaml
mysql-db:
  image: mysql:8.0
  healthcheck:
    test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
    interval: 10s
    timeout: 5s
    retries: 5
    start_period: 30s
```

### Redis Health Checks

```yaml
redis:
  image: redis:7-alpine
  healthcheck:
    test: ["CMD", "redis-cli", "ping"]
    interval: 10s
    timeout: 3s
    retries: 3
```

---

## 7. Production-Ready Configurations

### Non-Root User Implementation

**Security Imperative**
- Mandatory for 2026 production deployments
- Limits container compromise impact
- Prevents root access escalation to host

**Dockerfile Implementation**
```dockerfile
FROM python:3.11-slim

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

# Install dependencies as root
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Set ownership
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "app:app"]
```

**Port Binding Considerations**
- Non-root users cannot bind to ports <1024
- Use ports 8000, 5000, 8080 (>1024)
- Map to standard ports via Docker port mapping
- Alternative: Grant `net_bind_service` capability

**Capability-Based Privileges**
```yaml
services:
  flask-app:
    cap_add:
      - NET_BIND_SERVICE  # Allow binding to port 80/443
    cap_drop:
      - ALL  # Drop all other capabilities
```

### Resource Limits

**Memory Limits (MANDATORY)**
- Prevent OOM kills
- Protect host system stability
- Prevent single container consuming all memory

**CPU Limits**
- Prevent DoS via CPU exhaustion
- Ensure fair resource allocation
- Improve multi-tenant stability

**docker-compose.yml Configuration**
```yaml
services:
  flask-app:
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 512M
        reservations:
          cpus: '0.5'
          memory: 256M
```

**Best Practices**
- Monitor actual resource usage first
- Set limits based on observed patterns
- Always set memory limits (prevents OOM)
- Set CPU requests and limits together
- Review and adjust over time

**Impact on Stability**
- Resource limits significantly improve node stability
- Prevent cascading failures
- Enable predictable performance

### Container Security Hardening

**Read-Only Filesystem**
```yaml
flask-app:
  read_only: true
  tmpfs:
    - /tmp
    - /run
```

**Drop Capabilities**
```yaml
flask-app:
  cap_drop:
    - ALL
  cap_add:
    - NET_BIND_SERVICE  # Only what's needed
```

**Security Options**
```yaml
flask-app:
  security_opt:
    - no-new-privileges:true
```

**User Namespace Remapping**
- Map container root to unprivileged host user
- Additional isolation layer

### Logging Configuration

**Centralized Logging**
```yaml
flask-app:
  logging:
    driver: "json-file"
    options:
      max-size: "10m"
      max-file: "3"
```

**Alternative Drivers**
- `syslog`
- `journald`
- `fluentd`
- `awslogs` (AWS CloudWatch)

### Multi-Stage Builds

**Reduce Image Size**
```dockerfile
# Build stage
FROM python:3.11 AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Production stage
FROM python:3.11-slim
RUN groupadd -r appuser && useradd -r -g appuser appuser
WORKDIR /app
COPY --from=builder /root/.local /home/appuser/.local
COPY . .
RUN chown -R appuser:appuser /app
USER appuser
ENV PATH=/home/appuser/.local/bin:$PATH
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "app:app"]
```

**Benefits**
- Smaller final image (no build tools)
- Faster deployments
- Reduced attack surface

---

## 8. Volume Mounting for Uploads and Static Files

### Docker Volumes vs Bind Mounts

**Docker Volumes (RECOMMENDED for Production)**
- Managed by Docker (`/var/lib/docker/volumes/` on Linux)
- Better performance for persistent storage
- Inaccessible to non-Docker processes
- Superior security and manageability
- Ideal for user-uploaded static files

**Bind Mounts (Development Only)**
- Mount any host directory into container
- Flexible for live code reloading
- Security concerns for production
- Inode change issues with file edits
- Mount directories, not single files

### Flask Upload Directory Configuration

**Application Structure**
```
app/
├── static/
│   ├── css/
│   ├── js/
│   └── images/
├── uploads/  # User-uploaded files
└── app.py
```

**Flask Configuration**
```python
import os

app.config['UPLOAD_FOLDER'] = '/app/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

@app.route('/upload', methods=['POST'])
def upload_file():
    file = request.files['file']
    if file:
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
```

### docker-compose.yml Volume Configuration

```yaml
version: '3.8'

services:
  flask-app:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - uploads_data:/app/uploads  # Named volume for uploads
      - static_data:/app/static     # Static assets
    environment:
      - FLASK_ENV=production

volumes:
  uploads_data:  # Persistent storage for uploads
  static_data:   # Persistent storage for static files
```

### File Permissions

**Container User Ownership**
```dockerfile
FROM python:3.11-slim
RUN groupadd -r appuser && useradd -r -g appuser appuser
WORKDIR /app
COPY . .
RUN mkdir -p /app/uploads && chown -R appuser:appuser /app
USER appuser
```

**Volume Initialization**
- Ensure mounted directory has correct ownership
- Flask user must have write permissions
- Use entrypoint script to set permissions if needed

### Serving Uploaded Files

**Flask Route for Uploads**
```python
from flask import send_from_directory

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
```

**URL Generation**
```python
url_for('uploaded_file', filename='user_avatar.jpg')
# Returns: /uploads/user_avatar.jpg
```

### Production Static File Serving

**Nginx Configuration (RECOMMENDED)**
```nginx
server {
    listen 80;
    server_name example.com;

    # Serve static files directly
    location /static/ {
        alias /var/www/static/;
        expires 30d;
    }

    # Serve uploads directly
    location /uploads/ {
        alias /var/www/uploads/;
        expires 7d;
    }

    # Proxy dynamic requests to Flask
    location / {
        proxy_pass http://flask-app:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

**docker-compose.yml with Nginx**
```yaml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
      - uploads_data:/var/www/uploads:ro  # Read-only mount
      - static_data:/var/www/static:ro
    depends_on:
      - flask-app
    networks:
      - app-network

  flask-app:
    build: .
    volumes:
      - uploads_data:/app/uploads
      - static_data:/app/static
    networks:
      - app-network

volumes:
  uploads_data:
  static_data:
```

**Benefits of Nginx for Static Files**
- Efficient static file serving (no Python overhead)
- Caching headers for browser optimization
- Gzip compression
- Rate limiting
- SSL termination

### Backup Strategy for Uploads

**Volume Backup**
```bash
# Backup uploads volume
docker run --rm \
  -v uploads_data:/data \
  -v $(pwd):/backup \
  alpine tar czf /backup/uploads-backup-$(date +%Y%m%d).tar.gz /data
```

**Restore Volume**
```bash
docker run --rm \
  -v uploads_data:/data \
  -v $(pwd):/backup \
  alpine tar xzf /backup/uploads-backup-20260203.tar.gz -C /
```

### Development vs Production

**Development (Bind Mount)**
```yaml
flask-app:
  volumes:
    - ./app:/app  # Live code reloading
    - ./uploads:/app/uploads  # Direct host access
```

**Production (Docker Volume)**
```yaml
flask-app:
  volumes:
    - uploads_data:/app/uploads  # Managed persistence
```

---

## Summary: Production Deployment Checklist

### Container Configuration
- ✅ Use `python:3.x-slim` base image
- ✅ Create and use non-root user
- ✅ Multi-stage builds for smaller images
- ✅ Gunicorn with eventlet/gevent workers
- ✅ Health checks on all services
- ✅ Restart policy: `unless-stopped`

### Security
- ✅ Docker secrets for sensitive data
- ✅ No hardcoded credentials
- ✅ Resource limits (CPU/memory)
- ✅ Capability dropping
- ✅ Read-only filesystems where possible
- ✅ Volume encryption for sensitive data

### Networking
- ✅ Custom bridge network
- ✅ Service name DNS resolution
- ✅ Nginx reverse proxy for production
- ✅ Bind to `0.0.0.0` inside containers

### Data Persistence
- ✅ Named volumes for MySQL data
- ✅ Named volumes for uploads
- ✅ Regular backup strategy
- ✅ Proper file permissions

### SocketIO Scaling
- ✅ Redis message queue configured
- ✅ Eventlet/gevent worker class
- ✅ Single worker per instance
- ✅ Horizontal scaling via compose

### Monitoring
- ✅ Health checks for Flask/MySQL/Redis
- ✅ Centralized logging
- ✅ Log rotation configured
- ✅ Resource usage monitoring

---

## Sources

- [DevOps Cube - Flask Docker Gunicorn](https://devopscube.com)
- [Red Hat - Docker Flask Production](https://redhat.com)
- [Better Programming - Flask Docker](https://betterprogramming.pub)
- [Dev.to - Flask-SocketIO Docker Deployment](https://dev.to)
- [Flask-SocketIO Documentation](https://readthedocs.io)
- [Stack Overflow - Flask-SocketIO Docker](https://stackoverflow.com)
- [Is-a.dev - MySQL Docker Volumes](https://is-a.dev)
- [Docker Official Docs - Volumes](https://docker.com)
- [Medium - Docker Compose Flask MySQL](https://medium.com)
- [Hackernoon - Multi-Container Orchestration](https://hackernoon.com)
- [Docker Official Docs - Secrets](https://docker.com)
- [Semaphore - Docker Secrets Management](https://semaphore.io)
- [Spacelift - Docker Environment Variables](https://spacelift.io)
- [Docker Official Docs - Restart Policies](https://docker.com)
- [Stack Overflow - Docker Health Checks](https://stackoverflow.com)
- [OneUpTime - Docker Non-Root User](https://oneuptime.com)
- [Wafatech - Docker Security](https://wafatech.sa)
- [Valebyte - Docker Production Security](https://valebyte.com)
- [GitConnected - Docker Resource Limits](https://gitconnected.com)
- [GeeksforGeeks - Flask Static Files](https://geeksforgeeks.org)
- [Pallets Projects - Flask Static Files](https://palletsprojects.com)

---

## Unresolved Questions

1. **Specific worker count calculation** - Need to determine optimal Gunicorn worker count based on actual server CPU cores
2. **MySQL connection pooling** - Best practices for connection pool sizing in containerized Flask apps
3. **Redis persistence configuration** - Whether to enable RDB/AOF for message queue persistence
4. **Log aggregation platform** - Which centralized logging solution (ELK, Loki, CloudWatch) to use
5. **SSL certificate management** - Let's Encrypt integration strategy with Nginx in containers
6. **Database migration strategy** - How to run Alembic migrations in containerized environment without downtime
7. **Container registry** - Where to host Docker images (Docker Hub, GitHub Container Registry, private registry)

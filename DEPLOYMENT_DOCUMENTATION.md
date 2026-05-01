# Phase 7: Deployment - Dokumentation

## Übersicht

Phase 7 implementiert Deployment, Monitoring und Cloud Integration für AVATARZBRAIN.

## Komponenten

### 1. Deployment Module (`src/deployment.py`)

#### DeploymentConfig
Konfiguration für Deployment:
- Docker Image und Container Name
- Cloud Provider und Region
- Monitoring Einstellungen
- Resource Limits
- Health Check Konfiguration

#### DockerDeployment
Docker Deployment Manager:
- Image Building
- Container Management
- Log Collection
- Statistiken

#### CloudDeployment
Cloud Deployment Manager:
- AWS ECS Deployment
- GCP Cloud Run Deployment
- Azure Container Instances

#### Monitoring
Monitoring System:
- System Metriken
- Application Metriken
- Health Checks
- Alert System

#### DeploymentManager
Hauptklasse für Deployment:
- Initialisierung
- Deployment Ausführung
- Monitoring Start
- Deployment Stop

### 2. Docker Konfiguration

#### Dockerfile
Multi-stage Dockerfile:
- Python 3.11 Base Image
- System Dependencies
- Python Dependencies
- Application Copy
- Health Check

#### docker-compose.yml
Docker Compose Konfiguration:
- AVATARZBRAIN Service
- Prometheus Monitoring
- Grafana Dashboard
- Redis Cache
- Network und Volumes

### 3. Monitoring Stack

#### Prometheus
Metrik Sammlung:
- Scrape Konfiguration
- Targets
- Storage

#### Grafana
Dashboard:
- CPU Usage
- Memory Usage
- Request Rate
- Response Time
- Error Rate
- Active Connections

#### Redis
Cache Layer:
- Persistent Storage
- AOF Enabled

## Installation

### Voraussetzungen

```bash
# Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Docker Compose
sudo apt-get install docker-compose

# Python Dependencies
pip install -r requirements_deployment.txt
```

### Deployment

```bash
# Build Image
docker build -t avatarzbrain:latest .

# Start mit Docker Compose
docker-compose up -d

# Status prüfen
docker-compose ps

# Logs ansehen
docker-compose logs -f

# Stoppen
docker-compose down
```

## Konfiguration

### Environment Variables

```bash
# Docker
export DOCKER_IMAGE_NAME="avatarzbrain:latest"
export DOCKER_CONTAINER_NAME="avatarzbrain"
export DOCKER_PORT=8000

# Cloud
export CLOUD_PROVIDER="local"  # local, aws, gcp, azure
export CLOUD_REGION="eu-central-1"

# Monitoring
export MONITORING_ENABLED=true
export MONITORING_INTERVAL=60
export MONITORING_RETENTION=7

# Resources
export CPU_LIMIT="4.0"
export MEMORY_LIMIT="8G"
export GPU_ENABLED=true
```

### Prometheus Konfiguration

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'avatarzbrain'
    static_configs:
      - targets: ['avatarzbrain:8000']
```

### Grafana Konfiguration

```yaml
datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
```

## Verwendung

### Deployment Manager

```python
from deployment import DeploymentConfig, DeploymentManager

# Konfiguration
config = DeploymentConfig(
    docker_image_name="avatarzbrain:latest",
    docker_port=8000,
    monitoring_enabled=True
)

# Manager erstellen
manager = DeploymentManager(config)

# Initialisieren
manager.initialize()

# Deployen
manager.deploy()

# Monitoring starten
manager.start_monitoring(duration=3600)

# Stoppen
manager.stop()
```

### Docker Commands

```bash
# Build
docker build -t avatarzbrain:latest .

# Run
docker run -d -p 8000:8000 --name avatarzbrain avatarzbrain:latest

# Logs
docker logs -f avatarzbrain

# Stop
docker stop avatarzbrain

# Remove
docker rm avatarzbrain
```

### Monitoring

```python
from deployment import Monitoring, DeploymentConfig

config = DeploymentConfig()
monitoring = Monitoring(config, logger)

# System Metriken
metrics = monitoring.collect_system_metrics()

# Health Check
health = monitoring.check_health()

# Alerts prüfen
alerts = monitoring.check_alerts(metrics)

# Metriken speichern
monitoring.save_metrics()
monitoring.save_alerts()
```

## Cloud Deployment

### AWS

```bash
# AWS CLI konfigurieren
aws configure

# Task Definition erstellen
aws ecs register-task-definition --cli-input-json file://task-definition.json

# Service erstellen
aws ecs create-service --cluster avatarzbrain --service-name avatarzbrain --task-definition avatarzbrain
```

### GCP

```bash
# gcloud CLI konfigurieren
gcloud auth login
gcloud config set project your-project

# Image pushen
gcloud builds submit --tag gcr.io/your-project/avatarzbrain

# Deploy
gcloud run deploy avatarzbrain --image gcr.io/your-project/avatarzbrain --platform managed
```

### Azure

```bash
# Azure CLI konfigurieren
az login

# Container Registry erstellen
az acr create --resource-group myResourceGroup --name myRegistry --sku Basic

# Image pushen
az acr build --registry myRegistry --image avatarzbrain:latest .

# Container Instance erstellen
az container create --resource-group myResourceGroup --name avatarzbrain --image myRegistry.azurecr.io/avatarzbrain:latest
```

## Monitoring

### Prometheus

```bash
# Prometheus Dashboard öffnen
http://localhost:9090

# Targets prüfen
http://localhost:9090/targets

# Query ausführen
rate(process_cpu_seconds_total[5m]) * 100
```

### Grafana

```bash
# Grafana Dashboard öffnen
http://localhost:3000

# Login
Username: admin
Password: admin

# Dashboard öffnen
AVATARZBRAIN Monitoring
```

### Metriken

#### System Metriken
- CPU Usage
- Memory Usage
- Disk Usage
- Network I/O
- Process Count

#### Application Metriken
- Request Rate
- Response Time
- Error Rate
- Active Connections
- Throughput

#### Health Checks
- HTTP Health Check
- Container Health Check
- Service Availability

## Alerts

### Alert Regeln

```yaml
# CPU Alert
- alert: HighCPUUsage
  expr: rate(process_cpu_seconds_total[5m]) * 100 > 90
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "High CPU usage"

# Memory Alert
- alert: HighMemoryUsage
  expr: process_resident_memory_bytes / 1024 / 1024 > 8192
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "High memory usage"

# Error Rate Alert
- alert: HighErrorRate
  expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
  for: 5m
  labels:
    severity: critical
  annotations:
    summary: "High error rate"
```

## Troubleshooting

### Docker Issues

```bash
# Docker nicht gefunden
sudo systemctl start docker
sudo systemctl enable docker

# Permission denied
sudo usermod -aG docker $USER

# Container startet nicht
docker logs avatarzbrain
docker inspect avatarzbrain
```

### Monitoring Issues

```bash
# Prometheus nicht erreichbar
docker-compose logs prometheus
docker-compose restart prometheus

# Grafana nicht erreichbar
docker-compose logs grafana
docker-compose restart grafana

# Metriken nicht verfügbar
curl http://localhost:8000/metrics
```

### Cloud Issues

```bash
# AWS Credentials
aws sts get-caller-identity

# GCP Credentials
gcloud auth list

# Azure Credentials
az account show
```

## Best Practices

### Deployment

1. **Versionierung**: Taggen Sie Docker Images
2. **Health Checks**: Implementieren Sie Health Checks
3. **Resource Limits**: Setzen Sie Resource Limits
4. **Logging**: Verwenden Sie zentralisiertes Logging
5. **Monitoring**: Überwachen Sie alle Services

### Monitoring

1. **Metriken**: Sammeln Sie relevante Metriken
2. **Alerts**: Konfigurieren Sie sinnvolle Alerts
3. **Dashboards**: Erstellen Sie informative Dashboards
4. **Retention**: Konfigurieren Sie Metrik Retention
5. **Testing**: Testen Sie Alert Regeln

### Cloud

1. **Cost Management**: Überwachen Sie Cloud Kosten
2. **Security**: Verwenden Sie IAM Roles
3. **Backup**: Implementieren Sie Backups
4. **Disaster Recovery**: Planen Sie Disaster Recovery
5. **Compliance**: Beachten Sie Compliance Anforderungen

## Performance

### Optimierung

```bash
# Docker Image optimieren
docker build --no-cache -t avatarzbrain:latest .

# Resource Limits anpassen
docker run -d --cpus="4.0" --memory="8g" avatarzbrain:latest

# Monitoring optimieren
scrape_interval: 30s
evaluation_interval: 30s
```

### Skalierung

```bash
# Horizontal Scaling
docker-compose up --scale avatarzbrain=3

# Vertical Scaling
docker run -d --cpus="8.0" --memory="16g" avatarzbrain:latest
```

## Sicherheit

### Docker Security

```bash
# Non-root User
USER appuser

# Read-only Filesystem
--read-only

# No Privilege
--security-opt=no-new-privileges

# Drop Capabilities
--cap-drop=ALL
--cap-add=NET_BIND_SERVICE
```

### Network Security

```bash
# Firewall
ufw allow 8000/tcp
ufw allow 9090/tcp
ufw allow 3000/tcp

# SSL/TLS
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365
```

## Backup

### Daten Backup

```bash
# Volume Backup
docker run --rm -v avatarzbrain-data:/data -v $(pwd):/backup ubuntu tar czf /backup/backup.tar.gz /data

# Config Backup
tar czf backup-config.tar.gz docker-compose.yml monitoring/

# Restore
docker run --rm -v avatarzbrain-data:/data -v $(pwd):/backup ubuntu tar xzf /backup/backup.tar.gz -C /
```

## Wartung

### Updates

```bash
# Image Update
docker pull avatarzbrain:latest
docker-compose up -d

# Dependency Update
pip install --upgrade -r requirements.txt

# System Update
apt-get update && apt-get upgrade
```

### Logs

```bash
# Log Rotation
docker run --rm -v avatarzbrain-logs:/logs ubuntu logrotate /etc/logrotate.conf

# Log Cleanup
find ./logs -name "*.log" -mtime +30 -delete
```

## Nächste Schritte

1. **Phase 8**: Erweiterungen
   - Mehrere Modelle
   - Distributed Processing
   - Advanced Analytics

2. **Optimierung**: Performance Tuning
3. **Security**: Security Hardening
4. **Testing**: Integration Tests
5. **Documentation**: User Guide

## Ressourcen

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [AWS ECS Documentation](https://docs.aws.amazon.com/ecs/)
- [GCP Cloud Run Documentation](https://cloud.google.com/run/docs)
- [Azure Container Instances Documentation](https://docs.microsoft.com/azure/container-instances/)

---

**Phase 7: Deployment** - ✅ Abgeschlossen

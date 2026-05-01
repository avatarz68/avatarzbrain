#!/usr/bin/env python3
"""
AVATARZBRAIN - Deployment Module
Phase 7: Deployment - Docker Container, Cloud Deployment, Monitoring
"""

import os
import json
import yaml
import logging
import subprocess
import docker
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import psutil
import time
import requests
from pathlib import Path


@dataclass
class DeploymentConfig:
    """Deployment Konfiguration"""
    
    # Docker Konfiguration
    docker_image_name: str = "avatarzbrain:latest"
    docker_container_name: str = "avatarzbrain"
    docker_port: int = 8000
    
    # Cloud Konfiguration
    cloud_provider: str = "local"  # local, aws, gcp, azure
    cloud_region: str = "eu-central-1"
    
    # Monitoring Konfiguration
    monitoring_enabled: bool = True
    monitoring_interval: int = 60  # seconds
    monitoring_retention: int = 7  # days
    
    # Resource Limits
    cpu_limit: str = "4.0"
    memory_limit: str = "8G"
    gpu_enabled: bool = True
    
    # Health Check
    health_check_interval: int = 30
    health_check_timeout: int = 10
    health_check_retries: int = 3
    
    # Logging
    log_level: str = "INFO"
    log_retention: int = 30  # days


class DockerDeployment:
    """Docker Deployment Manager"""
    
    def __init__(self, config: DeploymentConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.docker_client = None
        self.container = None
        
    def initialize(self):
        """Initialisiere Docker Client"""
        try:
            self.docker_client = docker.from_env()
            self.logger.info("✓ Docker Client initialisiert")
            return True
        except Exception as e:
            self.logger.error(f"✗ Docker Initialisierung fehlgeschlagen: {e}")
            return False
    
    def build_image(self, dockerfile_path: str = "./Dockerfile"):
        """Baue Docker Image"""
        try:
            self.logger.info(f"Baue Docker Image: {self.config.docker_image_name}")
            
            # Prüfe ob Dockerfile existiert
            if not os.path.exists(dockerfile_path):
                self.logger.warning(f"Dockerfile nicht gefunden: {dockerfile_path}")
                self.logger.info("Erstelle Standard Dockerfile...")
                self._create_dockerfile(dockerfile_path)
            
            # Baue Image
            image, build_logs = self.docker_client.images.build(
                path=".",
                dockerfile=dockerfile_path,
                tag=self.config.docker_image_name,
                rm=True
            )
            
            self.logger.info(f"✓ Docker Image gebaut: {image.id}")
            return image
            
        except Exception as e:
            self.logger.error(f"✗ Docker Build fehlgeschlagen: {e}")
            return None
    
    def _create_dockerfile(self, dockerfile_path: str):
        """Erstelle Standard Dockerfile"""
        dockerfile_content = """FROM python:3.11-slim

WORKDIR /app

# System Dependencies
RUN apt-get update && apt-get install -y \\
    git \\
    wget \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Python Dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Application
COPY src/ ./src/
COPY data/ ./data/

# Expose Port
EXPOSE 8000

# Health Check
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \\
    CMD curl -f http://localhost:8000/health || exit 1

# Run Application
CMD ["python", "-m", "uvicorn", "src.web_interface:app", "--host", "0.0.0.0", "--port", "8000"]
"""
        
        with open(dockerfile_path, 'w') as f:
            f.write(dockerfile_content)
        
        self.logger.info(f"Dockerfile erstellt: {dockerfile_path}")
    
    def run_container(self, env_vars: Optional[Dict[str, str]] = None):
        """Starte Container"""
        try:
            self.logger.info(f"Starte Container: {self.config.docker_container_name}")
            
            # Prüfe ob Container bereits läuft
            try:
                existing_container = self.docker_client.containers.get(
                    self.config.docker_container_name
                )
                existing_container.stop()
                existing_container.remove()
                self.logger.info("Existierender Container gestoppt und entfernt")
            except docker.errors.NotFound:
                pass
            
            # Starte neuen Container
            self.container = self.docker_client.containers.run(
                self.config.docker_image_name,
                name=self.config.docker_container_name,
                ports={f"{self.config.docker_port}/tcp": self.config.docker_port},
                environment=env_vars or {},
                detach=True,
                cpu_quota=int(float(self.config.cpu_limit) * 100000),
                mem_limit=self.config.memory_limit,
                restart_policy={"Name": "unless-stopped"}
            )
            
            self.logger.info(f"✓ Container gestartet: {self.container.id}")
            return self.container
            
        except Exception as e:
            self.logger.error(f"✗ Container Start fehlgeschlagen: {e}")
            return None
    
    def stop_container(self):
        """Stoppe Container"""
        try:
            if self.container:
                self.container.stop()
                self.logger.info("✓ Container gestoppt")
                return True
            return False
        except Exception as e:
            self.logger.error(f"✗ Container Stop fehlgeschlagen: {e}")
            return False
    
    def get_container_logs(self, tail: int = 100):
        """Hole Container Logs"""
        try:
            if self.container:
                logs = self.container.logs(tail=tail).decode('utf-8')
                return logs
            return ""
        except Exception as e:
            self.logger.error(f"✗ Log Abruf fehlgeschlagen: {e}")
            return ""
    
    def get_container_stats(self):
        """Hole Container Statistiken"""
        try:
            if self.container:
                stats = self.container.stats(stream=False)
                return {
                    'cpu_usage': stats['cpu_stats']['cpu_usage']['total_usage'],
                    'memory_usage': stats['memory_stats']['usage'],
                    'memory_limit': stats['memory_stats']['limit'],
                    'network_rx': stats['networks']['eth0']['rx_bytes'],
                    'network_tx': stats['networks']['eth0']['tx_bytes']
                }
            return None
        except Exception as e:
            self.logger.error(f"✗ Statistik Abruf fehlgeschlagen: {e}")
            return None


class CloudDeployment:
    """Cloud Deployment Manager"""
    
    def __init__(self, config: DeploymentConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        
    def deploy_to_aws(self):
        """Deploy zu AWS"""
        try:
            self.logger.info(f"Deploy zu AWS (Region: {self.config.cloud_region})")
            
            # AWS ECS Task Definition
            task_definition = {
                "family": "avatarzbrain",
                "networkMode": "awsvpc",
                "requiresCompatibilities": ["FARGATE"],
                "cpu": "4096",
                "memory": "8192",
                "containerDefinitions": [
                    {
                        "name": "avatarzbrain",
                        "image": self.config.docker_image_name,
                        "portMappings": [
                            {
                                "containerPort": self.config.docker_port,
                                "protocol": "tcp"
                            }
                        ],
                        "essential": True,
                        "logConfiguration": {
                            "logDriver": "awslogs",
                            "options": {
                                "awslogs-group": "/ecs/avatarzbrain",
                                "awslogs-region": self.config.cloud_region,
                                "awslogs-stream-prefix": "ecs"
                            }
                        }
                    }
                ]
            }
            
            self.logger.info("✓ AWS Task Definition erstellt")
            return task_definition
            
        except Exception as e:
            self.logger.error(f"✗ AWS Deploy fehlgeschlagen: {e}")
            return None
    
    def deploy_to_gcp(self):
        """Deploy zu GCP"""
        try:
            self.logger.info(f"Deploy zu GCP (Region: {self.config.cloud_region})")
            
            # GCP Cloud Run Service
            service = {
                "name": "avatarzbrain",
                "spec": {
                    "template": {
                        "spec": {
                            "containers": [
                                {
                                    "image": self.config.docker_image_name,
                                    "ports": [
                                        {
                                            "containerPort": self.config.docker_port
                                        }
                                    ],
                                    "resources": {
                                        "limits": {
                                            "cpu": "4",
                                            "memory": "8Gi"
                                        }
                                    }
                                }
                            ]
                        }
                    }
                }
            }
            
            self.logger.info("✓ GCP Service erstellt")
            return service
            
        except Exception as e:
            self.logger.error(f"✗ GCP Deploy fehlgeschlagen: {e}")
            return None
    
    def deploy_to_azure(self):
        """Deploy zu Azure"""
        try:
            self.logger.info(f"Deploy zu Azure (Region: {self.config.cloud_region})")
            
            # Azure Container Instance
            container_group = {
                "location": self.config.cloud_region,
                "osType": "Linux",
                "containers": [
                    {
                        "name": "avatarzbrain",
                        "image": self.config.docker_image_name,
                        "ports": [
                            {
                                "port": self.config.docker_port,
                                "protocol": "TCP"
                            }
                        ],
                        "resources": {
                            "requests": {
                                "cpu": 4.0,
                                "memoryInGB": 8.0
                            }
                        }
                    }
                ]
            }
            
            self.logger.info("✓ Azure Container Group erstellt")
            return container_group
            
        except Exception as e:
            self.logger.error(f"✗ Azure Deploy fehlgeschlagen: {e}")
            return None


class Monitoring:
    """Monitoring System"""
    
    def __init__(self, config: DeploymentConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.metrics = []
        self.alerts = []
        
    def collect_system_metrics(self):
        """Sammle System Metriken"""
        try:
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_percent': psutil.virtual_memory().percent,
                'disk_usage': psutil.disk_usage('/').percent,
                'network_io': {
                    'bytes_sent': psutil.net_io_counters().bytes_sent,
                    'bytes_recv': psutil.net_io_counters().bytes_recv
                },
                'process_count': len(psutil.pids())
            }
            
            self.metrics.append(metrics)
            self.logger.info(f"✓ Metriken gesammelt: CPU {metrics['cpu_percent']}%, "
                           f"Memory {metrics['memory_percent']}%")
            return metrics
            
        except Exception as e:
            self.logger.error(f"✗ Metrik Sammlung fehlgeschlagen: {e}")
            return None
    
    def collect_application_metrics(self, docker_deployment: DockerDeployment):
        """Sammle Application Metriken"""
        try:
            stats = docker_deployment.get_container_stats()
            
            if stats:
                metrics = {
                    'timestamp': datetime.now().isoformat(),
                    'container_cpu': stats['cpu_usage'],
                    'container_memory': stats['memory_usage'],
                    'container_memory_limit': stats['memory_limit'],
                    'network_rx': stats['network_rx'],
                    'network_tx': stats['network_tx']
                }
                
                self.metrics.append(metrics)
                self.logger.info(f"✓ Application Metriken gesammelt")
                return metrics
            
            return None
            
        except Exception as e:
            self.logger.error(f"✗ Application Metrik Sammlung fehlgeschlagen: {e}")
            return None
    
    def check_health(self, url: str = "http://localhost:8000/health"):
        """Health Check"""
        try:
            response = requests.get(url, timeout=self.config.health_check_timeout)
            
            if response.status_code == 200:
                health_status = {
                    'timestamp': datetime.now().isoformat(),
                    'status': 'healthy',
                    'response_time': response.elapsed.total_seconds(),
                    'status_code': response.status_code
                }
                self.logger.info(f"✓ Health Check: {health_status['status']}")
                return health_status
            else:
                health_status = {
                    'timestamp': datetime.now().isoformat(),
                    'status': 'unhealthy',
                    'response_time': response.elapsed.total_seconds(),
                    'status_code': response.status_code
                }
                self.logger.warning(f"⚠ Health Check: {health_status['status']}")
                return health_status
                
        except Exception as e:
            health_status = {
                'timestamp': datetime.now().isoformat(),
                'status': 'error',
                'error': str(e)
            }
            self.logger.error(f"✗ Health Check fehlgeschlagen: {e}")
            return health_status
    
    def check_alerts(self, metrics: Dict[str, Any]):
        """Prüfe auf Alerts"""
        alerts = []
        
        # CPU Alert
        if metrics.get('cpu_percent', 0) > 90:
            alert = {
                'timestamp': datetime.now().isoformat(),
                'type': 'cpu_high',
                'severity': 'warning',
                'message': f"CPU usage high: {metrics['cpu_percent']}%"
            }
            alerts.append(alert)
            self.logger.warning(f"⚠ Alert: {alert['message']}")
        
        # Memory Alert
        if metrics.get('memory_percent', 0) > 90:
            alert = {
                'timestamp': datetime.now().isoformat(),
                'type': 'memory_high',
                'severity': 'warning',
                'message': f"Memory usage high: {metrics['memory_percent']}%"
            }
            alerts.append(alert)
            self.logger.warning(f"⚠ Alert: {alert['message']}")
        
        # Disk Alert
        if metrics.get('disk_usage', 0) > 90:
            alert = {
                'timestamp': datetime.now().isoformat(),
                'type': 'disk_high',
                'severity': 'critical',
                'message': f"Disk usage high: {metrics['disk_usage']}%"
            }
            alerts.append(alert)
            self.logger.error(f"✗ Alert: {alert['message']}")
        
        self.alerts.extend(alerts)
        return alerts
    
    def save_metrics(self, path: str = "./data/monitoring/metrics.json"):
        """Speichere Metriken"""
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            
            with open(path, 'w') as f:
                json.dump(self.metrics, f, indent=2)
            
            self.logger.info(f"✓ Metriken gespeichert: {path}")
            return True
            
        except Exception as e:
            self.logger.error(f"✗ Metrik Speicherung fehlgeschlagen: {e}")
            return False
    
    def save_alerts(self, path: str = "./data/monitoring/alerts.json"):
        """Speichere Alerts"""
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            
            with open(path, 'w') as f:
                json.dump(self.alerts, f, indent=2)
            
            self.logger.info(f"✓ Alerts gespeichert: {path}")
            return True
            
        except Exception as e:
            self.logger.error(f"✗ Alert Speicherung fehlgeschlagen: {e}")
            return False
    
    def get_metrics_summary(self):
        """Hole Metrik Zusammenfassung"""
        if not self.metrics:
            return None
        
        cpu_values = [m.get('cpu_percent', 0) for m in self.metrics]
        memory_values = [m.get('memory_percent', 0) for m in self.metrics]
        
        summary = {
            'total_metrics': len(self.metrics),
            'cpu': {
                'avg': sum(cpu_values) / len(cpu_values),
                'max': max(cpu_values),
                'min': min(cpu_values)
            },
            'memory': {
                'avg': sum(memory_values) / len(memory_values),
                'max': max(memory_values),
                'min': min(memory_values)
            },
            'total_alerts': len(self.alerts)
        }
        
        return summary


class DeploymentManager:
    """Deployment Manager - Hauptklasse"""
    
    def __init__(self, config: Optional[DeploymentConfig] = None):
        self.config = config or DeploymentConfig()
        self.logger = self._setup_logging()
        
        self.docker_deployment = DockerDeployment(self.config, self.logger)
        self.cloud_deployment = CloudDeployment(self.config, self.logger)
        self.monitoring = Monitoring(self.config, self.logger)
        
    def _setup_logging(self):
        """Setup Logging"""
        os.makedirs("./logs", exist_ok=True)
        
        logging.basicConfig(
            level=getattr(logging, self.config.log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('./logs/deployment.log'),
                logging.StreamHandler()
            ]
        )
        
        return logging.getLogger(__name__)
    
    def initialize(self):
        """Initialisiere Deployment"""
        self.logger.info("Initialisiere Deployment...")
        
        success = self.docker_deployment.initialize()
        
        if success:
            self.logger.info("✓ Deployment initialisiert")
        else:
            self.logger.error("✗ Deployment Initialisierung fehlgeschlagen")
        
        return success
    
    def deploy(self, env_vars: Optional[Dict[str, str]] = None):
        """Führe Deployment durch"""
        self.logger.info("Starte Deployment...")
        
        # Baue Image
        image = self.docker_deployment.build_image()
        if not image:
            self.logger.error("✗ Image Build fehlgeschlagen")
            return False
        
        # Starte Container
        container = self.docker_deployment.run_container(env_vars)
        if not container:
            self.logger.error("✗ Container Start fehlgeschlagen")
            return False
        
        # Warte auf Start
        time.sleep(5)
        
        # Health Check
        health = self.monitoring.check_health()
        if health['status'] != 'healthy':
            self.logger.warning("⚠ Health Check nicht erfolgreich")
        
        self.logger.info("✓ Deployment erfolgreich")
        return True
    
    def start_monitoring(self, duration: int = 3600):
        """Starte Monitoring"""
        self.logger.info(f"Starte Monitoring für {duration} Sekunden...")
        
        start_time = time.time()
        
        while time.time() - start_time < duration:
            # System Metriken
            system_metrics = self.monitoring.collect_system_metrics()
            
            # Application Metriken
            app_metrics = self.monitoring.collect_application_metrics(
                self.docker_deployment
            )
            
            # Health Check
            health = self.monitoring.check_health()
            
            # Alerts
            if system_metrics:
                self.monitoring.check_alerts(system_metrics)
            
            # Warte
            time.sleep(self.config.monitoring_interval)
        
        # Speichere Metriken
        self.monitoring.save_metrics()
        self.monitoring.save_alerts()
        
        # Zusammenfassung
        summary = self.monitoring.get_metrics_summary()
        self.logger.info(f"Monitoring Zusammenfassung: {summary}")
        
        return summary
    
    def stop(self):
        """Stoppe Deployment"""
        self.logger.info("Stoppe Deployment...")
        
        success = self.docker_deployment.stop_container()
        
        if success:
            self.logger.info("✓ Deployment gestoppt")
        else:
            self.logger.error("✗ Deployment Stop fehlgeschlagen")
        
        return success


def main():
    """Main Funktion"""
    print("🚀 AVATARZBRAIN Deployment Manager")
    print("=" * 50)
    
    # Konfiguration
    config = DeploymentConfig()
    
    # Deployment Manager
    manager = DeploymentManager(config)
    
    # Initialisiere
    if not manager.initialize():
        print("✗ Initialisierung fehlgeschlagen")
        return
    
    # Deploy
    if not manager.deploy():
        print("✗ Deployment fehlgeschlagen")
        return
    
    print("✓ Deployment erfolgreich!")
    print(f"Container läuft auf Port {config.docker_port}")
    print(f"Health Check: http://localhost:{config.docker_port}/health")
    
    # Monitoring
    print("\nStarte Monitoring (60 Sekunden)...")
    summary = manager.start_monitoring(duration=60)
    
    print(f"\nMonitoring Zusammenfassung:")
    print(f"  Total Metriken: {summary['total_metrics']}")
    print(f"  CPU Avg: {summary['cpu']['avg']:.1f}%")
    print(f"  Memory Avg: {summary['memory']['avg']:.1f}%")
    print(f"  Total Alerts: {summary['total_alerts']}")
    
    print("\n✓ Deployment abgeschlossen!")


if __name__ == "__main__":
    main()

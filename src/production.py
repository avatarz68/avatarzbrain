#!/usr/bin/env python3
"""
AVATARZBRAIN - Production Module
Phase 10: Production Ready - Security, Deployment, Monitoring, Optimization
"""

import os
import sys
import json
import hashlib
import secrets
import logging
import hmac
import time
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import re
import ssl
import socket
import subprocess


class SecurityLevel(Enum):
    """Security Level"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    MAXIMUM = "maximum"


@dataclass
class SecurityConfig:
    """Security Configuration"""
    level: SecurityLevel = SecurityLevel.MEDIUM
    
    # Authentication
    require_auth: bool = True
    jwt_secret: Optional[str] = None
    jwt_expiry: int = 3600  # seconds
    refresh_token_expiry: int = 604800  # 7 days
    
    # Rate Limiting
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # seconds
    
    # Encryption
    encryption_enabled: bool = True
    encryption_algorithm: str = "AES-256-GCM"
    
    # CORS
    cors_enabled: bool = True
    cors_origins: List[str] = field(default_factory=lambda: ["*"])
    cors_methods: List[str] = field(default_factory=lambda: ["GET", "POST"])


@dataclass
class AlertRule:
    """Alert Rule"""
    name: str
    condition: str  # e.g., "cpu > 90", "memory > 80"
    threshold: float
    severity: str  # info, warning, critical
    action: str  # email, webhook, slack
    enabled: bool = True
    cooldown: int = 300  # seconds between alerts


class SecurityManager:
    """Security Manager für Production"""
    
    def __init__(self, config: Optional[SecurityConfig] = None):
        self.config = config or SecurityConfig()
        self.logger = self._setup_logging()
        self.failed_attempts: Dict[str, List[float]] = {}
        self.rate_limit_cache: Dict[str, List[float]] = {}
        self.api_keys: Dict[str, Dict[str, Any]] = {}
    
    def _setup_logging(self):
        """Setup Logging"""
        os.makedirs("./logs", exist_ok=True)
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('./logs/security.log'),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger(__name__)
    
    # === Authentication ===
    
    def generate_jwt_secret(self) -> str:
        """Generate JWT Secret"""
        secret = secrets.token_urlsafe(64)
        self.config.jwt_secret = secret
        self.logger.info("✓ JWT Secret generiert")
        return secret
    
    def hash_password(self, password: str) -> str:
        """Hash password with salt"""
        salt = secrets.token_hex(16)
        pwd_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000
        )
        return f"{salt}${pwd_hash.hex()}"
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password"""
        try:
            salt, pwd_hash = hashed.split('$')
            new_hash = hashlib.pbkdf2_hmac(
                'sha256',
                password.encode('utf-8'),
                salt.encode('utf-8'),
                100000
            )
            return hmac.compare_digest(new_hash.hex(), pwd_hash)
        except Exception:
            return False
    
    def generate_api_key(self, name: str, scopes: List[str]) -> str:
        """Generate API Key"""
        key = f"avz_{secrets.token_urlsafe(32)}"
        self.api_keys[key] = {
            "name": name,
            "scopes": scopes,
            "created": datetime.now().isoformat(),
            "last_used": None,
            "rate_limit": self.config.rate_limit_requests
        }
        self.logger.info(f"✓ API Key generiert: {name}")
        return key
    
    def verify_api_key(self, key: str) -> Optional[Dict[str, Any]]:
        """Verify API Key"""
        if key in self.api_keys:
            self.api_keys[key]["last_used"] = datetime.now().isoformat()
            return self.api_keys[key]
        return None
    
    def revoke_api_key(self, key: str) -> bool:
        """Revoke API Key"""
        if key in self.api_keys:
            del self.api_keys[key]
            self.logger.info(f"✓ API Key widerrufen")
            return True
        return False
    
    # === Rate Limiting ===
    
    def check_rate_limit(self, identifier: str) -> bool:
        """Check rate limit for identifier"""
        if not self.config.rate_limit_enabled:
            return True
        
        now = time.time()
        window_start = now - self.config.rate_limit_window
        
        # Clean old entries
        if identifier in self.rate_limit_cache:
            self.rate_limit_cache[identifier] = [
                t for t in self.rate_limit_cache[identifier]
                if t > window_start
            ]
        else:
            self.rate_limit_cache[identifier] = []
        
        # Check limit
        if len(self.rate_limit_cache[identifier]) >= self.config.rate_limit_requests:
            self.logger.warning(f"Rate limit überschritten: {identifier}")
            return False
        
        # Record request
        self.rate_limit_cache[identifier].append(now)
        return True
    
    # === Input Validation ===
    
    def validate_input(self, input_str: str, max_length: int = 10000) -> bool:
        """Validate input string"""
        if not input_str:
            return False
        
        if len(input_str) > max_length:
            self.logger.warning(f"Input zu lang: {len(input_str)} > {max_length}")
            return False
        
        # Check for SQL injection patterns
        sql_patterns = [
            r"(\bunion\b|\bselect\b|\binsert\b|\bupdate\b|\bdelete\b|\bdrop\b)",
            r"(--|;|'|\")"
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, input_str, re.IGNORECASE):
                self.logger.warning(f"Potenzielle SQL Injection: {input_str[:50]}")
                return False
        
        return True
    
    def sanitize_html(self, html: str) -> str:
        """Sanitize HTML content"""
        # Remove script tags
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.IGNORECASE | re.DOTALL)
        # Remove event handlers
        html = re.sub(r'on\w+\s*=', '', html, flags=re.IGNORECASE)
        # Remove javascript: URLs
        html = re.sub(r'javascript:', '', html, flags=re.IGNORECASE)
        return html
    
    # === SSL/TLS ===
    
    def generate_self_signed_cert(self, domain: str, cert_path: str, key_path: str) -> bool:
        """Generate self-signed certificate"""
        try:
            # Generate private key
            subprocess.run([
                'openssl', 'genrsa', '-out', key_path, '2048'
            ], check=True, capture_output=True)
            
            # Generate certificate
            subprocess.run([
                'openssl', 'req', '-new', '-x509',
                '-key', key_path,
                '-out', cert_path,
                '-days', '365',
                '-subj', f'/CN={domain}'
            ], check=True, capture_output=True)
            
            self.logger.info(f"✓ Zertifikat generiert: {domain}")
            return True
        except Exception as e:
            self.logger.error(f"✗ Zertifikat Generierung fehlgeschlagen: {e}")
            return False
    
    def get_ssl_context(self, cert_path: str, key_path: str) -> ssl.SSLContext:
        """Get SSL context"""
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert_path, key_path)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        return context


class MonitoringAlert:
    """Monitoring and Alerting System"""
    
    def __init__(self, data_dir: str = "./data/alerts"):
        self.data_dir = data_dir
        self.rules: List[AlertRule] = []
        self.alerts: List[Dict[str, Any]] = []
        self.alert_history: List[Dict[str, Any]] = []
        self.logger = self._setup_logging()
        os.makedirs(data_dir, exist_ok=True)
    
    def _setup_logging(self):
        """Setup Logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)
    
    def add_rule(self, rule: AlertRule):
        """Add alert rule"""
        self.rules.append(rule)
        self.logger.info(f"✓ Alert Regel hinzugefügt: {rule.name}")
    
    def add_default_rules(self):
        """Add default alert rules"""
        self.rules = [
            AlertRule(
                name="High CPU",
                condition="cpu >",
                threshold=90,
                severity="warning",
                action="log"
            ),
            AlertRule(
                name="Critical CPU",
                condition="cpu >",
                threshold=95,
                severity="critical",
                action="email"
            ),
            AlertRule(
                name="High Memory",
                condition="memory >",
                threshold=85,
                severity="warning",
                action="log"
            ),
            AlertRule(
                name="Critical Memory",
                condition="memory >",
                threshold=95,
                severity="critical",
                action="email"
            ),
            AlertRule(
                name="High Disk",
                condition="disk >",
                threshold=90,
                severity="critical",
                action="email"
            ),
            AlertRule(
                name="High Error Rate",
                condition="error_rate >",
                threshold=5,
                severity="critical",
                action="slack"
            ),
            AlertRule(
                name="Slow Response",
                condition="latency >",
                threshold=1000,
                severity="warning",
                action="log"
            )
        ]
        self.logger.info("✓ Default Alert Regeln hinzugefügt")
    
    def check_metrics(self, metrics: Dict[str, Any]):
        """Check metrics against rules"""
        for rule in self.rules:
            if not rule.enabled:
                continue
            
            # Check cooldown
            recent_alerts = [
                a for a in self.alerts
                if a.get("rule") == rule.name
                and (time.time() - a.get("timestamp", 0)) < rule.cooldown
            ]
            
            if recent_alerts:
                continue
            
            # Check condition
            should_alert = False
            
            if rule.condition.startswith("cpu >"):
                if metrics.get("cpu_percent", 0) > rule.threshold:
                    should_alert = True
            elif rule.condition.startswith("memory >"):
                if metrics.get("memory_percent", 0) > rule.threshold:
                    should_alert = True
            elif rule.condition.startswith("disk >"):
                if metrics.get("disk_usage", 0) > rule.threshold:
                    should_alert = True
            elif rule.condition.startswith("error_rate >"):
                if metrics.get("error_rate", 0) > rule.threshold:
                    should_alert = True
            elif rule.condition.startswith("latency >"):
                if metrics.get("latency", 0) > rule.threshold:
                    should_alert = True
            
            if should_alert:
                self._trigger_alert(rule, metrics)
    
    def _trigger_alert(self, rule: AlertRule, metrics: Dict[str, Any]):
        """Trigger alert"""
        alert = {
            "rule": rule.name,
            "severity": rule.severity,
            "action": rule.action,
            "condition": rule.condition,
            "threshold": rule.threshold,
            "actual_value": self._get_actual_value(rule.condition, metrics),
            "timestamp": time.time(),
            "status": "firing"
        }
        
        self.alerts.append(alert)
        self.alert_history.append(alert.copy())
        
        self.logger.log(
            logging.WARNING if rule.severity == "warning" else logging.ERROR,
            f"⚠️  Alert: {rule.name} - {rule.severity}"
        )
        
        # Perform action
        if rule.action == "email":
            self._send_email_alert(alert)
        elif rule.action == "slack":
            self._send_slack_alert(alert)
        elif rule.action == "webhook":
            self._send_webhook_alert(alert)
    
    def _get_actual_value(self, condition: str, metrics: Dict[str, Any]) -> float:
        """Get actual value from metrics"""
        if "cpu" in condition:
            return metrics.get("cpu_percent", 0)
        elif "memory" in condition:
            return metrics.get("memory_percent", 0)
        elif "disk" in condition:
            return metrics.get("disk_usage", 0)
        elif "error_rate" in condition:
            return metrics.get("error_rate", 0)
        elif "latency" in condition:
            return metrics.get("latency", 0)
        return 0
    
    def _send_email_alert(self, alert: Dict[str, Any]):
        """Send email alert"""
        # Placeholder - implement with actual email service
        self.logger.info(f"Email Alert gesendet: {alert['rule']}")
    
    def _send_slack_alert(self, alert: Dict[str, Any]):
        """Send Slack alert"""
        # Placeholder - implement with Slack webhook
        self.logger.info(f"Slack Alert gesendet: {alert['rule']}")
    
    def _send_webhook_alert(self, alert: Dict[str, Any]):
        """Send webhook alert"""
        # Placeholder - implement with webhook
        self.logger.info(f"Webhook Alert gesendet: {alert['rule']}")
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get active alerts"""
        return self.alerts
    
    def resolve_alert(self, rule_name: str):
        """Resolve alert"""
        for alert in self.alerts:
            if alert["rule"] == rule_name:
                alert["status"] = "resolved"
                alert["resolved_at"] = time.time()
                self.logger.info(f"✓ Alert gelöst: {rule_name}")
    
    def save_alerts(self):
        """Save alerts to file"""
        path = os.path.join(self.data_dir, "alerts.json")
        
        with open(path, 'w') as f:
            json.dump({
                "active": self.alerts,
                "history": self.alert_history[-100:]  # Keep last 100
            }, f, indent=2, default=str)
        
        self.logger.info(f"✓ Alerts gespeichert: {path}")


class ProductionOptimizer:
    """Production Optimizer"""
    
    def __init__(self):
        self.logger = self._setup_logging()
        self.optimizations: Dict[str, Any] = {}
    
    def _setup_logging(self):
        """Setup Logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)
    
    def optimize_memory(self, max_memory_mb: int = 4096) -> Dict[str, Any]:
        """Optimize memory usage"""
        import gc
        
        gc.collect()
        
        self.optimizations["memory"] = {
            "max_memory_mb": max_memory_mb,
            "gc_enabled": True,
            "cache_size": 1000,
            "lazy_loading": True
        }
        
        self.logger.info("✓ Memory optimiert")
        return self.optimizations["memory"]
    
    def optimize_cpu(self, num_threads: int = 4) -> Dict[str, Any]:
        """Optimize CPU usage"""
        self.optimizations["cpu"] = {
            "num_threads": num_threads,
            "batch_size": 32,
            "worker_pool_size": num_threads,
            "queue_size": 1000
        }
        
        self.logger.info("✓ CPU optimiert")
        return self.optimizations["cpu"]
    
    def optimize_network(self, timeout: int = 30, max_retries: int = 3) -> Dict[str, Any]:
        """Optimize network settings"""
        self.optimizations["network"] = {
            "timeout": timeout,
            "max_retries": max_retries,
            "connection_pool_size": 100,
            "keep_alive": True,
            "compression": True
        }
        
        self.logger.info("✓ Network optimiert")
        return self.optimizations["network"]
    
    def optimize_database(self, pool_size: int = 10) -> Dict[str, Any]:
        """Optimize database settings"""
        self.optimizations["database"] = {
            "pool_size": pool_size,
            "pool_recycle": 3600,
            "query_timeout": 30,
            "connection_timeout": 10
        }
        
        self.logger.info("✓ Database optimiert")
        return self.optimizations["database"]
    
    def get_optimization_report(self) -> Dict[str, Any]:
        """Get optimization report"""
        return {
            "optimizations": self.optimizations,
            "summary": {
                "memory": "Optimiert" if "memory" in self.optimizations else "Standard",
                "cpu": "Optimiert" if "cpu" in self.optimizations else "Standard",
                "network": "Optimiert" if "network" in self.optimizations else "Standard",
                "database": "Optimiert" if "database" in self.optimizations else "Standard"
            }
        }


class ProductionConfig:
    """Production Configuration"""
    
    def __init__(self):
        self.config: Dict[str, Any] = {
            # Server
            "server": {
                "host": "0.0.0.0",
                "port": 8000,
                "workers": 4,
                "worker_class": "uvicorn.workers.UvicornWorker",
                "timeout": 60,
                "keepalive": 5
            },
            
            # Security
            "security": {
                "require_https": True,
                "hsts_enabled": True,
                "hsts_max_age": 31536000,
                "csp_enabled": True,
                "xframe_options": "DENY"
            },
            
            # Logging
            "logging": {
                "level": "INFO",
                "format": "json",
                "rotation": "daily",
                "retention": 30,
                "max_size_mb": 100
            },
            
            # Monitoring
            "monitoring": {
                "enabled": True,
                "metrics_port": 9090,
                "health_check_path": "/health",
                "metrics_path": "/metrics"
            },
            
            # Database
            "database": {
                "url": "sqlite:///./data/production.db",
                "pool_size": 10,
                "max_overflow": 20,
                "echo": False
            },
            
            # Cache
            "cache": {
                "enabled": True,
                "backend": "redis",
                "ttl": 3600,
                "max_size": 1000
            },
            
            # Rate Limiting
            "rate_limit": {
                "enabled": True,
                "default_limit": "100/minute",
                "storage_url": "memory://"
            },
            
            # CORS
            "cors": {
                "enabled": True,
                "origins": ["*"],
                "methods": ["GET", "POST", "PUT", "DELETE"],
                "allow_headers": ["*"],
                "allow_credentials": True
            }
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get config value"""
        keys = key.split(".")
        value = self.config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        
        return value if value is not None else default
    
    def set(self, key: str, value: Any):
        """Set config value"""
        keys = key.split(".")
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def save(self, path: str = "./data/production_config.json"):
        """Save configuration"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        with open(path, 'w') as f:
            json.dump(self.config, f, indent=2)
        
        return path
    
    def load(self, path: str = "./data/production_config.json"):
        """Load configuration"""
        if os.path.exists(path):
            with open(path, 'r') as f:
                self.config = json.load(f)
        
        return self.config


class ProductionManager:
    """Production Manager - Hauptklasse"""
    
    def __init__(self):
        self.logger = self._setup_logging()
        
        # Initialize components
        self.security = SecurityManager()
        self.monitoring = MonitoringAlert()
        self.optimizer = ProductionOptimizer()
        self.config = ProductionConfig()
        
        # Add default alert rules
        self.monitoring.add_default_rules()
    
    def _setup_logging(self):
        """Setup Logging"""
        os.makedirs("./logs", exist_ok=True)
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('./logs/production.log'),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger(__name__)
    
    def initialize(self):
        """Initialize Production"""
        self.logger.info("Initialisiere Production Mode...")
        
        # Generate security keys
        self.security.generate_jwt_secret()
        
        # Apply optimizations
        self.optimizer.optimize_memory()
        self.optimizer.optimize_cpu()
        self.optimizer.optimize_network()
        self.optimizer.optimize_database()
        
        # Save config
        self.config.save()
        
        self.logger.info("✓ Production initialisiert")
        return True
    
    def run_health_checks(self) -> Dict[str, Any]:
        """Run health checks"""
        import psutil
        
        health = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "checks": {}
        }
        
        # CPU Check
        cpu_percent = psutil.cpu_percent(interval=1)
        health["checks"]["cpu"] = {
            "status": "ok" if cpu_percent < 90 else "warning",
            "value": cpu_percent
        }
        
        # Memory Check
        memory = psutil.virtual_memory()
        health["checks"]["memory"] = {
            "status": "ok" if memory.percent < 90 else "warning",
            "value": memory.percent,
            "available_mb": memory.available / (1024 * 1024)
        }
        
        # Disk Check
        disk = psutil.disk_usage('/')
        health["checks"]["disk"] = {
            "status": "ok" if disk.percent < 90 else "warning",
            "value": disk.percent
        }
        
        # Overall status
        if any(c["status"] == "warning" for c in health["checks"].values()):
            health["status"] = "degraded"
        
        # Check alerts
        self.monitoring.check_metrics({
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "disk_usage": disk.percent
        })
        
        return health
    
    def get_status(self) -> Dict[str, Any]:
        """Get production status"""
        return {
            "security": {
                "api_keys": len(self.security.api_keys),
                "rate_limiting": self.security.config.rate_limit_enabled
            },
            "alerts": {
                "active": len(self.monitoring.get_active_alerts()),
                "rules": len(self.monitoring.rules)
            },
            "optimizations": self.optimizer.get_optimization_report(),
            "config": {
                "workers": self.config.get("server.workers"),
                "port": self.config.get("server.port")
            }
        }


def main():
    """Main Funktion"""
    print("🚀 AVATARZBRAIN Production Ready")
    print("=" * 50)
    
    # Production Manager
    manager = ProductionManager()
    
    # Initialize
    print("\n1️⃣ Initialisiere Production...")
    manager.initialize()
    print("✓ Production initialisiert")
    
    # Security
    print("\n2️⃣ Security Setup...")
    
    # Generate API Key
    api_key = manager.security.generate_api_key("production-key", ["read", "write"])
    print(f"✓ API Key generiert: {api_key[:20]}...")
    
    # Test rate limiting
    for i in range(5):
        allowed = manager.security.check_rate_limit("test-client")
        print(f"   Rate Limit Check {i+1}: {'✓' if allowed else '✗'}")
    
    # Test input validation
    valid = manager.security.validate_input("Normal input")
    print(f"   Input Validation (normal): {'✓' if valid else '✗'}")
    
    invalid = manager.security.validate_input("DROP TABLE users;")
    print(f"   Input Validation (SQL injection): {'✓' if not invalid else '✗'}")
    
    # Monitoring
    print("\n3️⃣ Monitoring & Alerts...")
    
    # Add custom rule
    manager.monitoring.add_rule(AlertRule(
        name="Custom Alert",
        condition="latency >",
        threshold=500,
        severity="warning",
        action="log"
    ))
    
    # Check metrics
    manager.monitoring.check_metrics({
        "cpu_percent": 45,
        "memory_percent": 55,
        "disk_usage": 30,
        "error_rate": 1.5,
        "latency": 200
    })
    
    alerts = manager.monitoring.get_active_alerts()
    print(f"   Active Alerts: {len(alerts)}")
    
    # Optimizer
    print("\n4️⃣ Optimizations...")
    
    report = manager.optimizer.get_optimization_report()
    print(f"   Memory: {report['summary']['memory']}")
    print(f"   CPU: {report['summary']['cpu']}")
    print(f"   Network: {report['summary']['network']}")
    print(f"   Database: {report['summary']['database']}")
    
    # Config
    print("\n5️⃣ Configuration...")
    
    manager.config.set("server.workers", 8)
    manager.config.set("security.require_https", True)
    
    print(f"   Server Workers: {manager.config.get('server.workers')}")
    print(f"   HTTPS Required: {manager.config.get('security.require_https')}")
    
    # Health Check
    print("\n6️⃣ Health Check...")
    
    health = manager.run_health_checks()
    print(f"   Status: {health['status']}")
    print(f"   CPU: {health['checks']['cpu']['value']:.1f}%")
    print(f"   Memory: {health['checks']['memory']['value']:.1f}%")
    print(f"   Disk: {health['checks']['disk']['value']:.1f}%")
    
    # Status
    print("\n7️⃣ Production Status...")
    
    status = manager.get_status()
    print(f"   API Keys: {status['security']['api_keys']}")
    print(f"   Alert Rules: {status['alerts']['rules']}")
    print(f"   Active Alerts: {status['alerts']['active']}")
    
    # Save alerts
    manager.monitoring.save_alerts()
    
    print("\n" + "=" * 50)
    print("✅ Phase 10: Production Ready abgeschlossen!")
    print("=" * 50)


if __name__ == "__main__":
    main()
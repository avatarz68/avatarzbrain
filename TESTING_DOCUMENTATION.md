# Phase 9: Testing - Dokumentation

## Übersicht

Phase 9 implementiert das Testing-Framework für AVATARZBRAIN:
- Unit Tests
- Integration Tests
- Performance Tests
- CI/CD Pipeline (GitHub Actions)

## Komponenten

### 1. Testing Module (`src/testing.py`)

#### TestResult
Test Result Datenklasse:
- test_name
- status (pass, fail, error, skip)
- duration
- message
- error
- timestamp
- metadata

#### TestSuite
Test Suite Datenklasse:
- name
- tests
- results
- status
- start_time, end_time

#### TestRunner
Test Runner:
- Test-Sammlung
- Test-Ausführung (sequentiell oder parallel)
- Result-Sammlung
- Report-Generierung

#### UnitTests
Unit Tests für alle Module:
- Model Registry
- Model Config
- Distributed Processor
- Batch Processor
- Analytics
- Model Router
- Deployment Config

#### IntegrationTests
Integration Tests:
- Full Workflow
- Multi-Model Workflow
- Batch Workflow

#### PerformanceTests
Performance Tests:
- Throughput Test
- Latency Test (P50, P95, P99)
- Concurrent Requests
- Memory Usage

#### CICDPipeline
CI/CD Pipeline:
- Stage-Management
- Pipeline-Ausführung
- Log-Speicherung

## Installation

```bash
# Install dependencies
pip install -r requirements_testing.txt
```

## Verwendung

### Test Runner

```python
from testing import TestRunner, UnitTests

# Runner erstellen
runner = TestRunner(verbose=True)

# Tests hinzufügen
runner.add_test("MyTests", UnitTests.test_model_registry, "Test Model Registry")

# Suite ausführen
runner.run_suite("MyTests")

# Alle Tests ausführen
runner.run_all()

# Report speichern
report = runner.save_report()
```

### Unit Tests ausführen

```python
# Einzelne Unit Tests
UnitTests.test_model_registry()
UnitTests.test_model_config()
UnitTests.test_distributed_processor()

# Alle Unit Tests
run_unit_tests()
```

### Integration Tests ausführen

```python
# Einzelne Integration Tests
IntegrationTests.test_full_workflow()
IntegrationTests.test_multi_model_workflow()

# Alle Integration Tests
run_integration_tests()
```

### Performance Tests ausführen

```python
from testing import PerformanceTests

performance = PerformanceTests()

# Throughput Test
throughput = performance.test_throughput(num_requests=100)
print(f"Throughput: {throughput['requests_per_second']} req/s")

# Latency Test
latency = performance.test_latency(num_requests=50)
print(f"P95: {latency['p95']*1000}ms")

# Concurrent Test
concurrent = performance.test_concurrent_requests(num_concurrent=10)
print(f"Concurrent Throughput: {concurrent['throughput']} req/s")

# Memory Test
memory = performance.test_memory_usage(num_operations=100)
print(f"Memory Increase: {memory['increase_mb']} MB")
```

### CI/CD Pipeline

```python
from testing import CICDPipeline

pipeline = CICDPipeline()

# Stages hinzufügen
pipeline.add_stage("Lint", "flake8 src/")
pipeline.add_stage("Test", "pytest tests/")
pipeline.add_stage("Build", "docker build -t avatarzbrain .")
pipeline.add_stage("Deploy", "docker push registry/app")

# Pipeline ausführen
result = pipeline.run()
```

## CLI Verwendung

```bash
# Alle Tests ausführen
python src/testing.py

# Nur Unit Tests
python -m pytest tests/unit/ -v

# Nur Integration Tests
python -m pytest tests/integration/ -v

# Mit Coverage
python -m pytest tests/ --cov=src --cov-report=html

# Performance Tests
python src/testing.py --performance

# CI/CD Pipeline
python src/testing.py --pipeline
```

## Test Report

Der Test Report wird gespeichert unter:
```
data/tests/report.json
```

Format:
```json
{
  "summary": {
    "timestamp": "2024-01-01T00:00:00",
    "total_suites": 3,
    "total_tests": 25,
    "passed": 24,
    "failed": 1,
    "errors": 0,
    "pass_rate": 0.96
  },
  "details": {
    "UnitTests": [...],
    "IntegrationTests": [...],
    "PerformanceTests": [...]
  }
}
```

## CI/CD Pipeline

Die CI/CD Pipeline wird automatisch bei jedem Push ausgeführt:

### Stages

1. **Lint**
   - flake8
   - black
   - mypy

2. **Test**
   - Unit Tests
   - Integration Tests
   - Coverage Report

3. **Performance**
   - Throughput Test
   - Latency Test
   - Memory Test

4. **Build**
   - Docker Image Build
   - Image Tests

5. **Deploy**
   - Deploy zu Server

6. **Docs**
   - Documentation Build

### GitHub Actions Configuration

Datei: `.github/workflows/ci.yml`

```yaml
on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]
```

## Performance Benchmarks

### Expected Performance

| Metric | Target | Threshold |
|--------|--------|-----------|
| Throughput | 50 req/s | 20 req/s |
| Latency P95 | 200ms | 500ms |
| Memory Increase | < 100MB | < 500MB |
| Concurrent Users | 10 | 5 |

### Performance Optimization

1. **Batch Processing**
   - Konfiguriere optimale Batch-Größe
   - Nutze asynchrone Verarbeitung

2. **Caching**
   - Implementiere Response-Caching
   - Nutze In-Memory Cache

3. **Connection Pooling**
   - Nutze Connection Pooling
   - Konfiguriere Pool-Size

## Best Practices

### Test Organization

```
tests/
├── unit/
│   ├── test_model_registry.py
│   ├── test_model_manager.py
│   ├── test_analytics.py
│   └── ...
├── integration/
│   ├── test_workflow.py
│   └── ...
├── performance/
│   └── test_benchmark.py
└── conftest.py
```

### Test Naming

```python
def test_<module>_<functionality>():
    """Test description"""
    pass
```

### Test Independence

- Jeder Test sollte unabhängig sein
- Nutze Fixtures für Setup/Teardown
- Cleanup nach jedem Test

### Test Coverage

Ziel: > 80% Coverage

Module Coverage:
- Model Registry: 90%
- Model Manager: 85%
- Analytics: 80%
- Deployment: 75%
- Extensions: 70%

## Troubleshooting

### Test failures

```bash
# Debug with verbose output
pytest -vvs tests/

# Debug with pdb
pytest --pdb tests/

# Run single test
pytest tests/unit/test_model_registry.py::test_registration -v

# Show locals on failure
pytest -l tests/
```

### Slow tests

```bash
# Profile tests
pytest --durations=10 tests/

# Run in parallel
pytest -n auto tests/

# Skip slow tests
pytest -m "not slow" tests/
```

### CI/CD failures

```bash
# Check logs
cat logs/tests.log

# Check pipeline log
cat data/tests/pipeline-*.json

# Re-run failed stages
pipeline.add_stage("Retry", "command", continue_on_error=True)
```

## Continuous Integration

### GitHub Actions Setup

1. Repository Settings → Secrets
   - SSH_KEY
   - SERVER
   - DOCKER_USERNAME
   - DOCKER_PASSWORD

2. Enable GitHub Actions

3. Push to main branch

### Local CI Simulation

```bash
# Simulate CI pipeline
python src/testing.py --pipeline

# Check pipeline status
cat data/tests/pipeline-*.json
```

## Test Report Analysis

### Pass Rate Trends

```python
# Analyze historical data
import json
import matplotlib.pyplot as plt

# Load reports
reports = [...]
pass_rates = [r['summary']['pass_rate'] for r in reports]

# Plot
plt.plot(pass_rates)
plt.xlabel('Run')
plt.ylabel('Pass Rate')
plt.title('Test Pass Rate Over Time')
```

### Performance Trends

```python
# Analyze performance
throughputs = [r['throughput']['requests_per_second'] for r in performance_results]
latencies = [r['latency']['p95'] for r in performance_results]

# Compare with benchmarks
print(f"Throughput: {mean(throughputs):.2f} req/s (target: 50)")
print(f"Latency P95: {mean(latencies)*1000:.2f}ms (target: 200ms)")
```

## Nächste Schritte

1. **Phase 10**: Production Ready
   - Security Hardening
   - Production Deployment
   - Monitoring & Alerting

2. **Optimierung**:
   - Performance Tuning
   - Test Coverage erhöhen
   - Automated Performance Regression

## Ressourcen

- [pytest Documentation](https://docs.pytest.org/)
- [GitHub Actions](https://docs.github.com/en/actions)
- [Test Coverage](https://coverage.readthedocs.io/)
- [Performance Testing Best Practices](https://example.com/perf-testing)

---

**Phase 9: Testing** - ✅ Abgeschlossen
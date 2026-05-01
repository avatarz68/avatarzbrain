# Phase 8: Erweiterungen - Dokumentation

## Übersicht

Phase 8 implementiert Erweiterungen für AVATARZBRAIN:
- Mehrere Modelle (Model Registry)
- Distributed Processing
- Batch Processing
- Advanced Analytics
- Intelligente Model-Auswahl (Model Router)

## Komponenten

### 1. Model Registry (`src/extensions.py` - ModelRegistry)

Model Registry für die Verwaltung mehrerer Modelle:
- Model-Registrierung und -Entfernung
- Model-Typen: Language, Vision, Audio, Embedding, Multimodal
- Metadaten-Speicherung
- Registry-Persistenz (JSON)

### 2. Model Manager (`src/extensions.py` - ModelManager)

Model Manager für das Laden und Verwalten von Modellen:
- Asynchrones Laden von Modellen
- Usage-Statistiken
- Thread-sicheres Management
- Lazy Loading

### 3. Distributed Processor (`src/extensions.py` - DistributedProcessor)

Distributed Processing für parallele Ausführung:
- ThreadPoolExecutor-basierte Worker
- Task-Queue für Work Distribution
- Concurrent Execution
- Result-Sammlung

### 4. Batch Processor (`src/extensions.py` - BatchProcessor)

Batch Processing für effiziente Inference:
- Batch-Sammlung mit konfigurierbarer Größe
- Automatische Batch-Verarbeitung
- Request/Response Tracking

### 5. Advanced Analytics (`src/extensions.py` - AdvancedAnalytics)

Advanced Analytics für Performance-Metriken:
- Inference-Tracking
- Latenz-Metriken
- Success/Error Tracking
- Token-Durchsatz
- Analytics-Persistenz

### 6. Model Router (`src/extensions.py` - ModelRouter)

Intelligente Model-Auswahl:
- Regelbasierte Routing
- Query-Klassifikation
- Context-Aware Routing
- Performance-basiertes Routing

### 7. Extensions Manager (`src/extensions.py` - ExtensionsManager)

Hauptklasse für alle Erweiterungen:
- Initialisierung aller Komponenten
- Koordinierte Verwaltung
- Graceful Shutdown

## Installation

```bash
# Install dependencies
pip install -r requirements_extensions.txt
```

## Verwendung

### Model Registry

```python
from extensions import ModelRegistry, ModelConfig, ModelType

# Registry erstellen
registry = ModelRegistry()

# Model registrieren
config = ModelConfig(
    name="llama-1b",
    model_type=ModelType.LANGUAGE,
    parameters=1_000_000_000,
    context_length=4096
)
registry.register_model(config)

# Modelle auflisten
models = registry.list_models()
language_models = registry.list_models(ModelType.LANGUAGE)

# Model entfernen
registry.unregister_model("llama-1b")
```

### Model Manager

```python
from extensions import ModelManager, ModelRegistry

registry = ModelRegistry()
manager = ModelManager(registry)

# Model laden
manager.load_model("llama-1b")

# Prüfen ob geladen
if manager.is_loaded("llama-1b"):
    print("Model ist geladen")

# Usage Stats
stats = manager.get_usage_stats("llama-1b")
print(f"Inferences: {stats['total_inferences']}")
print(f"Success Rate: {stats['success_rate']}")

# Model entladen
manager.unload_model("llama-1b")
```

### Distributed Processing

```python
from extensions import DistributedProcessor

# Processor erstellen
processor = DistributedProcessor(num_workers=4)

# Worker starten
processor.start_workers()

# Task submitten
task_id = processor.submit_task(my_function, arg1, arg2)

# Result abrufen
result = processor.get_result(task_id, timeout=10)

# Worker stoppen
processor.stop_workers()
```

### Batch Processing

```python
from extensions import BatchProcessor, ModelManager

batch = BatchProcessor(batch_size=32)

# Requests hinzufügen
for i in range(100):
    batch_ready = batch.add_request(
        request_id=f"req-{i}",
        data={"text": f"input-{i}"},
        model_name="llama-1b"
    )
    
    if batch_ready:
        # Batch verarbeiten
        results = batch.process_batch(model_manager)

# Result abrufen
result = batch.get_result("req-0")
```

### Advanced Analytics

```python
from extensions import AdvancedAnalytics

analytics = AdvancedAnalytics()

# Inference recorden
analytics.record_inference(
    model_name="llama-1b",
    input_tokens=100,
    output_tokens=200,
    latency=0.5,
    success=True
)

# Error recorden
analytics.record_error(
    model_name="llama-1b",
    error_type="timeout",
    error_message="Request timed out"
)

# Analytics abrufen
summary = analytics.get_summary()
print(f"Total Inferences: {summary['total_inferences']}")

model_analytics = analytics.get_analytics("llama-1b")
print(f"Success Rate: {model_analytics['success_rate']}")

# Analytics speichern
analytics.save_analytics()

# Analytics laden
analytics.load_analytics()
```

### Model Router

```python
from extensions import ModelRouter, ModelRegistry, AdvancedAnalytics

router = ModelRouter(registry, analytics)

# Routing Regel hinzufügen
router.add_routing_rule(
    "short_explanation",
    {"query_types": ["explanation"], "max_length": 50},
    "llama-1b"
)

# Query routen
model = router.route("What is AI?", None)
model = router.route("Explain this", {"image": True})

# Supported query types:
# - explanation
# - tutorial
# - comparison
# - summary
# - generation
# - general
```

### Extensions Manager

```python
from extensions import ExtensionsManager

manager = ExtensionsManager()

# Initialisieren
manager.initialize()

# Model hinzufügen
manager.add_model(
    name="phi-2",
    model_type=ModelType.LANGUAGE,
    parameters=2_700_000_000
)

# Query verarbeiten
result = manager.process_query("What is machine learning?")

# Shutdown
manager.shutdown()
```

## Model Types

```python
from extensions import ModelType

# Available types:
ModelType.LANGUAGE      # Textgenerierung
ModelType.VISION        # Bildverarbeitung
ModelType.AUDIO         # Audioverarbeitung
ModelType.EMBEDDING     # Text-Embeddings
ModelType.MULTIMODAL     # Mehrere Modalitäten
```

## Model Konfiguration

```python
from extensions import ModelConfig

config = ModelConfig(
    name="model-name",
    model_type=ModelType.LANGUAGE,
    path="/path/to/model",
    url="https://example.com/model.bin",
    size=1_000_000_000,  # bytes
    parameters=1_000_000_000,
    quantization="fp16",
    device="cuda",
    max_memory={"cpu": 8_000_000_000, "gpu": 4_000_000_000},
    context_length=4096,
    metadata={
        "language": "multilingual",
        "license": "mit"
    }
)
```

## Routing Rules

```python
# Example routing rules

# Short explanations -> small model
router.add_routing_rule(
    "short_explanation",
    {"query_types": ["explanation"], "max_length": 50},
    "llama-1b"
)

# Vision tasks -> vision model
router.add_routing_rule(
    "vision_tasks",
    {"query_types": ["general"], "context_keys": ["image"]},
    "clip-vit"
)

# Audio tasks -> audio model
router.add_routing_rule(
    "audio_tasks",
    {"query_types": ["general"], "context_keys": ["audio"]},
    "whisper-small"
)

# Long content -> large model
router.add_routing_rule(
    "long_content",
    {"query_types": ["generation"], "min_length": 500},
    "phi-2"
)

# High success rate requirement
router.add_routing_rule(
    "high_accuracy",
    {"query_types": ["comparison"], "min_success_rate": 0.95},
    "gpt-3.5"
)
```

## Performance Metriken

### Inference Metriken
- Input/Output Tokens
- Latenz (total, avg, min, max)
- Tokens pro Sekunde
- Success/Error Rate

### System Metriken
- Memory Usage
- GPU Utilization
- Batch Queue Size
- Worker Utilization

### Analytics
- Model Performance
- Query Distribution
- Error Patterns
- Usage Trends

## Datenstrukturen

### Model Registry
```json
{
  "models": {
    "llama-1b": {
      "name": "llama-1b",
      "model_type": "language",
      "path": "/data/models/llama-1b.bin",
      "parameters": 1000000000,
      "context_length": 4096,
      "metadata": {}
    }
  }
}
```

### Analytics
```json
{
  "metrics": [
    {
      "timestamp": "2024-01-01T00:00:00",
      "model_name": "llama-1b",
      "input_tokens": 100,
      "output_tokens": 200,
      "latency": 0.5,
      "success": true,
      "tokens_per_second": 600
    }
  ],
  "analytics": {
    "llama-1b": {
      "total_inferences": 1000,
      "successful_inferences": 980,
      "failed_inferences": 20,
      "success_rate": 0.98,
      "avg_latency": 0.55,
      "avg_tokens_per_second": 580
    }
  }
}
```

## Best Practices

### Model Management
1. **Lazy Loading**: Lade Modelle nur bei Bedarf
2. **Unload Unused**: Entlade nicht benötigte Modelle
3. **Memory Management**: Überwache Speichernutzung
4. **Quantization**: Nutze Quantisierung für große Modelle

### Distributed Processing
1. **Worker Count**: Wähle Worker-Anzahl basierend auf CPU-Cores
2. **Task Size**: Teile große Tasks in kleinere auf
3. **Timeout**: Setze Timeouts für Tasks
4. **Error Handling**: Behandle Fehler in Workern

### Batch Processing
1. **Batch Size**: Optimiere Batch-Größe für deine Hardware
2. **Timeout**: Verarbeite Batch nach Timeout wenn nicht voll
3. **Priority**: Implementiere Priority-Queue wenn nötig
4. **Backpressure**: Implementiere Backpressure bei Volllast

### Analytics
1. **Sampling**: Sample große Datenmengen für Performance
2. **Aggregation**: Aggregiere Metriken periodisch
3. **Retention**: Konfiguriere Retention-Policy
4. **Export**: Exportiere Analytics regelmäßig

### Routing
1. **Rules Order**: Beachte Reihenfolge der Regeln
2. **Default Route**: Definiere immer einen Fallback
3. **Performance**: Nutze Performance-Daten für Routing
4. **Context**: Nutze Kontext für besseres Routing

## Troubleshooting

### Model lädt nicht
```python
# Check model config
config = registry.get_model("model-name")
print(config)

# Check file exists
import os
print(os.path.exists(config.path))

# Check permissions
import stat
st = os.stat(config.path)
print(oct(st.st_mode))
```

### Distributed Processing langsam
```python
# Check worker count
processor = DistributedProcessor(num_workers=4)

# Monitor queue size
print(f"Queue size: {processor.task_queue.qsize()}")

# Check worker threads
import threading
print(f"Active threads: {threading.active_count()}")
```

### Analytics zeigen keine Daten
```python
# Check metrics
analytics = AdvancedAnalytics()
print(f"Metrics: {len(analytics.metrics)}")

# Reload analytics
analytics.load_analytics()

# Check file exists
import os
print(os.path.exists("./data/analytics/analytics.json"))
```

## Erweiterungen

### Custom Model Types
```python
class CustomModelType(Enum):
    GRAPH = "graph"
    TABLE = "table"
    
# Register custom type
ModelTypeRegistry.register(CustomModelType.GRAPH)
```

### Custom Routing Strategies
```python
class CustomRouter(ModelRouter):
    def route(self, query, context):
        # Custom routing logic
        return "custom-model"
```

### Custom Analytics
```python
class CustomAnalytics(AdvancedAnalytics):
    def calculate_custom_metric(self, model_name):
        # Custom metric calculation
        return value
```

## Nächste Schritte

1. **Phase 9**: Testing
   - Unit Tests
   - Integration Tests
   - Performance Tests

2. **Phase 10**: Production Ready
   - Security Hardening
   - Production Deployment
   - Monitoring & Alerting

## Ressourcen

- [Model Management Best Practices](https://example.com/model-management)
- [Distributed Computing Patterns](https://example.com/distributed)
- [Analytics & Monitoring](https://example.com/analytics)
- [Routing Algorithms](https://example.com/routing)

---

**Phase 8: Erweiterungen** - ✅ Abgeschlossen
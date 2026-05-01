#!/usr/bin/env python3
"""
AVATARZBRAIN Extensions Demo
Demonstriert mehrere Modelle, Distributed Processing und Advanced Analytics
"""

import os
import sys
import time
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from extensions import (
    ModelType,
    ModelConfig,
    ModelRegistry,
    ModelManager,
    DistributedProcessor,
    BatchProcessor,
    AdvancedAnalytics,
    ModelRouter,
    ExtensionsManager
)


def setup_logging():
    """Setup Logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger(__name__)


def demo_model_registry():
    """Demo: Model Registry"""
    print("\n" + "="*60)
    print("📦 Demo: Model Registry")
    print("="*60)
    
    registry = ModelRegistry()
    
    print("\n1️⃣ Registriere Modelle...")
    
    # Language Model
    config = ModelConfig(
        name="llama-1b",
        model_type=ModelType.LANGUAGE,
        parameters=1_000_000_000,
        context_length=4096,
        metadata={"language": "multilingual", "license": "mit"}
    )
    registry.register_model(config)
    
    # Vision Model
    config = ModelConfig(
        name="clip-vit-base",
        model_type=ModelType.VISION,
        parameters=151_000_000,
        metadata={"architecture": "ViT-B/32", "license": "mit"}
    )
    registry.register_model(config)
    
    # Audio Model
    config = ModelConfig(
        name="whisper-small",
        model_type=ModelType.AUDIO,
        parameters=244_000_000,
        metadata={"language": "multilingual", "license": "apache-2.0"}
    )
    registry.register_model(config)
    
    # Embedding Model
    config = ModelConfig(
        name="embed-1b",
        model_type=ModelType.EMBEDDING,
        parameters=1_000_000_000,
        metadata={"dimensions": 4096, "license": "cc-by-sa-4.0"}
    )
    registry.register_model(config)
    
    print("\n2️⃣ Liste alle Modelle...")
    models = registry.list_models()
    print(f"✓ {len(models)} Modelle registriert:")
    
    for model in models:
        print(f"   - {model.name}:")
        print(f"     Type: {model.model_type.value}")
        print(f"     Parameters: {model.parameters:,}")
        print(f"     Context: {model.context_length}")
    
    print("\n3️⃣ Liste Modelle nach Typ...")
    
    for model_type in ModelType:
        type_models = registry.list_models(model_type)
        if type_models:
            print(f"\n   {model_type.value.capitalize()} Models:")
            for model in type_models:
                print(f"     - {model.name}")


def demo_model_manager():
    """Demo: Model Manager"""
    print("\n" + "="*60)
    print("🧠 Demo: Model Manager")
    print("="*60)
    
    registry = ModelRegistry()
    
    # Register test model
    config = ModelConfig(
        name="test-model",
        model_type=ModelType.LANGUAGE,
        parameters=1_000_000_000
    )
    registry.register_model(config)
    
    manager = ModelManager(registry)
    
    print("\n1️⃣ Lade Model...")
    if manager.load_model("test-model"):
        print("✓ Model geladen")
    
    print("\n2️⃣ Prüfe geladene Modelle...")
    print(f"   test-model geladen: {manager.is_loaded('test-model')}")
    
    print("\n3️⃣ Usage Statistiken...")
    stats = manager.get_usage_stats("test-model")
    if stats:
        print(f"   Load Count: {stats['load_count']}")
        print(f"   Total Inferences: {stats['total_inferences']}")
        print(f"   Last Used: {stats['last_used']}")
    
    print("\n4️⃣ Entlade Model...")
    if manager.unload_model("test-model"):
        print("✓ Model entladen")


def demo_distributed_processing():
    """Demo: Distributed Processing"""
    print("\n" + "="*60)
    print("⚡ Demo: Distributed Processing")
    print("="*60)
    
    processor = DistributedProcessor(num_workers=4)
    
    print("\n1️⃣ Starte Worker...")
    processor.start_workers()
    print("✓ 4 Worker gestartet")
    
    print("\n2️⃣ Submit Tasks...")
    
    def process_func(x):
        """Simple processing function"""
        return x * 2
    
    task_ids = []
    for i in range(10):
        task_id = processor.submit_task(process_func, i)
        task_ids.append(task_id)
        print(f"   Task {i} -> {task_id[:8]}...")
    
    print("\n3️⃣ Sammle Results...")
    for task_id in task_ids:
        result = processor.get_result(task_id, timeout=5)
        if result:
            print(f"   {task_id[:8]}... -> {result.get('result')}")
    
    print("\n4️⃣ Stoppe Worker...")
    processor.stop_workers()
    print("✓ Worker gestoppt")


def demo_batch_processing():
    """Demo: Batch Processing"""
    print("\n" + "="*60)
    print("📋 Demo: Batch Processing")
    print("="*60)
    
    batch_processor = BatchProcessor(batch_size=5)
    
    print("\n1️⃣ Add Requests...")
    
    for i in range(10):
        batch_ready = batch_processor.add_request(
            request_id=f"req-{i}",
            data={"input": f"data-{i}"},
            model_name="test-model"
        )
        print(f"   Request {i}: batch_ready={batch_ready}")
    
    print("\n2️⃣ Process Batch...")
    manager = ModelManager(ModelRegistry())
    results = batch_processor.process_batch(manager)
    print(f"✓ {len(results)} Requests verarbeitet")
    
    for result in results:
        print(f"   - {result['request_id']}: {result['status']}")


def demo_analytics():
    """Demo: Advanced Analytics"""
    print("\n" + "="*60)
    print("📊 Demo: Advanced Analytics")
    print("="*60)
    
    analytics = AdvancedAnalytics()
    
    print("\n1️⃣ Record Inferences...")
    
    # Record some sample inferences
    for i in range(10):
        analytics.record_inference(
            model_name="llama-1b",
            input_tokens=100 + i * 10,
            output_tokens=200 + i * 20,
            latency=0.5 + i * 0.1,
            success=True
        )
    
    # Record some failures
    analytics.record_error("llama-1b", "timeout", "Request timed out")
    analytics.record_error("clip-vit", "memory", "Out of memory")
    
    print("✓ 10 Inferences recorded")
    print("✓ 2 Errors recorded")
    
    print("\n2️⃣ Get Analytics...")
    
    analytics_summary = analytics.get_summary()
    print(f"\n   Total Inferences: {analytics_summary['total_inferences']}")
    print(f"   Total Errors: {analytics_summary['total_errors']}")
    print(f"   Models: {', '.join(analytics_summary['models'])}")
    
    print("\n3️⃣ Model Analytics...")
    
    for model_name, model_analytics in analytics_summary['analytics'].items():
        print(f"\n   {model_name}:")
        print(f"   - Total: {model_analytics['total_inferences']}")
        print(f"   - Success Rate: {model_analytics['success_rate']:.1%}")
        print(f"   - Avg Latency: {model_analytics['avg_latency']:.3f}s")
        print(f"   - Min Latency: {model_analytics['min_latency']:.3f}s")
        print(f"   - Max Latency: {model_analytics['max_latency']:.3f}s")
        print(f"   - Tokens/s: {model_analytics['avg_tokens_per_second']:.1f}")
    
    print("\n4️⃣ Save Analytics...")
    analytics.save_analytics()
    print("✓ Analytics saved")


def demo_model_router():
    """Demo: Model Router"""
    print("\n" + "="*60)
    print("🔀 Demo: Model Router")
    print("="*60)
    
    registry = ModelRegistry()
    analytics = AdvancedAnalytics()
    router = ModelRouter(registry, analytics)
    
    # Register models
    registry.register_model(ModelConfig(
        name="llama-1b",
        model_type=ModelType.LANGUAGE,
        parameters=1_000_000_000
    ))
    registry.register_model(ModelConfig(
        name="clip-vit",
        model_type=ModelType.VISION,
        parameters=151_000_000
    ))
    
    # Add routing rules
    print("\n1️⃣ Add Routing Rules...")
    
    router.add_routing_rule(
        "short_explanation",
        {"query_types": ["explanation"], "max_length": 50},
        "llama-1b"
    )
    
    router.add_routing_rule(
        "vision_tasks",
        {"query_types": ["general"], "context_keys": ["image"]},
        "clip-vit"
    )
    
    print("✓ Routing rules added")
    
    print("\n2️⃣ Route Queries...")
    
    queries = [
        ("What is quantum physics?", None),
        ("Explain this concept", {"image": True}),
        ("Describe the image", {"image": True}),
        ("How do I cook pasta?", None),
    ]
    
    for query, context in queries:
        model = router.route(query, context)
        print(f"   Query: {query[:40]}...")
        print(f"   Context: {context}")
        print(f"   → Model: {model}")
        print()


def demo_extensions_manager():
    """Demo: Extensions Manager"""
    print("\n" + "="*60)
    print("🚀 Demo: Extensions Manager")
    print("="*60)
    
    manager = ExtensionsManager()
    
    print("\n1️⃣ Initialisiere...")
    manager.initialize()
    print("✓ Extensions initialisiert")
    
    print("\n2️⃣ Add Models...")
    manager.add_model(
        name="phi-2",
        model_type=ModelType.LANGUAGE,
        parameters=2_700_000_000
    )
    print("✓ Model hinzugefügt: phi-2")
    
    print("\n3️⃣ Process Queries...")
    
    result = manager.process_query("What is machine learning?")
    print(f"   Result: {result}")
    
    print("\n4️⃣ Shutdown...")
    manager.shutdown()
    print("✓ Extensions gestoppt")


def main():
    """Main Funktion"""
    print("🚀 AVATARZBRAIN Extensions Demo")
    print("=" * 60)
    
    # Demo: Model Registry
    demo_model_registry()
    
    # Demo: Model Manager
    demo_model_manager()
    
    # Demo: Distributed Processing
    demo_distributed_processing()
    
    # Demo: Batch Processing
    demo_batch_processing()
    
    # Demo: Analytics
    demo_analytics()
    
    # Demo: Model Router
    demo_model_router()
    
    # Demo: Extensions Manager
    demo_extensions_manager()
    
    print("\n" + "="*60)
    print("✅ Extensions Demo abgeschlossen!")
    print("="*60)


if __name__ == "__main__":
    main()
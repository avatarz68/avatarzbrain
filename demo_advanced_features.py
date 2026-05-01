"""
AVATARZBRAIN - Advanced Features Demo
Demonstriert Fine-Tuning, RAG und Knowledge Graph
"""

import sys
from pathlib import Path

# Füge src zum Pfad hinzu
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import Config, Logger
from fine_tuning import FineTuner, SkillFineTuner, FineTuningConfig
from rag_integration import RAGSystem, RAGQueryProcessor
from knowledge_graph import KnowledgeGraph, SkillKnowledgeGraphBuilder, KnowledgeGraphQuery


def demo_fine_tuning():
    """Demo: Fine-Tuning"""
    print("=" * 60)
    print("Demo: Fine-Tuning")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Erstelle Fine-Tuner
    fine_tuner = FineTuner(config, logger)
    print(f"\n✓ Fine-Tuner erstellt")

    # Status prüfen
    status = fine_tuner.get_status()
    print(f"\nStatus:")
    print(f"  Modell geladen: {status['model_loaded']}")
    print(f"  Tokenizer geladen: {status['tokenizer_loaded']}")

    # Skill Fine-Tuning Demo
    print("\n" + "-" * 60)
    print("Skill Fine-Tuning Demo")
    print("-" * 60)

    skill_fine_tuner = SkillFineTuner(config, logger)

    # Prüfe ob Skills vorhanden
    skills_path = Path(config.get('paths.skills', './data/skills'))
    if skills_path.exists():
        skills = [d.name for d in skills_path.iterdir() if d.is_dir()]

        if skills:
            skill_name = skills[0]
            print(f"\nVerwende Skill: {skill_name}")

            # Bereite Daten vor
            data = skill_fine_tuner.prepare_skill_data(skill_name)
            print(f"✓ {len(data)} Beispiele aus Skill extrahiert")

            if data:
                print(f"\nBeispiel-Daten:")
                for i, item in enumerate(data[:2]):
                    print(f"\n  Beispiel {i+1}:")
                    print(f"    Instruction: {item['instruction'][:50]}...")
                    print(f"    Output: {item['output'][:50]}...")

                # Fine-Tuning Konfiguration
                ft_config = FineTuningConfig({
                    'model_name': config.get('models.text.name', 'google/gemma-3-1b-it'),
                    'output_dir': './data/models/fine_tuned',
                    'num_train_epochs': 1,  # Reduziert für Demo
                    'per_device_train_batch_size': 2,
                    'gradient_accumulation_steps': 2,
                    'learning_rate': 5e-5,
                    'use_lora': True,
                    'lora_r': 8,
                    'lora_alpha': 32
                })

                print(f"\nFine-Tuning Konfiguration:")
                print(f"  Model: {ft_config.model_name}")
                print(f"  Epochs: {ft_config.num_train_epochs}")
                print(f"  Batch Size: {ft_config.per_device_train_batch_size}")
                print(f"  Learning Rate: {ft_config.learning_rate}")
                print(f"  Use LoRA: {ft_config.use_lora}")

                print(f"\nHinweis: Vollständiges Fine-Tuning erfordert PyTorch und Transformers")
                print(f"Installieren Sie mit: pip install torch transformers peft datasets")
        else:
            print(f"\nKeine Skills vorhanden. Erstellen Sie zuerst einen Skill.")
    else:
        print(f"\nKeine Skills vorhanden. Erstellen Sie zuerst einen Skill.")


def demo_rag():
    """Demo: RAG Integration"""
    print("\n" + "=" * 60)
    print("Demo: RAG Integration")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Erstelle RAG System
    rag_system = RAGSystem(config, logger)
    print(f"\n✓ RAG System erstellt")

    # Initialisiere
    print(f"\nInitialisiere RAG System...")
    initialized = rag_system.initialize()

    if initialized:
        print(f"✓ RAG System initialisiert")

        # Status prüfen
        status = rag_system.get_status()
        print(f"\nStatus:")
        print(f"  Embedding Model geladen: {status['embedding_model_loaded']}")
        print(f"  Vector Store Größe: {status['vector_store_size']}")
        print(f"  Verwende FAISS: {status['use_faiss']}")

        # Füge Dokumente aus Skill hinzu
        print("\n" + "-" * 60)
        print("Füge Dokumente aus Skill hinzu")
        print("-" * 60)

        skills_path = Path(config.get('paths.skills', './data/skills'))
        if skills_path.exists():
            skills = [d.name for d in skills_path.iterdir() if d.is_dir()]

            if skills:
                skill_name = skills[0]
                print(f"\nVerwende Skill: {skill_name}")

                rag_system.add_documents_from_skill(skill_name)

                # Status nach Hinzufügen
                status = rag_system.get_status()
                print(f"\nStatus nach Hinzufügen:")
                print(f"  Vector Store Größe: {status['vector_store_size']}")

                # Retrieve Demo
                print("\n" + "-" * 60)
                print("Retrieve Demo")
                print("-" * 60)

                query = "Was sind die Hauptkomponenten?"
                print(f"\nQuery: {query}")

                documents = rag_system.retrieve(query, k=3)

                print(f"\n{len(documents)} relevante Dokumente gefunden:")
                for i, doc in enumerate(documents):
                    print(f"\n  Dokument {i+1}:")
                    print(f"    Typ: {doc.metadata.get('type', 'unknown')}")
                    print(f"    Quelle: {doc.metadata.get('source', 'unknown')}")
                    print(f"    Inhalt: {doc.content[:100]}...")

                # Generiere Kontext
                print("\n" + "-" * 60)
                print("Generiere Kontext")
                print("-" * 60)

                context = rag_system.generate_context(query, k=2)
                print(f"\nKontext:\n{context[:500]}...")

                # RAG Query Processor
                print("\n" + "-" * 60)
                print("RAG Query Processor")
                print("-" * 60)

                rag_query_processor = RAGQueryProcessor(config, logger, rag_system)
                result = rag_query_processor.process(query, skill_name)

                print(f"\nQuery Processing Ergebnis:")
                print(f"  Query: {result['query']}")
                print(f"  Skill: {result['skill']}")
                print(f"  Kontext-Länge: {len(result['context'])} Zeichen")
                print(f"  Prompt-Länge: {len(result['prompt'])} Zeichen")

                # Speichere RAG System
                print("\n" + "-" * 60)
                print("Speichere RAG System")
                print("-" * 60)

                rag_path = './data/rag'
                rag_system.save(rag_path)
                print(f"✓ RAG System gespeichert: {rag_path}")

            else:
                print(f"\nKeine Skills vorhanden. Erstellen Sie zuerst einen Skill.")
        else:
            print(f"\nKeine Skills vorhanden. Erstellen Sie zuerst einen Skill.")
    else:
        print(f"\n✗ RAG System konnte nicht initialisiert werden")
        print(f"Installieren Sie Sentence Transformers mit: pip install sentence-transformers")
        print(f"Installieren Sie FAISS mit: pip install faiss-cpu")


def demo_knowledge_graph():
    """Demo: Knowledge Graph"""
    print("\n" + "=" * 60)
    print("Demo: Knowledge Graph")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Erstelle Knowledge Graph Builder
    kg_builder = SkillKnowledgeGraphBuilder(config, logger)
    print(f"\n✓ Knowledge Graph Builder erstellt")

    # Baue Knowledge Graph aus Skill
    print("\n" + "-" * 60)
    print("Baue Knowledge Graph aus Skill")
    print("-" * 60)

    skills_path = Path(config.get('paths.skills', './data/skills'))
    if skills_path.exists():
        skills = [d.name for d in skills_path.iterdir() if d.is_dir()]

        if skills:
            skill_name = skills[0]
            print(f"\nVerwende Skill: {skill_name}")

            kg = kg_builder.build_from_skill(skill_name)

            print(f"\nKnowledge Graph erstellt:")
            print(f"  Entities: {len(kg.entities)}")
            print(f"  Relationen: {len(kg.relations)}")

            # Statistiken
            print("\n" + "-" * 60)
            print("Statistiken")
            print("-" * 60)

            stats = kg.get_statistics()
            print(f"\n{stats}")

            # Entities nach Typ
            print("\n" + "-" * 60)
            print("Entities nach Typ")
            print("-" * 60)

            for entity_type, count in stats['entity_types'].items():
                print(f"  {entity_type}: {count}")

            # Relationen nach Typ
            print("\n" + "-" * 60)
            print("Relationen nach Typ")
            print("-" * 60)

            for relation_type, count in stats['relation_types'].items():
                print(f"  {relation_type}: {count}")

            # Query Demo
            print("\n" + "-" * 60)
            print("Knowledge Graph Query")
            print("-" * 60)

            kg_query = KnowledgeGraphQuery(kg)

            query = "Was sind die Hauptkomponenten?"
            print(f"\nQuery: {query}")

            result = kg_query.query(query)

            print(f"\nQuery Ergebnis:")
            print(f"  Entities gefunden: {len(result['entities'])}")
            print(f"  Relationen gefunden: {len(result['relations'])}")
            print(f"  Pfade gefunden: {len(result['paths'])}")

            if result['entities']:
                print(f"\n  Entities:")
                for entity in result['entities'][:3]:
                    print(f"    - {entity['name']} ({entity['type']})")

            # Speichere Knowledge Graph
            print("\n" + "-" * 60)
            print("Speichere Knowledge Graph")
            print("-" * 60)

            kg_path = './data/knowledge_graph'
            kg.save(kg_path)
            print(f"✓ Knowledge Graph gespeichert: {kg_path}")

            # Visualisierung (optional)
            print("\n" + "-" * 60)
            print("Visualisierung")
            print("-" * 60)

            print(f"\nHinweis: Visualisierung erfordert NetworkX und Matplotlib")
            print(f"Installieren Sie mit: pip install networkx matplotlib")

        else:
            print(f"\nKeine Skills vorhanden. Erstellen Sie zuerst einen Skill.")
    else:
        print(f"\nKeine Skills vorhanden. Erstellen Sie zuerst einen Skill.")


def demo_integration():
    """Demo: Integration aller Features"""
    print("\n" + "=" * 60)
    print("Demo: Integration aller Features")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    print(f"\n✓ Konfiguration geladen")

    # Zeige verfügbare Features
    print("\n" + "-" * 60)
    print("Verfügbare Features")
    print("-" * 60)

    features = {
        'Fine-Tuning': 'torch' in sys.modules or 'torch' in str(sys.modules),
        'RAG': 'sentence_transformers' in sys.modules or 'sentence_transformers' in str(sys.modules),
        'Knowledge Graph': 'networkx' in sys.modules or 'networkx' in str(sys.modules)
    }

    for feature, available in features.items():
        status = "✓" if available else "✗"
        print(f"  {status} {feature}")

    # Integration Demo
    print("\n" + "-" * 60)
    print("Integration Workflow")
    print("-" * 60)

    print(f"\n1. Skill erstellen")
    print(f"2. Deep Research durchführen")
    print(f"3. Knowledge Graph erstellen")
    print(f"4. RAG System initialisieren")
    print(f"5. Fine-Tuning durchführen")
    print(f"6. Query mit RAG verarbeiten")

    print(f"\nHinweis: Vollständige Integration erfordert alle optionalen Dependencies")
    print(f"Installieren Sie mit: pip install torch transformers peft datasets sentence-transformers faiss-cpu networkx matplotlib")


def main():
    """Führe alle Demos durch"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 12 + "AVATARZBRAIN - Advanced Features Demo" + " " * 12 + "║")
    print("╚" + "=" * 58 + "╝")
    print("\n")

    demos = [
        demo_fine_tuning,
        demo_rag,
        demo_knowledge_graph,
        demo_integration
    ]

    for demo in demos:
        try:
            demo()
        except Exception as e:
            print(f"\n✗ Demo fehlgeschlagen mit Exception: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 60)
    print("Alle Demos abgeschlossen!")
    print("=" * 60)


if __name__ == "__main__":
    main()

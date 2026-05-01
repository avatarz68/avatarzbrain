"""
AVATARZBRAIN - Query Processing Demo
Demonstriert die Query Processing mit LLM
"""

import sys
from pathlib import Path

# Füge src zum Pfad hinzu
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import Config, Logger, PathManager
from avatarzbrain import AVATARZBRAIN


def demo_query_processing():
    """Demo: Query Processing"""
    print("=" * 60)
    print("Demo: Query Processing mit LLM")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Erstelle AVATARZBRAIN
    avatar = AVATARZBRAIN()
    print(f"\n✓ AVATARZBRAIN initialisiert: {avatar}")

    # Status prüfen
    status = avatar.status()
    print(f"\nStatus:")
    print(f"  Name: {status['name']}")
    print(f"  Version: {status['version']}")
    print(f"  Skills: {', '.join(status['skills']) if status['skills'] else 'Keine'}")
    print(f"  Modelle geladen:")
    print(f"    Text: {'✓' if status['models_loaded'].get('text') else '✗'}")
    print(f"    Vision: {'✓' if status['models_loaded'].get('vision') else '✗'}")
    print(f"  Query Processor: {'✓' if status.get('query_processor_available') else '✗'}")
    print(f"  Research Pipeline: {'✓' if status.get('research_pipeline_available') else '✗'}")

    # Test-Query
    print("\n" + "-" * 60)
    print("Test-Query 1: Allgemeine Frage")
    print("-" * 60)

    query1 = "Was ist AVATARZBRAIN?"
    print(f"\nFrage: {query1}")

    answer1 = avatar.query(query1)
    print(f"\nAntwort:\n{answer1}")

    # Test-Query mit Skill
    print("\n" + "-" * 60)
    print("Test-Query 2: Mit Skill")
    print("-" * 60)

    # Prüfe ob demo-skill existiert
    if 'demo-skill' in status['skills']:
        query2 = "Was sind die Hauptkomponenten?"
        print(f"\nFrage: {query2}")
        print(f"Skill: demo-skill")

        answer2 = avatar.query(query2, skill="demo-skill")
        print(f"\nAntwort:\n{answer2}")
    else:
        print("\nKein demo-skill vorhanden. Erstelle zuerst einen Skill mit Deep Research.")

    # Test-Query ohne LLM
    print("\n" + "-" * 60)
    print("Test-Query 3: Ohne LLM (Fallback)")
    print("-" * 60)

    query3 = "Erkläre mir das Konzept von Knowledge Bases"
    print(f"\nFrage: {query3}")

    # Erstelle AVATARZBRAIN ohne LLM
    avatar_no_llm = AVATARZBRAIN()
    answer3 = avatar_no_llm.query(query3)
    print(f"\nAntwort:\n{answer3}")


def demo_research_and_query():
    """Demo: Research und Query"""
    print("\n" + "=" * 60)
    print("Demo: Research und Query")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Erstelle AVATARZBRAIN
    avatar = AVATARZBRAIN()
    avatar.initialize_models()

    print(f"\n✓ Modelle initialisiert")

    # Erstelle neuen Skill
    skill_name = "test-query-skill"
    print(f"\nErstelle Skill: {skill_name}")
    avatar.create_skill(skill_name)

    # Führe Research durch
    print(f"\nFühre Research durch...")

    from research_pipeline import DeepResearchPipeline
    from utils import PathManager

    paths = PathManager(config)
    pipeline = DeepResearchPipeline(config, logger, paths)

    # Test-Quellen
    test_sources = [
        "https://example.com"
    ]

    result = pipeline.run_research(skill_name, test_sources)

    if result['success']:
        print(f"✓ Research erfolgreich")
        print(f"  Quellen: {result['sources_processed']}")
        print(f"  Entities: {result['entities_created']}")
        print(f"  Concepts: {result['concepts_created']}")
    else:
        print(f"✗ Research fehlgeschlagen: {result.get('message')}")
        return

    # Query
    print(f"\n" + "-" * 60)
    print("Query nach Research")
    print("-" * 60)

    query = "Was wurde über example.com gefunden?"
    print(f"\nFrage: {query}")

    answer = avatar.query(query, skill=skill_name)
    print(f"\nAntwort:\n{answer}")


def demo_chat_interface():
    """Demo: Chat Interface"""
    print("\n" + "=" * 60)
    print("Demo: Chat Interface")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Erstelle AVATARZBRAIN
    avatar = AVATARZBRAIN()
    avatar.initialize_models()

    print(f"\n✓ AVATARZBRAIN mit Chat-Interface initialisiert")

    # Chat-Beispiel
    print("\n" + "-" * 60)
    print("Chat-Beispiel")
    print("-" * 60)

    messages = [
        "Hallo! Kannst du mir helfen?",
        "Erkläre mir wie AVATARZBRAIN funktioniert.",
        "Danke für die Erklärung!"
    ]

    for message in messages:
        print(f"\nUser: {message}")

        if avatar.query_processor and avatar.query_processor.chat_interface:
            result = avatar.query_processor.chat(message)
            if result['success']:
                print(f"Assistant: {result['answer']}")
                print(f"  (Dauer: {result['duration']:.2f}s, LLM: {result['used_llm']})")
            else:
                print(f"Error: {result['message']}")
        else:
            print("Assistant: Chat-Interface nicht verfügbar")


def main():
    """Führe alle Demos durch"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 12 + "AVATARZBRAIN - Query Processing Demo" + " " * 12 + "║")
    print("╚" + "=" * 58 + "╝")
    print("\n")

    demos = [
        demo_query_processing,
        demo_research_and_query,
        demo_chat_interface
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

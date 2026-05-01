"""
AVATARZBRAIN - Test Script
Testet die grundlegende Funktionalität
"""

import sys
from pathlib import Path

# Füge src zum Pfad hinzu
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import Config, Logger, PathManager, Timer, MarkdownFormatter
from avatarzbrain import AVATARZBRAIN


def test_config():
    """Teste Konfiguration"""
    print("=" * 60)
    print("Test 1: Konfiguration")
    print("=" * 60)

    try:
        config = Config("config.yaml")
        print(f"✓ Konfiguration geladen")
        print(f"  Projekt: {config.get('project.name')}")
        print(f"  Version: {config.get('project.version')}")
        print(f"  Beschreibung: {config.get('project.description')}")
        return True
    except Exception as e:
        print(f"✗ Fehler: {e}")
        return False


def test_logger():
    """Teste Logger"""
    print("\n" + "=" * 60)
    print("Test 2: Logger")
    print("=" * 60)

    try:
        config = Config("config.yaml")
        logger = Logger(config)
        print(f"✓ Logger initialisiert")
        logger.info("Test-Info-Nachricht")
        logger.warning("Test-Warning-Nachricht")
        logger.debug("Test-Debug-Nachricht")
        return True
    except Exception as e:
        print(f"✗ Fehler: {e}")
        return False


def test_path_manager():
    """Teste Pfad-Manager"""
    print("\n" + "=" * 60)
    print("Test 3: Pfad-Manager")
    print("=" * 60)

    try:
        config = Config("config.yaml")
        paths = PathManager(config)
        print(f"✓ Pfad-Manager initialisiert")
        print(f"  Root: {paths.root}")
        print(f"  Src: {paths.src}")
        print(f"  Models: {paths.models}")
        print(f"  Data: {paths.data}")
        print(f"  Knowledge Base: {paths.knowledge_base}")
        print(f"  Logs: {paths.logs}")
        return True
    except Exception as e:
        print(f"✗ Fehler: {e}")
        return False


def test_timer():
    """Teste Timer"""
    print("\n" + "=" * 60)
    print("Test 4: Timer")
    print("=" * 60)

    try:
        import time
        with Timer() as timer:
            time.sleep(0.1)

        elapsed = timer.elapsed()
        print(f"✓ Timer funktioniert")
        print(f"  Verstrichene Zeit: {elapsed:.3f} Sekunden")
        return True
    except Exception as e:
        print(f"✗ Fehler: {e}")
        return False


def test_markdown_formatter():
    """Teste Markdown Formatter"""
    print("\n" + "=" * 60)
    print("Test 5: Markdown Formatter")
    print("=" * 60)

    try:
        # Teste Entity-Formatierung
        entity_content = {
            'definition': 'Dies ist eine Test-Definition',
            'types': [
                {'name': 'Typ 1', 'description': 'Beschreibung von Typ 1'},
                {'name': 'Typ 2', 'description': 'Beschreibung von Typ 2'}
            ],
            'properties': ['Eigenschaft 1', 'Eigenschaft 2'],
            'references': ['Referenz 1', 'Referenz 2'],
            'sources': [
                {'title': 'Quelle 1', 'url': 'https://example.com/1'},
                {'title': 'Quelle 2', 'url': 'https://example.com/2'}
            ]
        }

        md = MarkdownFormatter.format_entity("Test Entity", entity_content)
        print(f"✓ Entity-Formatierung funktioniert")
        print(f"  Länge: {len(md)} Zeichen")

        # Teste Concept-Formatierung
        concept_content = {
            'overview': 'Dies ist eine Test-Overview',
            'key_concepts': ['Konzept 1', 'Konzept 2', 'Konzept 3'],
            'related_entities': ['Entity 1', 'Entity 2'],
            'research_summary': 'Dies ist eine Zusammenfassung der Forschung'
        }

        md = MarkdownFormatter.format_concept("Test Concept", concept_content)
        print(f"✓ Concept-Formatierung funktioniert")
        print(f"  Länge: {len(md)} Zeichen")

        return True
    except Exception as e:
        print(f"✗ Fehler: {e}")
        return False


def test_avatarzbrain():
    """Teste AVATARZBRAIN"""
    print("\n" + "=" * 60)
    print("Test 6: AVATARZBRAIN")
    print("=" * 60)

    try:
        avatar = AVATARZBRAIN()
        print(f"✓ AVATARZBRAIN initialisiert")
        print(f"  {avatar}")

        # Teste Status
        status = avatar.status()
        print(f"✓ Status abgerufen")
        print(f"  Name: {status['name']}")
        print(f"  Version: {status['version']}")
        print(f"  Skills: {', '.join(status['skills']) if status['skills'] else 'Keine'}")

        return True
    except Exception as e:
        print(f"✗ Fehler: {e}")
        return False


def test_skill_creation():
    """Teste Skill-Erstellung"""
    print("\n" + "=" * 60)
    print("Test 7: Skill-Erstellung")
    print("=" * 60)

    try:
        avatar = AVATARZBRAIN()
        avatar.create_skill("test-skill")
        print(f"✓ Skill 'test-skill' erstellt")

        # Prüfe ob Verzeichnis existiert
        skill_path = Path("knowledge_base/skills/test-skill")
        if skill_path.exists():
            print(f"✓ Verzeichnis existiert: {skill_path}")

            # Prüfe ob Unterverzeichnisse existieren
            if (skill_path / "entities").exists():
                print(f"✓ entities/ Verzeichnis existiert")
            if (skill_path / "concepts").exists():
                print(f"✓ concepts/ Verzeichnis existiert")
            if (skill_path / "index.md").exists():
                print(f"✓ index.md existiert")

            return True
        else:
            print(f"✗ Verzeichnis existiert nicht: {skill_path}")
            return False

    except Exception as e:
        print(f"✗ Fehler: {e}")
        return False


def main():
    """Führe alle Tests durch"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "AVATARZBRAIN - Test Suite" + " " * 20 + "║")
    print("╚" + "=" * 58 + "╝")
    print("\n")

    tests = [
        test_config,
        test_logger,
        test_path_manager,
        test_timer,
        test_markdown_formatter,
        test_avatarzbrain,
        test_skill_creation
    ]

    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"\n✗ Test fehlgeschlagen mit Exception: {e}")
            results.append(False)

    # Zusammenfassung
    print("\n" + "=" * 60)
    print("Zusammenfassung")
    print("=" * 60)

    passed = sum(results)
    total = len(results)

    print(f"Bestanden: {passed}/{total}")

    if passed == total:
        print("\n✓ Alle Tests bestanden!")
        return 0
    else:
        print(f"\n✗ {total - passed} Test(s) fehlgeschlagen")
        return 1


if __name__ == "__main__":
    sys.exit(main())

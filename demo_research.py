"""
AVATARZBRAIN - Deep Research Demo
Demonstriert die Deep Research Pipeline
"""

import sys
from pathlib import Path

# Füge src zum Pfad hinzu
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import Config, Logger, PathManager
from research_pipeline import DeepResearchPipeline
from firecrawl_integration import FirecrawlScraper, JinaReaderScraper
from pdf_extraction import PDFExtractor, DocumentProcessor
from llm_extraction import KnowledgeStructurer


def demo_firecrawl():
    """Demo: Firecrawl Web Scraping"""
    print("=" * 60)
    print("Demo 1: Firecrawl Web Scraping")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    firecrawl = FirecrawlScraper(config, logger)

    # Test-URL
    test_url = "https://example.com"

    print(f"\nScrape URL: {test_url}")
    result = firecrawl.scrape_url(test_url)

    if result:
        print(f"✓ Erfolgreich gescraped")
        print(f"  Titel: {result['title']}")
        print(f"  Content-Länge: {len(result['content'])} Zeichen")
        print(f"  Source: {result['source']}")
    else:
        print("✗ Scraping fehlgeschlagen")


def demo_jina_reader():
    """Demo: Jina Reader Scraping"""
    print("\n" + "=" * 60)
    print("Demo 2: Jina Reader Scraping")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    jina = JinaReaderScraper(config, logger)

    # Test-URL
    test_url = "https://example.com"

    print(f"\nScrape URL: {test_url}")
    result = jina.scrape_url(test_url)

    if result:
        print(f"✓ Erfolgreich gescraped")
        print(f"  Titel: {result['title']}")
        print(f"  Content-Länge: {len(result['content'])} Zeichen")
        print(f"  Source: {result['source']}")
    else:
        print("✗ Scraping fehlgeschlagen")


def demo_pdf_extraction():
    """Demo: PDF Extraction"""
    print("\n" + "=" * 60)
    print("Demo 3: PDF Extraction")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    pdf_extractor = PDFExtractor(config, logger)

    # Erstelle eine Test-PDF-Datei
    test_pdf_path = Path("data/test.pdf")

    if not test_pdf_path.exists():
        print(f"Erstelle Test-PDF: {test_pdf_path}")
        test_pdf_path.parent.mkdir(parents=True, exist_ok=True)

        # Erstelle eine einfache Text-Datei als PDF-Ersatz
        test_text = """# Test Dokument

Dies ist ein Test-Dokument für AVATARZBRAIN.

## Überschrift 1

Hier ist some Text.

## Überschrift 2

- Punkt 1
- Punkt 2
- Punkt 3

## Definitionen

Diabetes ist eine Stoffwechselerkrankung.

Insulin ist ein Hormon.
"""

        test_pdf_path.write_text(test_text, encoding='utf-8')
        print(f"✓ Test-Datei erstellt")

    print(f"\nExtrahiere Dokument: {test_pdf_path}")

    doc_processor = DocumentProcessor(config, logger)
    result = doc_processor.process_document(test_pdf_path)

    if result:
        print(f"✓ Erfolgreich extrahiert")
        print(f"  Titel: {result['title']}")
        print(f"  Content-Länge: {len(result['content'])} Zeichen")
        print(f"  Source: {result['source']}")
    else:
        print("✗ Extraktion fehlgeschlagen")


def demo_knowledge_extraction():
    """Demo: Knowledge Extraction"""
    print("\n" + "=" * 60)
    print("Demo 4: Knowledge Extraction")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    knowledge_structurer = KnowledgeStructurer(config, logger)

    # Test-Content
    test_content = """# Diabetes Mellitus

Diabetes ist eine Stoffwechselerkrankung, die durch einen erhöhten Blutzuckerspiegel gekennzeichnet ist.

## Typen

Es gibt verschiedene Typen von Diabetes:

- Typ 1: Autoimmunerkrankung
- Typ 2: Insulinresistenz
- Gestationsdiabetes: Während der Schwangerschaft

## Symptome

Die häufigsten Symptome sind:

- Vermehrter Durst
- Häufiges Urinieren
- Müdigkeit
- Langsame Wundheilung

## Behandlung

Die Behandlung umfasst:

- Insulintherapie
- Ernährungsumstellung
- Bewegung

Insulin ist ein wichtiges Hormon für die Blutzuckerregulation.
"""

    print(f"\nExtrahiere Wissen aus Content ({len(test_content)} Zeichen)")

    knowledge = knowledge_structurer.structure_knowledge(test_content)

    print(f"✓ Wissen strukturiert")
    print(f"  Entities: {len(knowledge['entities'])}")
    print(f"  Concepts: {len(knowledge['concepts'])}")

    # Zeige einige Entities
    if knowledge['entities']:
        print(f"\n  Entities (erste 3):")
        for entity in knowledge['entities'][:3]:
            print(f"    - {entity['name']} ({entity['type']})")

    # Zeige einige Concepts
    if knowledge['concepts']:
        print(f"\n  Concepts (erste 3):")
        for concept in knowledge['concepts'][:3]:
            print(f"    - {concept['name']} ({concept['type']})")


def demo_full_research():
    """Demo: Vollständiger Research-Prozess"""
    print("\n" + "=" * 60)
    print("Demo 5: Vollständiger Research-Prozess")
    print("=" * 60)

    config = Config()
    logger = Logger(config)
    paths = PathManager(config)

    pipeline = DeepResearchPipeline(config, logger, paths)

    # Test-Quellen
    test_sources = [
        "https://example.com"
    ]

    print(f"\nStarte Research für Skill: 'demo-skill'")
    print(f"Quellen: {len(test_sources)}")

    result = pipeline.run_research("demo-skill", test_sources)

    if result['success']:
        print(f"\n✓ Research erfolgreich")
        print(f"  Dauer: {result['duration']:.2f} Sekunden")
        print(f"  Quellen verarbeitet: {result['sources_processed']}")
        print(f"  Entities erstellt: {result['entities_created']}")
        print(f"  Concepts erstellt: {result['concepts_created']}")
        print(f"  Entity-Dateien: {len(result['entity_files'])}")
        print(f"  Concept-Dateien: {len(result['concept_files'])}")
    else:
        print(f"\n✗ Research fehlgeschlagen: {result.get('message', 'Unknown error')}")


def main():
    """Führe alle Demos durch"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 15 + "AVATARZBRAIN - Deep Research Demo" + " " * 15 + "║")
    print("╚" + "=" * 58 + "╝")
    print("\n")

    demos = [
        demo_firecrawl,
        demo_jina_reader,
        demo_pdf_extraction,
        demo_knowledge_extraction,
        demo_full_research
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

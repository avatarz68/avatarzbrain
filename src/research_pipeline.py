"""
AVATARZBRAIN - Deep Research Pipeline
Modul für automatisierte Recherche und Wissens-Extraktion
"""

import re
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from utils import Config, Logger, PathManager, Timer, MarkdownFormatter, sanitize_filename
from firecrawl_integration import FirecrawlScraper, JinaReaderScraper
from pdf_extraction import PDFExtractor, DocumentProcessor
from llm_extraction import KnowledgeStructurer


class DeepResearchPipeline:
    """Deep Research Pipeline"""

    def __init__(self, config: Config, logger: Logger, path_manager: PathManager):
        self.config = config
        self.logger = logger
        self.paths = path_manager

        # Initialisiere Komponenten
        self.firecrawl = FirecrawlScraper(config, logger)
        self.jina_reader = JinaReaderScraper(config, logger)
        self.pdf_extractor = PDFExtractor(config, logger)
        self.document_processor = DocumentProcessor(config, logger)
        self.knowledge_structurer = KnowledgeStructurer(config, logger)

    def run_research(self, skill_name: str, sources: List[str]) -> Dict[str, Any]:
        """
        Führe Deep Research durch

        Args:
            skill_name: Name des Skills
            sources: Liste der Quellen (URLs oder PDF-Pfade)

        Returns:
            Dictionary mit Research-Ergebnissen
        """
        self.logger.info(f"Starte Deep Research für Skill: {skill_name}")

        with Timer() as timer:
            # Skill-Verzeichnis
            skill_path = self.paths.get_skill_path(skill_name)

            # Extrahiere Content
            extracted_content = self._extract_content(sources)

            if not extracted_content:
                self.logger.warning("Kein Content extrahiert")
                return {'success': False, 'message': 'Kein Content extrahiert'}

            # Strukturiere Wissen
            entities = self._extract_entities(extracted_content)
            concepts = self._extract_concepts(extracted_content)

            # Erstelle Markdown-Dateien
            entity_files = self.knowledge_structurer.create_markdown_files(
                {'entities': entities, 'concepts': concepts, 'summary': ''},
                skill_path
            )['entities']

            concept_files = self.knowledge_structurer.create_markdown_files(
                {'entities': entities, 'concepts': concepts, 'summary': ''},
                skill_path
            )['concepts']

            # Erstelle Index
            self._create_index(skill_path, entities, concepts)

            # Speichere Rohdaten
            self._save_raw_data(skill_path, extracted_content)

            # Log
            self._log_research(skill_name, extracted_content, entities, concepts)

        result = {
            'success': True,
            'skill': skill_name,
            'duration': timer.elapsed(),
            'sources_processed': len(extracted_content),
            'entities_created': len(entities),
            'concepts_created': len(concepts),
            'entity_files': [str(f) for f in entity_files],
            'concept_files': [str(f) for f in concept_files]
        }

        self.logger.info(f"Deep Research abgeschlossen: {result}")
        return result

    def _extract_content(self, sources: List[str]) -> List[Dict[str, Any]]:
        """Extrahiere Content aus Quellen"""
        extracted_content = []

        for source in sources:
            # Prüfe ob URL oder Dateipfad
            if source.startswith(('http://', 'https://')):
                # URL - Versuche Firecrawl zuerst, dann Jina Reader
                result = self.firecrawl.scrape_url(source)
                if not result:
                    result = self.jina_reader.scrape_url(source)
            else:
                # Dateipfad - Verwende Document Processor
                path = Path(source)
                result = self.document_processor.process_document(path)

            if result:
                extracted_content.append(result)

        return extracted_content

    def _extract_entities(self, content: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extrahiere Entitäten aus Content"""
        all_entities = []

        for item in content:
            # Extrahiere aus Markdown
            if 'markdown' in item:
                knowledge = self.knowledge_structurer.entity_extractor.extract_entities(item['markdown'])
                all_entities.extend(knowledge)
            # Extrahiere aus Content
            elif 'content' in item:
                knowledge = self.knowledge_structurer.entity_extractor.extract_entities(item['content'])
                all_entities.extend(knowledge)

        # Deduplizieren
        seen = set()
        unique_entities = []
        for entity in all_entities:
            key = entity['name'].lower()
            if key not in seen:
                seen.add(key)
                unique_entities.append(entity)

        return unique_entities

    def _extract_concepts(self, content: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extrahiere Konzepte aus Content"""
        all_concepts = []

        for item in content:
            # Extrahiere aus Markdown
            if 'markdown' in item:
                knowledge = self.knowledge_structurer.concept_extractor.extract_concepts(item['markdown'])
                all_concepts.extend(knowledge)
            # Extrahiere aus Content
            elif 'content' in item:
                knowledge = self.knowledge_structurer.concept_extractor.extract_concepts(item['content'])
                all_concepts.extend(knowledge)

        # Deduplizieren
        seen = set()
        unique_concepts = []
        for concept in all_concepts:
            key = concept['name'].lower()
            if key not in seen:
                seen.add(key)
                unique_concepts.append(concept)

        return unique_concepts

    def _create_index(self, skill_path: Path, entities: List, concepts: List):
        """Erstelle Index für den Skill"""
        index_content = f"# {skill_path.name}\n\n"
        index_content += f"Erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        # Entities
        index_content += "## Entities\n\n"
        for entity in entities:
            filename = sanitize_filename(entity['name'].lower().replace(' ', '_')) + '.md'
            index_content += f"- [{entity['name']}](entities/{filename})\n"

        # Concepts
        index_content += "\n## Concepts\n\n"
        for concept in concepts:
            filename = sanitize_filename(concept['name'].lower().replace(' ', '_')) + '.md'
            index_content += f"- [{concept['name']}](concepts/{filename})\n"

        # Speichere Index
        index_path = skill_path / "index.md"
        index_path.write_text(index_content, encoding='utf-8')

    def _save_raw_data(self, skill_path: Path, content: List[Dict[str, Any]]):
        """Speichere Rohdaten"""
        raw_dir = skill_path / "raw"
        raw_dir.mkdir(exist_ok=True)

        for i, item in enumerate(content):
            # Speichere als JSON
            filename = f"source_{i:03d}.json"
            filepath = raw_dir / filename
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(item, f, indent=2, ensure_ascii=False)

            # Speichere auch als Markdown
            if 'markdown' in item:
                md_filename = f"source_{i:03d}.md"
                md_filepath = raw_dir / md_filename
                md_content = f"# {item.get('title', 'Source')}\n\n"
                md_content += f"Quelle: {item.get('url', item.get('path', 'Unknown'))}\n\n"
                md_content += f"Scraped: {item.get('scraped_at', 'Unknown')}\n\n"
                md_content += "---\n\n"
                md_content += item['markdown']
                md_filepath.write_text(md_content, encoding='utf-8')

    def _log_research(self, skill_name: str, content: List, entities: List, concepts: List):
        """Logge Research"""
        log_path = self.paths.knowledge_base / "log.md"

        log_entry = f"\n## {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {skill_name}\n\n"
        log_entry += f"- Quellen verarbeitet: {len(content)}\n"
        log_entry += f"- Entitäten erstellt: {len(entities)}\n"
        log_entry += f"- Konzepte erstellt: {len(concepts)}\n"

        # Anhängen an Log
        if log_path.exists():
            existing_content = log_path.read_text(encoding='utf-8')
            log_path.write_text(existing_content + log_entry, encoding='utf-8')
        else:
            log_path.write_text("# AVATARZBRAIN - Log\n\n" + log_entry, encoding='utf-8')

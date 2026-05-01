"""
AVATARZBRAIN - LLM-based Knowledge Extraction
Verwendet LLM für intelligente Entitäts- und Konzept-Extraktion
"""

import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from utils import Config, Logger, sanitize_filename, MarkdownFormatter


class EntityExtractor:
    """Extrahiert Entitäten mit LLM-Unterstützung"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger

    def extract_entities(self, content: str, use_llm: bool = False) -> List[Dict[str, Any]]:
        """
        Extrahiere Entitäten aus Content

        Args:
            content: Der zu analysierende Content
            use_llm: Ob LLM verwendet werden soll

        Returns:
            Liste der extrahierten Entitäten
        """
        self.logger.info("Extrahiere Entitäten...")

        if use_llm:
            return self._extract_with_llm(content)
        else:
            return self._extract_with_heuristics(content)

    def _extract_with_heuristics(self, content: str) -> List[Dict[str, Any]]:
        """Extrahiere Entitäten mit Heuristiken"""
        entities = []

        # 1. Definitionen extrahieren
        # Muster: "X ist Y" oder "X bezeichnet Y"
        definition_patterns = [
            r'([A-Z][a-zA-ZäöüßÄÖÜ\s]+)\s+(ist|bezeichnet|umfasst|steht für)\s+([^.]+)\.',
            r'([A-Z][a-zA-ZäöüßÄÖÜ\s]+)\s*:\s*([^.]+)\.'
        ]

        for pattern in definition_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                if len(match) == 3:
                    name, _, definition = match
                elif len(match) == 2:
                    name, definition = match
                else:
                    continue

                entities.append({
                    'name': name.strip(),
                    'type': 'definition',
                    'definition': definition.strip(),
                    'properties': [],
                    'references': [],
                    'sources': []
                })

        # 2. Listen extrahieren
        # Muster: "Kategorien:" gefolgt von Liste
        list_pattern = r'([A-Z][a-zA-ZäöüßÄÖÜ\s]+):\s*\n((?:[-•*]\s+[^\n]+\n)+)'
        matches = re.findall(list_pattern, content)

        for name, items_text in matches:
            items = [item.strip()[2:] for item in items_text.split('\n') if item.strip()]

            entities.append({
                'name': name.strip(),
                'type': 'list',
                'items': items,
                'properties': [],
                'references': [],
                'sources': []
            })

        # 3. Fachbegriffe extrahieren
        # Wörter mit Großbuchstaben am Anfang, die nicht am Satzanfang stehen
        term_pattern = r'\b([A-Z][a-zA-ZäöüßÄÖÜ]{2,})\b'
        terms = re.findall(term_pattern, content)

        # Entferne Duplikate
        unique_terms = list(set(terms))

        for term in unique_terms:
            # Prüfe ob Term bereits als Entität existiert
            if not any(e['name'].lower() == term.lower() for e in entities):
                entities.append({
                    'name': term,
                    'type': 'term',
                    'definition': '',
                    'properties': [],
                    'references': [],
                    'sources': []
                })

        # Deduplizieren nach Name
        seen = set()
        unique_entities = []
        for entity in entities:
            key = entity['name'].lower()
            if key not in seen:
                seen.add(key)
                unique_entities.append(entity)

        self.logger.info(f"{len(unique_entities)} Entitäten extrahiert (Heuristiken)")
        return unique_entities

    def _extract_with_llm(self, content: str) -> List[Dict[str, Any]]:
        """Extrahiere Entitäten mit LLM"""
        self.logger.info("Extrahiere Entitäten mit LLM...")

        # TODO: Implementiere LLM-basierte Extraktion
        # Für jetzt verwenden wir Heuristiken als Fallback
        return self._extract_with_heuristics(content)

    def enhance_entities(self, entities: List[Dict[str, Any]], content: str) -> List[Dict[str, Any]]:
        """
        Vervollständige Entitäten mit zusätzlichen Informationen

        Args:
            entities: Liste der Entitäten
            content: Der ursprüngliche Content

        Returns:
            Liste der vervollständigten Entitäten
        """
        self.logger.info("Vervollständige Entitäten...")

        for entity in entities:
            # Suche nach zusätzlichen Informationen im Content
            entity_name = entity['name']

            # Suche nach Eigenschaften
            properties = self._find_properties(entity_name, content)
            if properties:
                entity['properties'] = properties

            # Suche nach Verweisen
            references = self._find_references(entity_name, content)
            if references:
                entity['references'] = references

        return entities

    def _find_properties(self, entity_name: str, content: str) -> List[str]:
        """Finde Eigenschaften einer Entität"""
        properties = []

        # Suche nach Mustern wie "X hat Y", "X zeichnet sich durch Y aus"
        patterns = [
            rf'{re.escape(entity_name)}\s+(hat|besitzt|verfügt über|zeichnet sich durch)\s+([^.]+)\.',
            rf'{re.escape(entity_name)}\s*:\s*([^.]+)\.'
        ]

        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    prop = match[-1].strip()
                else:
                    prop = match.strip()

                if prop and prop not in properties:
                    properties.append(prop)

        return properties

    def _find_references(self, entity_name: str, content: str) -> List[str]:
        """Finde Verweise auf andere Entitäten"""
        references = []

        # Suche nach Mustern wie "siehe X", "vgl. X", "ähnlich wie X"
        patterns = [
            rf'(siehe|vgl\.|vergleiche|ähnlich wie)\s+([A-Z][a-zA-ZäöüßÄÖÜ\s]+)',
            rf'(bezieht sich auf|beinhaltet|umfasst)\s+([A-Z][a-zA-ZäöüßÄÖÜ\s]+)'
        ]

        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    ref = match[-1].strip()
                else:
                    ref = match.strip()

                if ref and ref not in references and ref.lower() != entity_name.lower():
                    references.append(ref)

        return references


class ConceptExtractor:
    """Extrahiert Konzepte mit LLM-Unterstützung"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger

    def extract_concepts(self, content: str, use_llm: bool = False) -> List[Dict[str, Any]]:
        """
        Extrahiere Konzepte aus Content

        Args:
            content: Der zu analysierende Content
            use_llm: Ob LLM verwendet werden soll

        Returns:
            Liste der extrahierten Konzepte
        """
        self.logger.info("Extrahiere Konzepte...")

        if use_llm:
            return self._extract_with_llm(content)
        else:
            return self._extract_with_heuristics(content)

    def _extract_with_heuristics(self, content: str) -> List[Dict[str, Any]]:
        """Extrahiere Konzepte mit Heuristiken"""
        concepts = []

        # 1. Überschriften als Konzepte
        heading_pattern = r'^(#{1,3})\s+(.+)$'
        matches = re.findall(heading_pattern, content, re.MULTILINE)

        for level, heading in matches:
            concepts.append({
                'name': heading.strip(),
                'type': 'heading',
                'level': len(level),
                'overview': '',
                'key_concepts': [],
                'related_entities': [],
                'research_summary': ''
            })

        # 2. Absätze mit thematischen Wörtern
        thematic_words = [
            'prinzip', 'konzept', 'theorie', 'modell', 'ansatz',
            'strategie', 'methode', 'prozess', 'system', 'framework'
        ]

        for word in thematic_words:
            pattern = rf'\b{word}\b\s+([^.]+)\.'
            matches = re.findall(pattern, content, re.IGNORECASE)

            for match in matches:
                concept_name = f"{word.capitalize()}: {match.strip()}"

                # Prüfe ob bereits vorhanden
                if not any(c['name'].lower() == concept_name.lower() for c in concepts):
                    concepts.append({
                        'name': concept_name,
                        'type': 'thematic',
                        'overview': match.strip(),
                        'key_concepts': [],
                        'related_entities': [],
                        'research_summary': ''
                    })

        # 3. Zusammenfassungen
        summary_patterns = [
            r'(zusammenfassung|fazit|konklusion|resümee)[:\s]*\n([^#]+)',
            r'(summary|conclusion)[:\s]*\n([^#]+)'
        ]

        for pattern in summary_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                summary_text = match[-1].strip()

                if len(summary_text) > 50:  # Nur längere Zusammenfassungen
                    concepts.append({
                        'name': f"Zusammenfassung",
                        'type': 'summary',
                        'overview': summary_text[:200],
                        'key_concepts': [],
                        'related_entities': [],
                        'research_summary': summary_text
                    })

        # Deduplizieren
        seen = set()
        unique_concepts = []
        for concept in concepts:
            key = concept['name'].lower()
            if key not in seen:
                seen.add(key)
                unique_concepts.append(concept)

        self.logger.info(f"{len(unique_concepts)} Konzepte extrahiert (Heuristiken)")
        return unique_concepts

    def _extract_with_llm(self, content: str) -> List[Dict[str, Any]]:
        """Extrahiere Konzepte mit LLM"""
        self.logger.info("Extrahiere Konzepte mit LLM...")

        # TODO: Implementiere LLM-basierte Extraktion
        # Für jetzt verwenden wir Heuristiken als Fallback
        return self._extract_with_heuristics(content)

    def enhance_concepts(self, concepts: List[Dict[str, Any]], content: str) -> List[Dict[str, Any]]:
        """
        Vervollständige Konzepte mit zusätzlichen Informationen

        Args:
            concepts: Liste der Konzepte
            content: Der ursprüngliche Content

        Returns:
            Liste der vervollständigten Konzepte
        """
        self.logger.info("Vervollständige Konzepte...")

        for concept in concepts:
            # Extrahiere Key Concepts
            key_concepts = self._extract_key_concepts(concept['name'], content)
            if key_concepts:
                concept['key_concepts'] = key_concepts

            # Extrahiere Related Entities
            related_entities = self._extract_related_entities(concept['name'], content)
            if related_entities:
                concept['related_entities'] = related_entities

        return concepts

    def _extract_key_concepts(self, concept_name: str, content: str) -> List[str]:
        """Extrahiere Schlüsselkonzepte"""
        key_concepts = []

        # Suche nach Aufzählungen im Kontext des Konzepts
        context = self._find_context(concept_name, content)

        # Extrahiere Listen
        list_pattern = r'[-•*]\s+([^\n]+)'
        matches = re.findall(list_pattern, context)

        for match in matches:
            item = match.strip()
            if item and len(item) > 3:
                key_concepts.append(item)

        return key_concepts[:10]  # Begrenze auf 10

    def _extract_related_entities(self, concept_name: str, content: str) -> List[str]:
        """Extrahiere verwandte Entitäten"""
        related_entities = []

        # Suche nach Verweisen im Kontext
        context = self._find_context(concept_name, content)

        # Extrahiere Großgeschriebene Wörter
        entity_pattern = r'\b([A-Z][a-zA-ZäöüßÄÖÜ]{2,})\b'
        matches = re.findall(entity_pattern, context)

        for match in matches:
            if match.lower() != concept_name.lower():
                related_entities.append(match)

        return list(set(related_entities))[:10]  # Deduplizieren und begrenzen

    def _find_context(self, term: str, content: str, window: int = 500) -> str:
        """Finde Kontext um einen Begriff"""
        # Suche nach Begriff
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        match = pattern.search(content)

        if match:
            start = max(0, match.start() - window)
            end = min(len(content), match.end() + window)
            return content[start:end]

        return ""


class KnowledgeStructurer:
    """Strukturiert Wissen in Entities und Concepts"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.entity_extractor = EntityExtractor(config, logger)
        self.concept_extractor = ConceptExtractor(config, logger)

    def structure_knowledge(self, content: str, use_llm: bool = False) -> Dict[str, Any]:
        """
        Strukturiere Wissen aus Content

        Args:
            content: Der zu strukturierende Content
            use_llm: Ob LLM verwendet werden soll

        Returns:
            Dictionary mit Entities und Concepts
        """
        self.logger.info("Strukturiere Wissen...")

        # Entitäten extrahieren
        entities = self.entity_extractor.extract_entities(content, use_llm)
        entities = self.entity_extractor.enhance_entities(entities, content)

        # Konzepte extrahieren
        concepts = self.concept_extractor.extract_concepts(content, use_llm)
        concepts = self.concept_extractor.enhance_concepts(concepts, content)

        # Zusammenfassung erstellen
        summary = self._create_summary(content, entities, concepts)

        return {
            'entities': entities,
            'concepts': concepts,
            'summary': summary
        }

    def _create_summary(self, content: str, entities: List, concepts: List) -> str:
        """Erstelle Zusammenfassung des Wissens"""
        summary = f"## Zusammenfassung\n\n"
        summary += f"Dieses Dokument enthält:\n\n"
        summary += f"- **{len(entities)} Entitäten**: {', '.join([e['name'] for e in entities[:5]])}{'...' if len(entities) > 5 else ''}\n"
        summary += f"- **{len(concepts)} Konzepte**: {', '.join([c['name'] for c in concepts[:5]])}{'...' if len(concepts) > 5 else ''}\n\n"

        # Kategorien
        entity_types = {}
        for entity in entities:
            etype = entity.get('type', 'unknown')
            entity_types[etype] = entity_types.get(etype, 0) + 1

        if entity_types:
            summary += "### Entitäts-Typen\n\n"
            for etype, count in entity_types.items():
                summary += f"- {etype}: {count}\n"

        return summary

    def create_markdown_files(self, knowledge: Dict[str, Any], output_dir: Path) -> Dict[str, List[Path]]:
        """
        Erstelle Markdown-Dateien aus strukturiertem Wissen

        Args:
            knowledge: Dictionary mit Entities und Concepts
            output_dir: Ausgabeverzeichnis

        Returns:
            Dictionary mit erstellten Dateien
        """
        self.logger.info("Erstelle Markdown-Dateien...")

        created_files = {
            'entities': [],
            'concepts': [],
            'summary': []
        }

        # Entity Pages
        entity_dir = output_dir / "entities"
        entity_dir.mkdir(exist_ok=True)

        for entity in knowledge['entities']:
            md_content = MarkdownFormatter.format_entity(entity['name'], entity)
            filename = sanitize_filename(entity['name'].lower().replace(' ', '_')) + '.md'
            filepath = entity_dir / filename
            filepath.write_text(md_content, encoding='utf-8')
            created_files['entities'].append(filepath)

        # Concept Pages
        concept_dir = output_dir / "concepts"
        concept_dir.mkdir(exist_ok=True)

        for concept in knowledge['concepts']:
            md_content = MarkdownFormatter.format_concept(concept['name'], concept)
            filename = sanitize_filename(concept['name'].lower().replace(' ', '_')) + '.md'
            filepath = concept_dir / filename
            filepath.write_text(md_content, encoding='utf-8')
            created_files['concepts'].append(filepath)

        # Summary
        summary_dir = output_dir / "summaries"
        summary_dir.mkdir(exist_ok=True)

        summary_path = summary_dir / "overview.md"
        summary_path.write_text(knowledge['summary'], encoding='utf-8')
        created_files['summary'].append(summary_path)

        self.logger.info(f"Markdown-Dateien erstellt: {len(created_files['entities'])} Entities, {len(created_files['concepts'])} Concepts")

        return created_files

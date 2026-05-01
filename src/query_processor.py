"""
AVATARZBRAIN - Query Processor
Modul für Query-Verarbeitung und Antwort-Generierung
"""

import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

from utils import Config, Logger, PathManager, Timer
from llm_integration import LLMManager
from enhanced_answer_generator import EnhancedAnswerGenerator, ChatInterface


class QueryAnalyzer:
    """Query-Analyzer"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger

    def analyze(self, query: str) -> Dict[str, Any]:
        """
        Analysiere eine Query

        Args:
            query: Die zu analysierende Query

        Returns:
            Dictionary mit Analyse-Ergebnissen
        """
        self.logger.info(f"Analysiere Query: {query}")

        # Extrahiere Keywords
        keywords = self._extract_keywords(query)

        # Bestimme Skill
        skill = self._determine_skill(keywords)

        # Bestimme Query-Typ
        query_type = self._determine_query_type(query)

        # Extrahiere Entitäten
        entities = self._extract_entities(query)

        result = {
            'query': query,
            'keywords': keywords,
            'skill': skill,
            'type': query_type,
            'entities': entities,
            'analyzed_at': datetime.now().isoformat()
        }

        self.logger.info(f"Query-Analyse: {result}")
        return result

    def _extract_keywords(self, query: str) -> List[str]:
        """Extrahiere Keywords aus Query"""
        # Entferne Stoppwörter
        stop_words = {
            'der', 'die', 'das', 'ein', 'eine', 'einer', 'einen', 'dem', 'den',
            'ist', 'sind', 'war', 'waren', 'werden', 'wurde', 'worden',
            'haben', 'hat', 'habe', 'hatte', 'hatten',
            'sein', 'mein', 'dein', 'sein', 'ihr', 'unser',
            'was', 'wie', 'wo', 'wann', 'warum', 'wer',
            'für', 'von', 'mit', 'zu', 'auf', 'in', 'an', 'über',
            'nicht', 'kein', 'keine', 'nichts',
            'und', 'oder', 'aber', 'denn', 'weil'
        }

        # Tokenisiere
        words = re.findall(r'\b\w+\b', query.lower())

        # Entferne Stoppwörter
        keywords = [word for word in words if word not in stop_words and len(word) > 2]

        return keywords

    def _determine_skill(self, keywords: List[str]) -> Optional[str]:
        """Bestimme den passenden Skill basierend auf Keywords"""
        # Skill-spezifische Keywords
        skill_keywords = {
            'medizin': ['krankheit', 'symptom', 'behandlung', 'diagnose', 'medikament',
                       'patient', 'therapie', 'gesundheit', 'körper', 'organ'],
            'programmierung': ['code', 'programm', 'funktion', 'variable', 'klasse',
                             'algorithmus', 'python', 'java', 'javascript', 'funktion'],
            'recht': ['gesetz', 'vertrag', 'recht', 'gericht', 'urteil', 'anwalt',
                    'paragraf', 'gesetzgebung', 'klage'],
            'bildung': ['schule', 'unterricht', 'lehrer', 'schüler', 'bildung',
                      'lernen', 'studium', 'prüfung', 'lehrplan'],
            'business': ['unternehmen', 'kunde', 'markt', 'verkauf', 'produkt',
                       'marketing', 'strategie', 'geschäft', 'umsatz']
        }

        # Zähle Treffer pro Skill
        skill_scores = {}
        for skill, skill_keys in skill_keywords.items():
            score = sum(1 for keyword in keywords if keyword in skill_keys)
            if score > 0:
                skill_scores[skill] = score

        # Rückgabe des Skills mit höchstem Score
        if skill_scores:
            return max(skill_scores.items(), key=lambda x: x[1])[0]

        return None

    def _determine_query_type(self, query: str) -> str:
        """Bestimme den Query-Typ"""
        query_lower = query.lower()

        # Frage-Typen
        if any(word in query_lower for word in ['was', 'wie', 'warum', 'wann', 'wo', 'wer']):
            return 'question'
        elif any(word in query_lower for word in ['erkläre', 'beschreibe', 'definiere']):
            return 'explanation'
        elif any(word in query_lower for word in ['liste', 'aufzählung', 'nenne']):
            return 'list'
        elif any(word in query_lower for word in ['vergleich', 'unterschied']):
            return 'comparison'
        else:
            return 'general'

    def _extract_entities(self, query: str) -> List[str]:
        """Extrahiere Entitäten aus Query"""
        # Einfache Heuristik: Wörter mit Großbuchstaben am Anfang
        entities = re.findall(r'\b[A-Z][a-zA-Z]+\b', query)
        return entities


class FileSearcher:
    """File Searcher"""

    def __init__(self, config: Config, logger: Logger, path_manager: PathManager):
        self.config = config
        self.logger = logger
        self.paths = path_manager
        self.max_results = config.get('query.search.max_results', 10)
        self.min_relevance = config.get('query.search.min_relevance', 0.5)

    def search(self, skill: Optional[str], keywords: List[str]) -> List[Path]:
        """
        Suche nach relevanten Dateien

        Args:
            skill: Optionaler Skill-Name
            keywords: Liste der Keywords

        Returns:
            Liste der relevanten Dateien
        """
        self.logger.info(f"Suche Dateien: skill={skill}, keywords={keywords}")

        if not keywords:
            return []

        # Bestimme Suchverzeichnis
        if skill:
            search_dir = self.paths.get_skill_path(skill)
        else:
            search_dir = self.paths.knowledge_base

        if not search_dir.exists():
            self.logger.warning(f"Suchverzeichnis existiert nicht: {search_dir}")
            return []

        # Suche nach Markdown-Dateien
        relevant_files = self._search_markdown_files(search_dir, keywords)

        self.logger.info(f"{len(relevant_files)} relevante Dateien gefunden")
        return relevant_files

    def _search_markdown_files(self, search_dir: Path, keywords: List[str]) -> List[Path]:
        """Suche nach Markdown-Dateien mit Keywords"""
        relevant_files = []
        file_scores = {}

        # Durchsuche alle Markdown-Dateien
        for md_file in search_dir.rglob("*.md"):
            # Überspringe Index-Dateien
            if md_file.name in ['index.md', 'log.md']:
                continue

            # Lese Datei
            try:
                content = md_file.read_text(encoding='utf-8').lower()

                # Berechne Relevanz-Score
                score = self._calculate_relevance(content, keywords)

                if score >= self.min_relevance:
                    file_scores[md_file] = score

            except Exception as e:
                self.logger.warning(f"Fehler beim Lesen von {md_file}: {e}")

        # Sortiere nach Score und nimm Top N
        sorted_files = sorted(file_scores.items(), key=lambda x: x[1], reverse=True)
        relevant_files = [file for file, score in sorted_files[:self.max_results]]

        return relevant_files

    def _calculate_relevance(self, content: str, keywords: List[str]) -> float:
        """Berechne Relevanz-Score"""
        if not keywords:
            return 0.0

        # Zähle Keyword-Treffer
        hits = sum(1 for keyword in keywords if keyword in content)

        # Normalisiere Score
        score = hits / len(keywords)

        return score


class ContextExtractor:
    """Context Extractor"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger

    def extract(self, files: List[Path], keywords: List[str]) -> List[Dict[str, Any]]:
        """
        Extrahiere relevanten Kontext aus Dateien

        Args:
            files: Liste der Dateien
            keywords: Liste der Keywords

        Returns:
            Liste der extrahierten Kontexte
        """
        self.logger.info(f"Extrahiere Kontext aus {len(files)} Dateien")

        contexts = []

        for file in files:
            try:
                content = file.read_text(encoding='utf-8')

                # Extrahiere relevante Abschnitte
                relevant_sections = self._extract_relevant_sections(content, keywords)

                if relevant_sections:
                    contexts.append({
                        'file': str(file.relative_to(self.paths.knowledge_base)),
                        'title': self._extract_title(content),
                        'content': relevant_sections
                    })

            except Exception as e:
                self.logger.warning(f"Fehler beim Extrahieren aus {file}: {e}")

        self.logger.info(f"{len(contexts)} Kontexte extrahiert")
        return contexts

    def _extract_relevant_sections(self, content: str, keywords: List[str]) -> str:
        """Extrahiere relevante Abschnitte aus Content"""
        if not keywords:
            return content

        # Teile Content in Abschnitte
        sections = re.split(r'\n#{1,3}\s+', content)

        # Filtere relevante Abschnitte
        relevant_sections = []
        for section in sections:
            # Prüfe ob Keywords enthalten
            if any(keyword.lower() in section.lower() for keyword in keywords):
                relevant_sections.append(section)

        # Wenn keine relevanten Abschnitte gefunden, gib gesamten Content zurück
        if not relevant_sections:
            return content

        # Füge relevante Abschnitte zusammen
        return '\n\n'.join(relevant_sections)

    def _extract_title(self, content: str) -> str:
        """Extrahiere Titel aus Content"""
        # Erste Überschrift
        match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if match:
            return match.group(1).strip()

        # Erste Zeile
        first_line = content.split('\n')[0].strip()
        if first_line:
            return first_line

        return "Unbekannt"


class AnswerGenerator:
    """Answer Generator"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.max_tokens = config.get('query.llm.max_tokens', 500)
        self.temperature = config.get('query.llm.temperature', 0.3)
        self.top_p = config.get('query.llm.top_p', 0.9)

    def generate(self, query: str, context: List[Dict[str, Any]]) -> str:
        """
        Generiere Antwort basierend auf Query und Kontext

        Args:
            query: Die ursprüngliche Query
            context: Liste der Kontexte

        Returns:
            Die generierte Antwort
        """
        self.logger.info("Generiere Antwort...")

        if not context:
            return "Kein relevanter Kontext gefunden."

        # Formatiere Kontext
        formatted_context = self._format_context(context)

        # Erstelle Prompt
        prompt = self._create_prompt(query, formatted_context)

        # Generiere Antwort (TODO: Mit echtem LLM)
        answer = self._generate_answer_mock(prompt)

        self.logger.info("Antwort generiert")
        return answer

    def _format_context(self, context: List[Dict[str, Any]]) -> str:
        """Formatiere Kontext"""
        formatted = []

        for ctx in context:
            formatted.append(f"### {ctx['title']}\n")
            formatted.append(ctx['content'])
            formatted.append(f"\n*Quelle: {ctx['file']}*\n")

        return '\n\n'.join(formatted)

    def _create_prompt(self, query: str, context: str) -> str:
        """Erstelle Prompt"""
        prompt = f"""Basierend auf folgendem Wissen, beantworte die Frage präzise und strukturiert:

Frage: {query}

Wissen:
{context}

Antwort:"""

        return prompt

    def _generate_answer_mock(self, prompt: str) -> str:
        """Generiere Antwort (Mock-Implementierung)"""
        # In einer vollständigen Implementierung würde hier ein echtes LLM verwendet
        # Für jetzt geben wir eine einfache Antwort zurück

        answer = """Basierend auf den verfügbaren Informationen:

**Hauptpunkte:**
- Die relevanten Informationen wurden aus den Wissensquellen extrahiert
- Die Antwort basiert auf den gefundenen Kontexten
- Weitere Details können in den verlinkten Quellen gefunden werden

**Hinweis:**
Dies ist eine Mock-Antwort. In der vollständigen Implementierung würde ein echtes LLM verwendet, um eine detaillierte Antwort zu generieren.

*Diese Antwort wurde von AVATARZBRAIN generiert.*"""

        return answer


class QueryProcessor:
    """Query Processor - Hauptklasse"""

    def __init__(self, config: Config, logger: Logger, path_manager: PathManager, llm_manager: LLMManager = None):
        self.config = config
        self.logger = logger
        self.paths = path_manager
        self.llm_manager = llm_manager

        # Initialisiere Komponenten
        self.analyzer = QueryAnalyzer(config, logger)
        self.searcher = FileSearcher(config, logger, path_manager)
        self.extractor = ContextExtractor(config, logger)

        # Initialisiere Answer Generator
        if llm_manager:
            self.answer_generator = EnhancedAnswerGenerator(config, logger, llm_manager)
            self.chat_interface = ChatInterface(config, logger, llm_manager)
        else:
            self.answer_generator = None
            self.chat_interface = None

    def process(self, query: str, skill: Optional[str] = None) -> Dict[str, Any]:
        """
        Verarbeite eine Query

        Args:
            query: Die zu verarbeitende Query
            skill: Optionaler Skill-Name

        Returns:
            Dictionary mit Ergebnis
        """
        self.logger.info(f"Verarbeite Query: {query}")

        with Timer() as timer:
            # 1. Query analysieren
            analysis = self.analyzer.analyze(query)

            # 2. Skill bestimmen (falls nicht angegeben)
            if not skill:
                skill = analysis['skill']

            # 3. Relevante Dateien suchen
            files = self.searcher.search(skill, analysis['keywords'])

            if not files:
                return {
                    'success': False,
                    'message': 'Keine relevanten Dateien gefunden',
                    'query': query,
                    'skill': skill
                }

            # 4. Kontext extrahieren
            context = self.extractor.extract(files, analysis['keywords'])

            if not context:
                return {
                    'success': False,
                    'message': 'Kein relevanter Kontext gefunden',
                    'query': query,
                    'skill': skill
                }

            # 5. Antwort generieren
            if self.answer_generator:
                answer = self.answer_generator.generate(query, context, skill)
                used_llm = True
            else:
                # Fallback ohne LLM
                answer = self._generate_fallback_answer(query, context)
                used_llm = False

        result = {
            'success': True,
            'query': query,
            'skill': skill,
            'answer': answer,
            'analysis': analysis,
            'files_used': [str(f) for f in files],
            'contexts_used': len(context),
            'used_llm': used_llm,
            'duration': timer.elapsed()
        }

        self.logger.info(f"Query verarbeitet: {result}")
        return result

    def chat(self, message: str, skill: Optional[str] = None) -> Dict[str, Any]:
        """
        Chat-Interface

        Args:
            message: Nachricht des Benutzers
            skill: Optionaler Skill-Name

        Returns:
            Dictionary mit Ergebnis
        """
        self.logger.info(f"Chat-Nachricht: {message}")

        if not self.chat_interface:
            return {
                'success': False,
                'message': 'Chat-Interface nicht verfügbar (LLM nicht geladen)',
                'query': message
            }

        with Timer() as timer:
            # Suche nach Kontext
            analysis = self.analyzer.analyze(message)
            if not skill:
                skill = analysis['skill']

            files = self.searcher.search(skill, analysis['keywords'])
            context = self.extractor.extract(files, analysis['keywords']) if files else None

            # Chat
            answer = self.chat_interface.chat(message, context, skill)

        result = {
            'success': True,
            'query': message,
            'skill': skill,
            'answer': answer,
            'files_used': [str(f) for f in files] if files else [],
            'contexts_used': len(context) if context else 0,
            'used_llm': True,
            'duration': timer.elapsed()
        }

        return result

    def _generate_fallback_answer(self, query: str, context: List[Dict[str, Any]]) -> str:
        """Generiere Fallback-Antwort ohne LLM"""
        answer = f"Basierend auf den verfügbaren Quellen:\n\n"

        for ctx in context[:3]:  # Max 3 Quellen
            answer += f"**Aus {ctx['title']}**:\n"
            answer += f"{ctx['content'][:200]}...\n\n"

        answer += "*Hinweis: LLM nicht geladen, dies ist eine einfache Zusammenfassung.*"

        return answer

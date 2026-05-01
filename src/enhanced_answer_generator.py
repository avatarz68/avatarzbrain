"""
AVATARZBRAIN - Enhanced Answer Generator
Verwendet echtes LLM für Antwort-Generierung
"""

import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from utils import Config, Logger
from llm_integration import LLMManager


class EnhancedAnswerGenerator:
    """Verbesserter Answer Generator mit LLM"""

    def __init__(self, config: Config, logger: Logger, llm_manager: LLMManager):
        self.config = config
        self.logger = logger
        self.llm_manager = llm_manager

        # Konfiguration
        self.max_tokens = config.get('query.llm.max_tokens', 500)
        self.temperature = config.get('query.llm.temperature', 0.3)
        self.top_p = config.get('query.llm.top_p', 0.9)

    def generate(self, query: str, context: List[Dict[str, Any]], skill: str = None) -> str:
        """
        Generiere Antwort basierend auf Query und Kontext

        Args:
            query: Die ursprüngliche Query
            context: Liste der Kontexte
            skill: Optionaler Skill-Name

        Returns:
            Die generierte Antwort
        """
        self.logger.info("Generiere Antwort mit LLM...")

        if not context:
            return "Kein relevanter Kontext gefunden. Bitte stellen Sie eine spezifischere Frage."

        # Prüfe ob LLM verfügbar
        if not self.llm_manager.text_llm.is_loaded():
            self.logger.warning("LLM nicht geladen, verwende Fallback")
            return self._generate_fallback(query, context)

        # Formatiere Kontext
        formatted_context = self._format_context(context, skill)

        # Erstelle Prompt
        prompt = self._create_prompt(query, formatted_context, skill)

        # Generiere Antwort mit LLM
        try:
            answer = self.llm_manager.generate_text(
                prompt,
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )

            # Bereinige Antwort
            answer = self._clean_answer(answer)

            self.logger.info("Antwort erfolgreich generiert")
            return answer

        except Exception as e:
            self.logger.error(f"Fehler bei LLM-Generierung: {e}")
            return self._generate_fallback(query, context)

    def _format_context(self, context: List[Dict[str, Any]], skill: str = None) -> str:
        """Formatiere Kontext für LLM"""
        formatted = []

        # Skill-Information
        if skill:
            formatted.append(f"**Skill:** {skill}\n")

        # Kontext-Quellen
        formatted.append("**Verfügbare Quellen:**\n")

        for i, ctx in enumerate(context, 1):
            formatted.append(f"\n### Quelle {i}: {ctx['title']}\n")
            formatted.append(f"Datei: {ctx['file']}\n")
            formatted.append(f"\n{ctx['content']}\n")

        return '\n'.join(formatted)

    def _create_prompt(self, query: str, context: str, skill: str = None) -> str:
        """Erstelle Prompt für LLM"""
        prompt = f"""Du bist ein hilfreicher Assistent für AVATARZBRAIN, ein lokales Wissenssystem.

Deine Aufgabe ist es, Fragen präzise und strukturiert basierend auf dem verfügbaren Wissen zu beantworten.

**Frage:**
{query}

**Verfügbares Wissen:**
{context}

**Anweisungen:**
1. Beantworte die Frage nur basierend auf dem verfügbaren Wissen
2. Wenn das Wissen nicht ausreicht, sage dies deutlich
3. Strukturiere deine Antwort klar und übersichtlich
4. Verwende Aufzählungszeichen für Listen
5. Zitiere die Quellen wenn möglich
6. Sei präzise und auf den Punkt
7. Antworte auf Deutsch

**Antwort:"""

        return prompt

    def _clean_answer(self, answer: str) -> str:
        """Bereinige generierte Antwort"""
        # Entferne überflüssige Leerzeilen
        answer = re.sub(r'\n{3,}', '\n\n', answer)

        # Entferne Leerzeichen am Anfang/Ende
        answer = answer.strip()

        return answer

    def _generate_fallback(self, query: str, context: List[Dict[str, Any]]) -> str:
        """Generiere Antwort ohne LLM (Fallback)"""
        self.logger.info("Verwende Fallback-Antwort")

        # Extrahiere relevante Informationen
        relevant_info = []

        for ctx in context:
            # Extrahiere Sätze die Keywords enthalten
            keywords = self._extract_keywords(query)
            sentences = self._extract_relevant_sentences(ctx['content'], keywords)

            if sentences:
                relevant_info.append({
                    'source': ctx['title'],
                    'file': ctx['file'],
                    'sentences': sentences
                })

        # Erstelle Antwort
        if not relevant_info:
            return "Leider konnte ich keine relevanten Informationen finden. Bitte versuchen Sie eine andere Formulierung."

        answer = f"Basierend auf den verfügbaren Quellen:\n\n"

        for info in relevant_info:
            answer += f"**Aus {info['source']}** ({info['file']}):\n"
            for sentence in info['sentences'][:3]:  # Max 3 Sätze pro Quelle
                answer += f"- {sentence}\n"
            answer += "\n"

        answer += "\n*Hinweis: Dies ist eine automatisch generierte Antwort ohne LLM-Unterstützung.*"

        return answer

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

    def _extract_relevant_sentences(self, content: str, keywords: List[str]) -> List[str]:
        """Extrahiere relevante Sätze"""
        if not keywords:
            return []

        # Teile in Sätze
        sentences = re.split(r'[.!?]+', content)

        # Filtere relevante Sätze
        relevant = []
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 10:  # Zu kurz
                continue

            # Prüfe ob Keywords enthalten
            sentence_lower = sentence.lower()
            if any(keyword in sentence_lower for keyword in keywords):
                relevant.append(sentence)

        return relevant


class ChatInterface:
    """Chat-Interface für AVATARZBRAIN"""

    def __init__(self, config: Config, logger: Logger, llm_manager: LLMManager):
        self.config = config
        self.logger = logger
        self.llm_manager = llm_manager
        self.answer_generator = EnhancedAnswerGenerator(config, logger, llm_manager)

        # Chat-Historie
        self.conversation_history = []

    def chat(self, user_message: str, context: List[Dict[str, Any]] = None, skill: str = None) -> str:
        """
        Chat-Interface

        Args:
            user_message: Nachricht des Benutzers
            context: Optionaler Kontext
            skill: Optionaler Skill

        Returns:
            Antwort des Assistenten
        """
        self.logger.info(f"Chat-Nachricht: {user_message[:50]}...")

        # Füge zur Historie hinzu
        self.conversation_history.append({
            'role': 'user',
            'content': user_message
        })

        # Generiere Antwort
        if context:
            # Mit Kontext (RAG)
            answer = self.answer_generator.generate(user_message, context, skill)
        else:
            # Ohne Kontext (reine Konversation)
            if self.llm_manager.text_llm.is_loaded():
                answer = self.llm_manager.chat(self.conversation_history)
            else:
                answer = "LLM nicht geladen. Bitte laden Sie das Modell zuerst."

        # Füge Antwort zur Historie hinzu
        self.conversation_history.append({
            'role': 'assistant',
            'content': answer
        })

        return answer

    def clear_history(self):
        """Lösche Chat-Historie"""
        self.conversation_history = []
        self.logger.info("Chat-Historie gelöscht")

    def get_history(self) -> List[Dict[str, str]]:
        """Hole Chat-Historie"""
        return self.conversation_history.copy()

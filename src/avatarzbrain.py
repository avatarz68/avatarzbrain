"""
AVATARZBRAIN - Main Module
Lokales Second Brain mit 1B Multimodalem LLM

Dies ist das Hauptmodul von AVATARZBRAIN, das alle Komponenten integriert.
"""

import sys
from pathlib import Path

# Füge src zum Pfad hinzu
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import Config, Logger, PathManager, Timer
from llm_integration import LLMManager
from vision_integration import VisionManager, VisionFallback
from audio_integration import AudioManager, AudioFallback, MultimodalProcessor
from research_pipeline import DeepResearchPipeline
from query_processor import QueryProcessor


class AVATARZBRAIN:
    """
    AVATARZBRAIN - Lokales Second Brain

    Ein System zur Erstellung und Nutzung eines lokalen Wissensspeichers
    mit einem 1B Parameter multimodalen LLM als Basis.
    """

    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialisiere AVATARZBRAIN

        Args:
            config_path: Pfad zur Konfigurationsdatei
        """
        # Lade Konfiguration
        self.config = Config(config_path)

        # Initialisiere Logger
        self.logger = Logger(self.config)

        # Initialisiere Pfad-Manager
        self.paths = PathManager(self.config)

        # Komponenten (werden später initialisiert)
        self.llm_manager = None
        self.vision_manager = None
        self.audio_manager = None
        self.multimodal_processor = None
        self.research_pipeline = None
        self.query_processor = None

        self.logger.info("AVATARZBRAIN initialisiert")

    def initialize_models(self):
        """Initialisiere alle Modelle"""
        self.logger.info("Initialisiere Modelle...")

        # LLM Manager
        self.llm_manager = LLMManager(self.config, self.logger)

        # Lade LLM Modelle
        load_results = self.llm_manager.load_all_models()

        self.logger.info(f"LLM Modelle geladen: {load_results}")

        # Vision Manager
        self.vision_manager = VisionManager(self.config, self.logger)
        vision_loaded = self.vision_manager.load_model()

        self.logger.info(f"Vision-Modell geladen: {vision_loaded}")

        # Audio Manager
        self.audio_manager = AudioManager(self.config, self.logger)
        audio_loaded = self.audio_manager.load_model()

        self.logger.info(f"Audio-Modell geladen: {audio_loaded}")

        # Multimodal Processor
        self.multimodal_processor = MultimodalProcessor(self.config, self.logger)
        multimodal_results = self.multimodal_processor.load_models()

        self.logger.info(f"Multimodale Modelle geladen: {multimodal_results}")

        # Initialisiere Research Pipeline
        self.research_pipeline = DeepResearchPipeline(
            self.config,
            self.logger,
            self.paths
        )

        # Initialisiere Query Processor
        self.query_processor = QueryProcessor(
            self.config,
            self.logger,
            self.paths,
            self.llm_manager
        )

        self.logger.info("Modelle initialisiert")

    def _init_text_model(self):
        """Initialisiere Text-Modell"""
        self.logger.info("Initialisiere Text-Modell...")
        # TODO: Implementiere Text-Modell-Initialisierung
        pass

    def _init_vision_model(self):
        """Initialisiere Vision-Modell"""
        self.logger.info("Initialisiere Vision-Modell...")
        # TODO: Implementiere Vision-Modell-Initialisierung
        pass

    def _init_audio_models(self):
        """Initialisiere Audio-Modelle"""
        self.logger.info("Initialisiere Audio-Modelle...")
        # TODO: Implementiere Audio-Modell-Initialisierung
        pass

    def create_skill(self, skill_name: str, research_config: dict = None):
        """
        Erstelle einen neuen Skill

        Args:
            skill_name: Name des Skills
            research_config: Konfiguration für Deep Research
        """
        self.logger.info(f"Erstelle Skill: {skill_name}")

        # Erstelle Verzeichnisstruktur
        skill_path = self.paths.get_skill_path(skill_name)
        (skill_path / "entities").mkdir(exist_ok=True)
        (skill_path / "concepts").mkdir(exist_ok=True)
        (skill_path / "summaries").mkdir(exist_ok=True)

        # Erstelle Index-Datei
        index_path = skill_path / "index.md"
        from datetime import datetime
        index_content = f"# {skill_name}\n\n"
        index_content += f"Erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        index_content += "## Entities\n\n"
        index_content += "## Concepts\n\n"
        index_content += "## Summaries\n\n"
        index_path.write_text(index_content, encoding='utf-8')

        self.logger.info(f"Skill '{skill_name}' erstellt")

    def query(self, query: str, skill: str = None) -> str:
        """
        Verarbeite eine Query

        Args:
            query: Die Frage oder Anfrage
            skill: Optionaler Skill-Name

        Returns:
            Die generierte Antwort
        """
        self.logger.info(f"Query: {query}")

        if skill:
            self.logger.info(f"Skill: {skill}")

        # Prüfe ob Query Processor verfügbar
        if not self.query_processor:
            return "Query Processor nicht initialisiert. Bitte rufen Sie initialize_models() auf."

        # Verarbeite Query
        result = self.query_processor.process(query, skill)

        if result['success']:
            return result['answer']
        else:
            return f"Fehler: {result['message']}"

    def analyze_image(self, image_path: str, query: str) -> str:
        """
        Analysiere ein Bild

        Args:
            image_path: Pfad zum Bild
            query: Die Frage zum Bild

        Returns:
            Die generierte Antwort
        """
        self.logger.info(f"Bild-Analyse: {image_path}")
        self.logger.info(f"Query: {query}")

        # Prüfe ob Vision Manager verfügbar
        if not self.vision_manager:
            # Fallback
            fallback = VisionFallback(self.logger)
            result = fallback.analyze_image(image_path, query)
            if result['success']:
                return result['analysis']
            else:
                return f"Fehler: {result['message']}"

        # Analysiere Bild
        result = self.vision_manager.analyze_image(image_path, query)

        if result['success']:
            return result['analysis']
        else:
            return f"Fehler: {result['message']}"

    def speech_to_text(self, audio_path: str) -> str:
        """
        Konvertiere Sprache zu Text

        Args:
            audio_path: Pfad zur Audio-Datei

        Returns:
            Der transkribierte Text
        """
        self.logger.info(f"Speech-to-Text: {audio_path}")

        # Prüfe ob Audio Manager verfügbar
        if not self.audio_manager:
            # Fallback
            fallback = AudioFallback(self.logger)
            result = fallback.transcribe_audio(audio_path)
            if result['success']:
                return result['transcription']
            else:
                return f"Fehler: {result['message']}"

        # Transkribiere Audio
        result = self.audio_manager.transcribe_audio(audio_path)

        if result['success']:
            return result['transcription']
        else:
            return f"Fehler: {result['message']}"

    def text_to_speech(self, text: str, output_path: str) -> None:
        """
        Konvertiere Text zu Sprache

        Args:
            text: Der zu sprechende Text
            output_path: Pfad für die Ausgabe-Datei
        """
        self.logger.info(f"Text-to-Speech: {output_path}")

        # TODO: Implementiere Text-to-Speech
        pass

    def status(self) -> dict:
        """
        Hole den Status von AVATARZBRAIN

        Returns:
            Status-Informationen
        """
        status = {
            "name": self.config.get('project.name'),
            "version": self.config.get('project.version'),
            "models_loaded": {},
            "skills": self._list_skills(),
            "paths": {
                "knowledge_base": str(self.paths.knowledge_base),
                "models": str(self.paths.models),
                "data": str(self.paths.data)
            }
        }

        # LLM Status
        if self.llm_manager:
            llm_status = self.llm_manager.get_status()
            status['models_loaded']['text'] = llm_status['text']['loaded']
            status['models_loaded']['vision'] = llm_status['vision']['loaded']
        else:
            status['models_loaded']['text'] = False
            status['models_loaded']['vision'] = False

        # Vision Status
        if self.vision_manager:
            vision_status = self.vision_manager.get_status()
            status['models_loaded']['vision_llm'] = vision_status['loaded']
        else:
            status['models_loaded']['vision_llm'] = False

        # Audio Status
        if self.audio_manager:
            audio_status = self.audio_manager.get_status()
            status['models_loaded']['audio'] = audio_status['loaded']
        else:
            status['models_loaded']['audio'] = False

        # Query Processor Status
        status['query_processor_available'] = self.query_processor is not None
        status['research_pipeline_available'] = self.research_pipeline is not None
        status['multimodal_processor_available'] = self.multimodal_processor is not None

        return status

    def _list_skills(self) -> list:
        """Liste alle Skills auf"""
        if not self.paths.skills.exists():
            return []
        return [d.name for d in self.paths.skills.iterdir() if d.is_dir()]

    def __repr__(self) -> str:
        """String-Repräsentation"""
        return f"AVATARZBRAIN(name={self.config.get('project.name')}, version={self.config.get('project.version')})"


def main():
    """Main-Funktion für CLI-Nutzung"""
    import argparse

    parser = argparse.ArgumentParser(description="AVATARZBRAIN - Lokales Second Brain")
    parser.add_argument("--config", default="config.yaml", help="Pfad zur Konfigurationsdatei")
    parser.add_argument("--init", action="store_true", help="Initialisiere AVATARZBRAIN")
    parser.add_argument("--status", action="store_true", help="Zeige Status an")
    parser.add_argument("--query", type=str, help="Stelle eine Query")
    parser.add_argument("--skill", type=str, help="Skill für die Query")
    parser.add_argument("--create-skill", type=str, help="Erstelle einen neuen Skill")

    args = parser.parse_args()

    # Initialisiere AVATARZBRAIN
    avatar = AVATARZBRAIN(args.config)

    if args.init:
        avatar.initialize_models()
        print("AVATARZBRAIN initialisiert!")
    elif args.status:
        status = avatar.status()
        print("=== AVATARZBRAIN Status ===")
        print(f"Name: {status['name']}")
        print(f"Version: {status['version']}")
        print(f"\nModelle geladen:")
        for model, loaded in status['models_loaded'].items():
            print(f"  {model}: {'✓' if loaded else '✗'}")
        print(f"\nSkills: {', '.join(status['skills']) if status['skills'] else 'Keine'}")
        print(f"\nPfade:")
        for name, path in status['paths'].items():
            print(f"  {name}: {path}")
    elif args.query:
        answer = avatar.query(args.query, args.skill)
        print(f"\nAntwort:\n{answer}")
    elif args.create_skill:
        avatar.create_skill(args.create_skill)
        print(f"Skill '{args.create_skill}' erstellt!")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

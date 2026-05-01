"""
AVATARZBRAIN - Utility Functions
Hilfsfunktionen für das gesamte Projekt
"""

import os
import yaml
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
import json


class Config:
    """Konfigurations-Manager"""

    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """Lade Konfiguration aus YAML-Datei"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logging.error(f"Konfigurationsdatei nicht gefunden: {self.config_path}")
            raise
        except yaml.YAMLError as e:
            logging.error(f"Fehler beim Laden der Konfiguration: {e}")
            raise

    def get(self, key: str, default: Any = None) -> Any:
        """Hole Konfigurationswert"""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """Setze Konfigurationswert"""
        keys = key.split('.')
        config = self.config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value

    def save(self) -> None:
        """Speichere Konfiguration"""
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.config, f, default_flow_style=False)


class Logger:
    """Logging-Manager"""

    def __init__(self, config: Config):
        self.config = config
        self._setup_logging()

    def _setup_logging(self):
        """Richte Logging ein"""
        log_level = self.config.get('logging.level', 'INFO')
        log_file = self.config.get('logging.file', 'logs/avatarzbrain.log')
        console = self.config.get('logging.console', True)

        # Erstelle Log-Verzeichnis
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)

        # Logging-Format
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        date_format = '%Y-%m-%d %H:%M:%S'

        # Konfiguriere Logging
        logging.basicConfig(
            level=getattr(logging, log_level),
            format=log_format,
            datefmt=date_format
        )

        # File Handler
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(logging.Formatter(log_format, date_format))
        logging.getLogger().addHandler(file_handler)

        # Console Handler
        if console:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(logging.Formatter(log_format, date_format))
            logging.getLogger().addHandler(console_handler)

        self.logger = logging.getLogger('AVATARZBRAIN')

    def info(self, message: str):
        """Log Info"""
        self.logger.info(message)

    def warning(self, message: str):
        """Log Warning"""
        self.logger.warning(message)

    def error(self, message: str):
        """Log Error"""
        self.logger.error(message)

    def debug(self, message: str):
        """Log Debug"""
        self.logger.debug(message)


class PathManager:
    """Pfad-Manager"""

    def __init__(self, config: Config):
        self.config = config
        self.root = Path(config.get('paths.root', '.'))
        self._setup_paths()

    def _setup_paths(self):
        """Richte Pfade ein"""
        self.src = self.root / self.config.get('paths.src', 'src')
        self.models = self.root / self.config.get('paths.models', 'models')
        self.data = self.root / self.config.get('paths.data', 'data')
        self.knowledge_base = self.root / self.config.get('paths.knowledge_base', 'knowledge_base')
        self.logs = self.root / self.config.get('paths.logs', 'logs')

        # Unterverzeichnisse
        self.data_raw = self.data / 'raw'
        self.data_processed = self.data / 'processed'
        self.skills = self.knowledge_base / 'skills'
        self.shared = self.knowledge_base / 'shared'

        # Erstelle Verzeichnisse
        self._create_directories()

    def _create_directories(self):
        """Erstelle alle Verzeichnisse"""
        directories = [
            self.src, self.models, self.data, self.knowledge_base, self.logs,
            self.data_raw, self.data_processed, self.skills, self.shared
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def get_skill_path(self, skill_name: str) -> Path:
        """Hole Pfad für einen Skill"""
        skill_path = self.skills / skill_name
        skill_path.mkdir(parents=True, exist_ok=True)
        return skill_path

    def get_model_path(self, model_name: str) -> Path:
        """Hole Pfad für ein Modell"""
        return self.models / model_name


class Timer:
    """Timer für Performance-Messung"""

    def __init__(self):
        self.start_time = None
        self.end_time = None

    def start(self):
        """Starte Timer"""
        self.start_time = datetime.now()

    def stop(self):
        """Stoppe Timer"""
        self.end_time = datetime.now()

    def elapsed(self) -> float:
        """Berechne verstrichene Zeit in Sekunden"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0

    def __enter__(self):
        """Context Manager Entry"""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context Manager Exit"""
        self.stop()


class MarkdownFormatter:
    """Markdown Formatierung"""

    @staticmethod
    def format_entity(name: str, content: Dict[str, Any]) -> str:
        """Formatiere Entity als Markdown"""
        md = f"# {name}\n\n"

        # Definition
        if 'definition' in content:
            md += f"## Definition\n{content['definition']}\n\n"

        # Typen/Kategorien
        if 'types' in content:
            md += "## Typen\n"
            for t in content['types']:
                md += f"- **{t['name']}**: {t['description']}\n"
            md += "\n"

        # Eigenschaften
        if 'properties' in content:
            md += "## Eigenschaften\n"
            for prop in content['properties']:
                md += f"- {prop}\n"
            md += "\n"

        # Verweise
        if 'references' in content:
            md += "## Verweise\n"
            for ref in content['references']:
                md += f"- [[{ref}]]\n"
            md += "\n"

        # Quellen
        if 'sources' in content:
            md += "## Quellen\n"
            for source in content['sources']:
                md += f"- [{source['title']}]({source['url']})\n"
            md += "\n"

        return md

    @staticmethod
    def format_concept(name: str, content: Dict[str, Any]) -> str:
        """Formatiere Concept als Markdown"""
        md = f"# {name}\n\n"

        # Overview
        if 'overview' in content:
            md += f"## Overview\n{content['overview']}\n\n"

        # Key Concepts
        if 'key_concepts' in content:
            md += "## Key Concepts\n"
            for concept in content['key_concepts']:
                md += f"- {concept}\n"
            md += "\n"

        # Related Entities
        if 'related_entities' in content:
            md += "## Related Entities\n"
            for entity in content['related_entities']:
                md += f"- [[{entity}]]\n"
            md += "\n"

        # Research Summary
        if 'research_summary' in content:
            md += "## Research Summary\n"
            md += f"{content['research_summary']}\n\n"

        return md

    @staticmethod
    def format_index(skills: list) -> str:
        """Formatiere Index als Markdown"""
        md = "# AVATARZBRAIN - Index\n\n"
        md += "## Skills\n\n"

        for skill in skills:
            md += f"- [{skill}](skills/{skill}/index.md)\n"

        md += "\n## Letzte Updates\n\n"
        md += f"- {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}: Initial erstellt\n"

        return md


def sanitize_filename(filename: str) -> str:
    """Bereinige Dateiname"""
    # Ersetze ungültige Zeichen
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename


def truncate_text(text: str, max_length: int = 1000) -> str:
    """Kürze Text auf maximale Länge"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."


def load_json(file_path: Path) -> Dict[str, Any]:
    """Lade JSON-Datei"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_json(data: Dict[str, Any], file_path: Path) -> None:
    """Speichere JSON-Datei"""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

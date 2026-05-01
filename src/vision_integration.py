"""
AVATARZBRAIN - Vision Integration
Integration von Vision-Modellen für Bild-Analyse
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
from PIL import Image
import io

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    from transformers import AutoModelForVision2Seq, AutoProcessor
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    from accelerate import infer_auto_device_map, dispatch_model
    ACCELERATE_AVAILABLE = True
except ImportError:
    ACCELERATE_AVAILABLE = False

from utils import Config, Logger, Timer


class VisionModel:
    """Base Vision Model"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.model = None
        self.processor = None
        self.loaded = False
        self.model_name = None
        self.device = 'cpu'
        self.max_tokens = 2048
        self.temperature = 0.7

    def is_loaded(self) -> bool:
        """Prüfe ob Modell geladen ist"""
        return self.loaded

    def load(self) -> bool:
        """Lade das Vision-Modell"""
        raise NotImplementedError

    def analyze(self, image_path: str, query: str) -> str:
        """Analysiere ein Bild"""
        raise NotImplementedError

    def unload(self):
        """Entlade das Modell"""
        if self.model is not None:
            del self.model
            self.model = None
        if self.processor is not None:
            del self.processor
            self.processor = None
        self.loaded = False
        self.logger.info("Vision-Modell entladen")


class GemmaVisionModel(VisionModel):
    """Gemma 3 Vision Model"""

    def __init__(self, config: Config, logger: Logger):
        super().__init__(config, logger)
        self.model_name = config.get('models.vision.name', 'google/gemma-3-4b-it')
        self.device = config.get('models.vision.device', 'cuda' if TORCH_AVAILABLE and torch.cuda.is_available() else 'cpu')
        self.max_tokens = config.get('models.vision.max_tokens', 2048)
        self.temperature = config.get('models.vision.temperature', 0.7)

    def load(self) -> bool:
        """Lade das Vision-Modell"""
        self.logger.info(f"Lade Vision-Modell: {self.model_name}")

        if not TORCH_AVAILABLE:
            self.logger.error("PyTorch nicht verfügbar")
            return False

        if not TRANSFORMERS_AVAILABLE:
            self.logger.error("Transformers nicht verfügbar")
            return False

        try:
            # Prüfe CUDA
            if self.device == 'cuda' and not torch.cuda.is_available():
                self.logger.warning("CUDA nicht verfügbar, verwende CPU")
                self.device = 'cpu'

            # Lade Processor
            self.logger.info("Lade Processor...")
            self.processor = AutoProcessor.from_pretrained(
                self.model_name,
                trust_remote_code=True
            )

            # Lade Modell
            self.logger.info(f"Lade Modell auf {self.device}...")
            self.model = AutoModelForVision2Seq.from_pretrained(
                self.model_name,
                torch_dtype=torch.float16 if self.device == 'cuda' else torch.float32,
                device_map='auto' if self.device == 'cuda' else None,
                trust_remote_code=True
            )

            # Setze auf eval mode
            self.model.eval()

            self.loaded = True
            self.logger.info("Vision-Modell erfolgreich geladen")
            return True

        except Exception as e:
            self.logger.error(f"Fehler beim Laden des Vision-Modells: {e}")
            return False

    def analyze(self, image_path: str, query: str) -> str:
        """Analysiere ein Bild"""
        if not self.is_loaded():
            self.logger.error("Modell nicht geladen")
            return ""

        try:
            # Lade Bild
            self.logger.info(f"Lade Bild: {image_path}")
            image = Image.open(image_path)

            # Erstelle Prompt
            prompt = f"<image>\n{query}"

            # Verarbeite
            inputs = self.processor(
                text=prompt,
                images=image,
                return_tensors='pt'
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            # Generiere
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=self.max_tokens,
                    temperature=self.temperature,
                    do_sample=True if self.temperature > 0 else False,
                    top_p=0.9,
                    pad_token_id=self.processor.tokenizer.eos_token_id,
                    eos_token_id=self.processor.tokenizer.eos_token_id
                )

            # Dekodiere
            generated_text = self.processor.decode(outputs[0], skip_special_tokens=True)

            # Entferne Prompt
            if generated_text.startswith(query):
                generated_text = generated_text[len(query):]

            return generated_text.strip()

        except Exception as e:
            self.logger.error(f"Fehler bei Bild-Analyse: {e}")
            return ""

    def analyze_batch(self, image_paths: List[str], query: str) -> List[str]:
        """Analysiere mehrere Bilder"""
        results = []
        for image_path in image_paths:
            result = self.analyze(image_path, query)
            results.append(result)
        return results


class VisionManager:
    """Vision Manager - Verwaltung aller Vision-Modelle"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.vision_model = None
        self.timer = Timer()

    def load_model(self) -> bool:
        """Lade das Vision-Modell"""
        self.logger.info("Lade Vision-Modell...")

        with self.timer:
            self.vision_model = GemmaVisionModel(self.config, self.logger)
            success = self.vision_model.load()

        if success:
            self.logger.info(f"Vision-Modell geladen in {self.timer.elapsed():.2f}s")
        else:
            self.logger.error("Vision-Modell konnte nicht geladen werden")

        return success

    def analyze_image(self, image_path: str, query: str) -> Dict[str, Any]:
        """Analysiere ein Bild"""
        self.logger.info(f"Analysiere Bild: {image_path}")

        if not self.vision_model or not self.vision_model.is_loaded():
            return {
                'success': False,
                'message': 'Vision-Modell nicht geladen',
                'analysis': ''
            }

        try:
            with self.timer:
                analysis = self.vision_model.analyze(image_path, query)

            return {
                'success': True,
                'analysis': analysis,
                'duration': self.timer.elapsed(),
                'image_path': image_path,
                'query': query
            }

        except Exception as e:
            self.logger.error(f"Fehler bei Bild-Analyse: {e}")
            return {
                'success': False,
                'message': str(e),
                'analysis': ''
            }

    def analyze_images(self, image_paths: List[str], query: str) -> Dict[str, Any]:
        """Analysiere mehrere Bilder"""
        self.logger.info(f"Analysiere {len(image_paths)} Bilder")

        if not self.vision_model or not self.vision_model.is_loaded():
            return {
                'success': False,
                'message': 'Vision-Modell nicht geladen',
                'results': []
            }

        try:
            with self.timer:
                results = self.vision_model.analyze_batch(image_paths, query)

            return {
                'success': True,
                'results': results,
                'duration': self.timer.elapsed(),
                'count': len(results)
            }

        except Exception as e:
            self.logger.error(f"Fehler bei Bild-Analyse: {e}")
            return {
                'success': False,
                'message': str(e),
                'results': []
            }

    def get_status(self) -> Dict[str, Any]:
        """Hole den Status"""
        return {
            'loaded': self.vision_model is not None and self.vision_model.is_loaded(),
            'model_name': self.vision_model.model_name if self.vision_model else None,
            'device': self.vision_model.device if self.vision_model else None
        }

    def unload(self):
        """Entlade alle Modelle"""
        if self.vision_model:
            self.vision_model.unload()
            self.vision_model = None
        self.logger.info("Vision-Modelle entladen")


class VisionFallback:
    """Fallback für Vision ohne PyTorch"""

    def __init__(self, logger: Logger):
        self.logger = logger

    def analyze_image(self, image_path: str, query: str) -> Dict[str, Any]:
        """Analysiere ein Bild (Fallback)"""
        self.logger.info(f"Vision-Fallback: Analysiere Bild {image_path}")

        try:
            # Lade Bild
            image = Image.open(image_path)

            # Extrahiere Basis-Informationen
            width, height = image.size
            mode = image.mode
            format = image.format

            # Erstelle einfache Analyse
            analysis = f"""Bild-Informationen:
- Größe: {width}x{height} Pixel
- Modus: {mode}
- Format: {format}
- Pfad: {image_path}

Hinweis: Für detaillierte Bild-Analyse wird PyTorch benötigt.
Installieren Sie PyTorch mit: pip install torch torchvision torchaudio
"""

            return {
                'success': True,
                'analysis': analysis,
                'fallback': True,
                'image_path': image_path,
                'query': query
            }

        except Exception as e:
            self.logger.error(f"Fehler bei Vision-Fallback: {e}")
            return {
                'success': False,
                'message': str(e),
                'analysis': '',
                'fallback': True
            }

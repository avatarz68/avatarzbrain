"""
AVATARZBRAIN - Audio Integration
Integration von Audio-Modellen für Sprach-Eingabe und -Ausgabe
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
from PIL import Image
import wave
import json

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, WhisperForConditionalGeneration, WhisperProcessor
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

from utils import Config, Logger, Timer


class AudioModel:
    """Base Audio Model"""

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
        """Lade das Audio-Modell"""
        raise NotImplementedError

    def transcribe(self, audio_path: str) -> str:
        """Transkribiere Audio zu Text"""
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
        self.logger.info("Audio-Modell entladen")


class WhisperModel(AudioModel):
    """Whisper Speech-to-Text Model"""

    def __init__(self, config: Config, logger: Logger):
        super().__init__(config, logger)
        self.model_name = config.get('models.audio.name', 'openai/whisper-tiny')
        self.device = config.get('models.audio.device', 'cuda' if TORCH_AVAILABLE and torch.cuda.is_available() else 'cpu')
        self.max_tokens = config.get('models.audio.max_tokens', 2048)
        self.temperature = config.get('models.audio.temperature', 0.7)
        self.language = config.get('models.audio.language', 'de')

    def load(self) -> bool:
        """Lade das Whisper-Modell"""
        self.logger.info(f"Lade Whisper-Modell: {self.model_name}")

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
            self.processor = WhisperProcessor.from_pretrained(self.model_name)

            # Lade Modell
            self.logger.info(f"Lade Modell auf {self.device}...")
            self.model = WhisperForConditionalGeneration.from_pretrained(
                self.model_name,
                torch_dtype=torch.float16 if self.device == 'cuda' else torch.float32,
                device_map='auto' if self.device == 'cuda' else None
            )

            # Setze auf eval mode
            self.model.eval()

            # Setze Sprache
            if hasattr(self.model.generation_config, 'language'):
                self.model.generation_config.language = self.language

            self.loaded = True
            self.logger.info("Whisper-Modell erfolgreich geladen")
            return True

        except Exception as e:
            self.logger.error(f"Fehler beim Laden des Whisper-Modells: {e}")
            return False

    def transcribe(self, audio_path: str) -> str:
        """Transkribiere Audio zu Text"""
        if not self.is_loaded():
            self.logger.error("Modell nicht geladen")
            return ""

        try:
            # Lade Audio
            self.logger.info(f"Lade Audio: {audio_path}")

            if SOUNDFILE_AVAILABLE:
                audio_input, sr = sf.read(audio_path)
            else:
                # Fallback mit wave
                with wave.open(audio_path, 'rb') as wf:
                    frames = wf.getnframes()
                    audio_input = np.frombuffer(wf.readframes(frames), dtype=np.int16)
                    sr = wf.getframerate()
                    audio_input = audio_input.astype(np.float32) / 32768.0

            # Resample wenn nötig
            if sr != 16000:
                import librosa
                audio_input = librosa.resample(audio_input, orig_sr=sr, target_sr=16000)
                sr = 16000

            # Verarbeite
            inputs = self.processor(
                audio_input,
                sampling_rate=sr,
                return_tensors='pt'
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            # Generiere
            with torch.no_grad():
                predicted_ids = self.model.generate(
                    **inputs,
                    max_new_tokens=self.max_tokens,
                    temperature=self.temperature,
                    do_sample=True if self.temperature > 0 else False,
                    language=self.language
                )

            # Dekodiere
            transcription = self.processor.batch_decode(predicted_ids, skip_special_tokens=True)[0]

            return transcription.strip()

        except Exception as e:
            self.logger.error(f"Fehler bei Audio-Transkription: {e}")
            return ""

    def transcribe_batch(self, audio_paths: List[str]) -> List[str]:
        """Transkribiere mehrere Audio-Dateien"""
        results = []
        for audio_path in audio_paths:
            result = self.transcribe(audio_path)
            results.append(result)
        return results


class AudioManager:
    """Audio Manager - Verwaltung aller Audio-Modelle"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.audio_model = None
        self.timer = Timer()

    def load_model(self) -> bool:
        """Lade das Audio-Modell"""
        self.logger.info("Lade Audio-Modell...")

        with self.timer:
            self.audio_model = WhisperModel(self.config, self.logger)
            success = self.audio_model.load()

        if success:
            self.logger.info(f"Audio-Modell geladen in {self.timer.elapsed():.2f}s")
        else:
            self.logger.error("Audio-Modell konnte nicht geladen werden")

        return success

    def transcribe_audio(self, audio_path: str) -> Dict[str, Any]:
        """Transkribiere Audio zu Text"""
        self.logger.info(f"Transkribiere Audio: {audio_path}")

        if not self.audio_model or not self.audio_model.is_loaded():
            return {
                'success': False,
                'message': 'Audio-Modell nicht geladen',
                'transcription': ''
            }

        try:
            with self.timer:
                transcription = self.audio_model.transcribe(audio_path)

            return {
                'success': True,
                'transcription': transcription,
                'duration': self.timer.elapsed(),
                'audio_path': audio_path
            }

        except Exception as e:
            self.logger.error(f"Fehler bei Audio-Transkription: {e}")
            return {
                'success': False,
                'message': str(e),
                'transcription': ''
            }

    def transcribe_audios(self, audio_paths: List[str]) -> Dict[str, Any]:
        """Transkribiere mehrere Audio-Dateien"""
        self.logger.info(f"Transkribiere {len(audio_paths)} Audio-Dateien")

        if not self.audio_model or not self.audio_model.is_loaded():
            return {
                'success': False,
                'message': 'Audio-Modell nicht geladen',
                'results': []
            }

        try:
            with self.timer:
                results = self.audio_model.transcribe_batch(audio_paths)

            return {
                'success': True,
                'results': results,
                'duration': self.timer.elapsed(),
                'count': len(results)
            }

        except Exception as e:
            self.logger.error(f"Fehler bei Audio-Transkription: {e}")
            return {
                'success': False,
                'message': str(e),
                'results': []
            }

    def get_status(self) -> Dict[str, Any]:
        """Hole den Status"""
        return {
            'loaded': self.audio_model is not None and self.audio_model.is_loaded(),
            'model_name': self.audio_model.model_name if self.audio_model else None,
            'device': self.audio_model.device if self.audio_model else None,
            'language': self.audio_model.language if self.audio_model else None
        }

    def unload(self):
        """Entlade alle Modelle"""
        if self.audio_model:
            self.audio_model.unload()
            self.audio_model = None
        self.logger.info("Audio-Modelle entladen")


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


class AudioFallback:
    """Fallback für Audio ohne PyTorch"""

    def __init__(self, logger: Logger):
        self.logger = logger

    def transcribe_audio(self, audio_path: str) -> Dict[str, Any]:
        """Transkribiere Audio (Fallback)"""
        self.logger.info(f"Audio-Fallback: Analysiere Audio {audio_path}")

        try:
            # Extrahiere Basis-Informationen
            if SOUNDFILE_AVAILABLE:
                audio_input, sr = sf.read(audio_path)
                duration = len(audio_input) / sr
                channels = 1 if len(audio_input.shape) == 1 else audio_input.shape[1]
            else:
                with wave.open(audio_path, 'rb') as wf:
                    frames = wf.getnframes()
                    sr = wf.getframerate()
                    duration = frames / sr
                    channels = wf.getnchannels()

            # Erstelle einfache Analyse
            analysis = f"""Audio-Informationen:
- Dauer: {duration:.2f} Sekunden
- Sample-Rate: {sr} Hz
- Kanäle: {channels}
- Pfad: {audio_path}

Hinweis: Für Audio-Transkription wird PyTorch und Whisper benötigt.
Installieren Sie PyTorch mit: pip install torch torchvision torchaudio
Installieren Sie Transformers mit: pip install transformers
Installieren Sie Soundfile mit: pip install soundfile
"""

            return {
                'success': True,
                'transcription': analysis,
                'fallback': True,
                'audio_path': audio_path,
                'duration': duration
            }

        except Exception as e:
            self.logger.error(f"Fehler bei Audio-Fallback: {e}")
            return {
                'success': False,
                'message': str(e),
                'transcription': '',
                'fallback': True
            }


class MultimodalProcessor:
    """Multimodale Verarbeitung - Vision und Audio"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.vision_manager = None
        self.audio_manager = None
        self.vision_fallback = VisionFallback(logger)
        self.audio_fallback = AudioFallback(logger)
        self.timer = Timer()

    def load_models(self) -> Dict[str, bool]:
        """Lade alle Modelle"""
        self.logger.info("Lade multimodale Modelle...")

        results = {}

        # Vision
        try:
            self.vision_manager = VisionManager(self.config, self.logger)
            results['vision'] = self.vision_manager.load_model()
        except Exception as e:
            self.logger.error(f"Fehler beim Laden des Vision-Modells: {e}")
            results['vision'] = False

        # Audio
        try:
            self.audio_manager = AudioManager(self.config, self.logger)
            results['audio'] = self.audio_manager.load_model()
        except Exception as e:
            self.logger.error(f"Fehler beim Laden des Audio-Modells: {e}")
            results['audio'] = False

        return results

    def process_multimodal(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Verarbeite multimodale Eingaben"""
        self.logger.info("Verarbeite multimodale Eingaben")

        results = {}

        # Vision
        if 'image' in inputs:
            image_path = inputs['image']
            query = inputs.get('query', 'Was ist das?')

            if self.vision_manager and self.vision_manager.get_status()['loaded']:
                result = self.vision_manager.analyze_image(image_path, query)
            else:
                result = self.vision_fallback.analyze_image(image_path, query)

            results['vision'] = result

        # Audio
        if 'audio' in inputs:
            audio_path = inputs['audio']

            if self.audio_manager and self.audio_manager.get_status()['loaded']:
                result = self.audio_manager.transcribe_audio(audio_path)
            else:
                result = self.audio_fallback.transcribe_audio(audio_path)

            results['audio'] = result

        return results

    def get_status(self) -> Dict[str, Any]:
        """Hole den Status aller Modelle"""
        return {
            'vision': self.vision_manager.get_status() if self.vision_manager else {'loaded': False},
            'audio': self.audio_manager.get_status() if self.audio_manager else {'loaded': False}
        }

    def unload(self):
        """Entlade alle Modelle"""
        if self.vision_manager:
            self.vision_manager.unload()
        if self.audio_manager:
            self.audio_manager.unload()
        self.logger.info("Multimodale Modelle entladen")

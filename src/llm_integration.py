"""
AVATARZBRAIN - LLM Integration
Integration von lokalen LLMs für Text-Generierung
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from datetime import datetime

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    from transformers import AutoModelForCausalLM, AutoTokenizer, AutoModelForVision2Seq, AutoProcessor
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    from accelerate import infer_auto_device_map, dispatch_model
    ACCELERATE_AVAILABLE = True
except ImportError:
    ACCELERATE_AVAILABLE = False

from utils import Config, Logger, Timer


class LLMModel:
    """Basisklasse für LLM-Modelle"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.model = None
        self.tokenizer = None
        self.device = None
        self.loaded = False

    def load(self):
        """Lade das Modell"""
        raise NotImplementedError

    def generate(self, prompt: str, max_tokens: int = 500, temperature: float = 0.7, **kwargs) -> str:
        """Generiere Text"""
        raise NotImplementedError

    def is_loaded(self) -> bool:
        """Prüfe ob Modell geladen ist"""
        return self.loaded


class TextLLM(LLMModel):
    """Text-LLM (Gemma 3 1B IT)"""

    def __init__(self, config: Config, logger: Logger):
        super().__init__(config, logger)
        self.model_name = config.get('models.text.name', 'google/gemma-3-1b-it')
        self.device = config.get('models.text.device', 'cuda' if TORCH_AVAILABLE and torch.cuda.is_available() else 'cpu')
        self.max_tokens = config.get('models.text.max_tokens', 2048)
        self.temperature = config.get('models.text.temperature', 0.7)

    def load(self):
        """Lade das Text-Modell"""
        self.logger.info(f"Lade Text-Modell: {self.model_name}")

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

            # Lade Tokenizer
            self.logger.info("Lade Tokenizer...")
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                trust_remote_code=True
            )

            # Lade Modell
            self.logger.info(f"Lade Modell auf {self.device}...")
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float16 if self.device == 'cuda' else torch.float32,
                device_map='auto' if self.device == 'cuda' else None,
                trust_remote_code=True
            )

            # Setze auf eval mode
            self.model.eval()

            self.loaded = True
            self.logger.info("Text-Modell erfolgreich geladen")
            return True

        except Exception as e:
            self.logger.error(f"Fehler beim Laden des Text-Modells: {e}")
            return False

    def generate(self, prompt: str, max_tokens: int = None, temperature: float = None, **kwargs) -> str:
        """Generiere Text"""
        if not self.is_loaded():
            self.logger.error("Modell nicht geladen")
            return ""

        try:
            # Parameter
            max_tokens = max_tokens or self.max_tokens
            temperature = temperature or self.temperature

            # Tokenisiere
            inputs = self.tokenizer(prompt, return_tensors='pt', truncation=True, max_length=4096)
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            # Generiere
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    temperature=temperature,
                    do_sample=True if temperature > 0 else False,
                    top_p=0.9,
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )

            # Dekodiere
            generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

            # Entferne Prompt
            if generated_text.startswith(prompt):
                generated_text = generated_text[len(prompt):]

            return generated_text.strip()

        except Exception as e:
            self.logger.error(f"Fehler bei Text-Generierung: {e}")
            return ""

    def chat(self, messages: List[Dict[str, str]], max_tokens: int = None, temperature: float = None) -> str:
        """Chat-Interface"""
        if not self.is_loaded():
            self.logger.error("Modell nicht geladen")
            return ""

        try:
            # Formatiere Messages für Gemma
            formatted_prompt = self._format_chat_messages(messages)

            # Generiere
            response = self.generate(formatted_prompt, max_tokens, temperature)

            return response

        except Exception as e:
            self.logger.error(f"Fehler bei Chat: {e}")
            return ""

    def _format_chat_messages(self, messages: List[Dict[str, str]]) -> str:
        """Formatiere Chat-Nachrichten"""
        formatted = ""

        for message in messages:
            role = message.get('role', 'user')
            content = message.get('content', '')

            if role == 'system':
                formatted += f"System: {content}\n"
            elif role == 'user':
                formatted += f"User: {content}\n"
            elif role == 'assistant':
                formatted += f"Assistant: {content}\n"

        formatted += "Assistant:"

        return formatted


class VisionLLM(LLMModel):
    """Vision-LLM (Gemma 3 1B Vision)"""

    def __init__(self, config: Config, logger: Logger):
        super().__init__(config, logger)
        self.model_name = config.get('models.vision.name', 'google/gemma-3-4b-it')
        self.device = config.get('models.vision.device', 'cuda' if TORCH_AVAILABLE and torch.cuda.is_available() else 'cpu')
        self.max_tokens = config.get('models.vision.max_tokens', 2048)
        self.temperature = config.get('models.vision.temperature', 0.7)

    def load(self):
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

    def generate(self, prompt: str, image_path: str = None, max_tokens: int = None, **kwargs) -> str:
        """Generiere Text mit optionaler Bild-Eingabe"""
        if not self.is_loaded():
            self.logger.error("Modell nicht geladen")
            return ""

        try:
            # Parameter
            max_tokens = max_tokens or self.max_tokens

            # Verarbeite Eingabe
            if image_path:
                # Mit Bild
                from PIL import Image
                image = Image.open(image_path)

                inputs = self.processor(
                    text=prompt,
                    images=image,
                    return_tensors='pt'
                )
            else:
                # Nur Text
                inputs = self.processor(
                    text=prompt,
                    return_tensors='pt'
                )

            # Verschiebe auf Device
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            # Generiere
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    do_sample=False,
                    pad_token_id=self.processor.tokenizer.eos_token_id
                )

            # Dekodiere
            generated_text = self.processor.decode(outputs[0], skip_special_tokens=True)

            return generated_text.strip()

        except Exception as e:
            self.logger.error(f"Fehler bei Vision-Generierung: {e}")
            return ""


class LLMManager:
    """Manager für alle LLM-Modelle"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger

        # Modelle
        self.text_llm = TextLLM(config, logger)
        self.vision_llm = VisionLLM(config, logger)

        # Audio-Modelle (werden später implementiert)
        self.stt_model = None
        self.tts_model = None

    def load_text_model(self) -> bool:
        """Lade Text-Modell"""
        return self.text_llm.load()

    def load_vision_model(self) -> bool:
        """Lade Vision-Modell"""
        return self.vision_llm.load()

    def load_all_models(self) -> Dict[str, bool]:
        """Lade alle Modelle"""
        results = {
            'text': self.load_text_model(),
            'vision': self.load_vision_model()
        }
        return results

    def generate_text(self, prompt: str, max_tokens: int = None, temperature: float = None) -> str:
        """Generiere Text"""
        return self.text_llm.generate(prompt, max_tokens, temperature)

    def chat(self, messages: List[Dict[str, str]], max_tokens: int = None, temperature: float = None) -> str:
        """Chat-Interface"""
        return self.text_llm.chat(messages, max_tokens, temperature)

    def analyze_image(self, prompt: str, image_path: str, max_tokens: int = None) -> str:
        """Analysiere Bild"""
        return self.vision_llm.generate(prompt, image_path, max_tokens)

    def get_status(self) -> Dict[str, Any]:
        """Hole Status aller Modelle"""
        return {
            'text': {
                'loaded': self.text_llm.is_loaded(),
                'model': self.text_llm.model_name,
                'device': self.text_llm.device
            },
            'vision': {
                'loaded': self.vision_llm.is_loaded(),
                'model': self.vision_llm.model_name,
                'device': self.vision_llm.device
            }
        }

"""
AVATARZBRAIN - Fine-Tuning
Fine-Tuning von LLMs für spezifische Aufgaben
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import json

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        TrainingArguments,
        Trainer,
        DataCollatorForLanguageModeling
    )
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    from peft import LoraConfig, get_peft_model, TaskType
    PEFT_AVAILABLE = True
except ImportError:
    PEFT_AVAILABLE = False

try:
    from datasets import Dataset
    DATASETS_AVAILABLE = True
except ImportError:
    DATASETS_AVAILABLE = False

from utils import Config, Logger, Timer


class FineTuningConfig:
    """Fine-Tuning Konfiguration"""

    def __init__(self, config: Dict[str, Any]):
        self.model_name = config.get('model_name', 'google/gemma-3-1b-it')
        self.output_dir = config.get('output_dir', './data/models/fine_tuned')
        self.num_train_epochs = config.get('num_train_epochs', 3)
        self.per_device_train_batch_size = config.get('per_device_train_batch_size', 4)
        self.gradient_accumulation_steps = config.get('gradient_accumulation_steps', 1)
        self.learning_rate = config.get('learning_rate', 5e-5)
        self.warmup_steps = config.get('warmup_steps', 100)
        self.logging_steps = config.get('logging_steps', 10)
        self.save_steps = config.get('save_steps', 500)
        self.eval_steps = config.get('eval_steps', 500)
        self.max_seq_length = config.get('max_seq_length', 512)

        # LoRA Konfiguration
        self.use_lora = config.get('use_lora', True)
        self.lora_r = config.get('lora_r', 8)
        self.lora_alpha = config.get('lora_alpha', 32)
        self.lora_dropout = config.get('lora_dropout', 0.1)
        self.lora_target_modules = config.get('lora_target_modules', ['q_proj', 'v_proj'])


class FineTuningDataset:
    """Fine-Tuning Dataset"""

    def __init__(self, data: List[Dict[str, str]], tokenizer, max_seq_length: int = 512):
        self.data = data
        self.tokenizer = tokenizer
        self.max_seq_length = max_seq_length

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]

        # Format: instruction + input + output
        text = f"{item.get('instruction', '')}\n{item.get('input', '')}\n{item.get('output', '')}"

        # Tokenisiere
        encodings = self.tokenizer(
            text,
            truncation=True,
            max_length=self.max_seq_length,
            padding='max_length',
            return_tensors='pt'
        )

        return {
            'input_ids': encodings['input_ids'].squeeze(),
            'attention_mask': encodings['attention_mask'].squeeze(),
            'labels': encodings['input_ids'].squeeze()
        }


class FineTuner:
    """Fine-Tuner für LLMs"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.model = None
        self.tokenizer = None
        self.trainer = None
        self.timer = Timer()

    def load_model(self, model_name: str) -> bool:
        """Lade das Modell"""
        self.logger.info(f"Lade Modell: {model_name}")

        if not TORCH_AVAILABLE:
            self.logger.error("PyTorch nicht verfügbar")
            return False

        if not TRANSFORMERS_AVAILABLE:
            self.logger.error("Transformers nicht verfügbar")
            return False

        try:
            # Lade Tokenizer
            self.logger.info("Lade Tokenizer...")
            self.tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                trust_remote_code=True
            )

            # Setze pad_token
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            # Lade Modell
            self.logger.info("Lade Modell...")
            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                device_map='auto' if torch.cuda.is_available() else None,
                trust_remote_code=True
            )

            self.logger.info("Modell erfolgreich geladen")
            return True

        except Exception as e:
            self.logger.error(f"Fehler beim Laden des Modells: {e}")
            return False

    def prepare_lora(self, ft_config: FineTuningConfig):
        """Bereite LoRA vor"""
        if not PEFT_AVAILABLE:
            self.logger.warning("PEFT nicht verfügbar, verwende vollständiges Fine-Tuning")
            return

        self.logger.info("Bereite LoRA vor...")

        lora_config = LoraConfig(
            r=ft_config.lora_r,
            lora_alpha=ft_config.lora_alpha,
            lora_dropout=ft_config.lora_dropout,
            target_modules=ft_config.lora_target_modules,
            bias="none",
            task_type=TaskType.CAUSAL_LM
        )

        self.model = get_peft_model(self.model, lora_config)
        self.model.print_trainable_parameters()

        self.logger.info("LoRA erfolgreich vorbereitet")

    def prepare_dataset(self, data: List[Dict[str, str]], ft_config: FineTuningConfig) -> Dataset:
        """Bereite Dataset vor"""
        self.logger.info(f"Bereite Dataset mit {len(data)} Beispielen vor...")

        if not DATASETS_AVAILABLE:
            self.logger.error("Datasets nicht verfügbar")
            return None

        try:
            dataset = FineTuningDataset(data, self.tokenizer, ft_config.max_seq_length)

            # Konvertiere zu HuggingFace Dataset
            hf_dataset = Dataset.from_dict({
                'input_ids': [item['input_ids'] for item in dataset],
                'attention_mask': [item['attention_mask'] for item in dataset],
                'labels': [item['labels'] for item in dataset]
            })

            self.logger.info("Dataset erfolgreich vorbereitet")
            return hf_dataset

        except Exception as e:
            self.logger.error(f"Fehler beim Vorbereiten des Datasets: {e}")
            return None

    def train(self, data: List[Dict[str, str]], ft_config: FineTuningConfig) -> bool:
        """Trainiere das Modell"""
        self.logger.info("Starte Fine-Tuning...")

        if not self.model or not self.tokenizer:
            self.logger.error("Modell nicht geladen")
            return False

        try:
            with self.timer:
                # Bereite LoRA vor
                if ft_config.use_lora:
                    self.prepare_lora(ft_config)

                # Bereite Dataset vor
                dataset = self.prepare_dataset(data, ft_config)
                if dataset is None:
                    return False

                # Training Arguments
                training_args = TrainingArguments(
                    output_dir=ft_config.output_dir,
                    num_train_epochs=ft_config.num_train_epochs,
                    per_device_train_batch_size=ft_config.per_device_train_batch_size,
                    gradient_accumulation_steps=ft_config.gradient_accumulation_steps,
                    learning_rate=ft_config.learning_rate,
                    warmup_steps=ft_config.warmup_steps,
                    logging_steps=ft_config.logging_steps,
                    save_steps=ft_config.save_steps,
                    eval_steps=ft_config.eval_steps,
                    save_total_limit=3,
                    load_best_model_at_end=True,
                    fp16=torch.cuda.is_available(),
                    dataloader_num_workers=4,
                    remove_unused_columns=False,
                )

                # Data Collator
                data_collator = DataCollatorForLanguageModeling(
                    tokenizer=self.tokenizer,
                    mlm=False
                )

                # Trainer
                self.trainer = Trainer(
                    model=self.model,
                    args=training_args,
                    train_dataset=dataset,
                    data_collator=data_collator,
                )

                # Trainiere
                self.logger.info("Starte Training...")
                self.trainer.train()

                # Speichere Modell
                self.logger.info("Speichere Modell...")
                self.trainer.save_model()

                # Speichere Tokenizer
                self.tokenizer.save_pretrained(ft_config.output_dir)

            self.logger.info(f"Fine-Tuning abgeschlossen in {self.timer.elapsed():.2f}s")
            return True

        except Exception as e:
            self.logger.error(f"Fehler beim Fine-Tuning: {e}")
            return False

    def load_fine_tuned_model(self, model_path: str) -> bool:
        """Lade ein fine-tuned Modell"""
        self.logger.info(f"Lade fine-tuned Modell: {model_path}")

        try:
            # Lade Tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(model_path)

            # Lade Modell
            if PEFT_AVAILABLE and os.path.exists(os.path.join(model_path, 'adapter_config.json')):
                # LoRA Modell
                from peft import PeftModel
                base_model = AutoModelForCausalLM.from_pretrained(
                    self.config.get('models.text.name', 'google/gemma-3-1b-it'),
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    device_map='auto' if torch.cuda.is_available() else None,
                    trust_remote_code=True
                )
                self.model = PeftModel.from_pretrained(base_model, model_path)
            else:
                # Vollständiges Modell
                self.model = AutoModelForCausalLM.from_pretrained(
                    model_path,
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    device_map='auto' if torch.cuda.is_available() else None,
                    trust_remote_code=True
                )

            self.logger.info("Fine-tuned Modell erfolgreich geladen")
            return True

        except Exception as e:
            self.logger.error(f"Fehler beim Laden des fine-tuned Modells: {e}")
            return False

    def generate(self, prompt: str, max_tokens: int = 512, temperature: float = 0.7) -> str:
        """Generiere Text mit dem fine-tuned Modell"""
        if not self.model or not self.tokenizer:
            self.logger.error("Modell nicht geladen")
            return ""

        try:
            # Tokenisiere
            inputs = self.tokenizer(prompt, return_tensors='pt', truncation=True, max_length=4096)
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}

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

    def get_status(self) -> Dict[str, Any]:
        """Hole den Status"""
        return {
            'model_loaded': self.model is not None,
            'tokenizer_loaded': self.tokenizer is not None,
            'trainer_available': self.trainer is not None,
            'device': str(self.model.device) if self.model else None
        }


class SkillFineTuner:
    """Fine-Tuner für Skills"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.fine_tuner = FineTuner(config, logger)

    def prepare_skill_data(self, skill_name: str) -> List[Dict[str, str]]:
        """Bereite Skill-Daten vor"""
        self.logger.info(f"Bereite Skill-Daten vor: {skill_name}")

        skill_path = Path(self.config.get('paths.skills', './data/skills')) / skill_name

        if not skill_path.exists():
            self.logger.error(f"Skill nicht gefunden: {skill_name}")
            return []

        data = []

        # Lade Entities
        entities_path = skill_path / "entities"
        if entities_path.exists():
            for entity_file in entities_path.glob("*.md"):
                with open(entity_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                data.append({
                    'instruction': f"Erkläre {entity_file.stem}",
                    'input': '',
                    'output': content
                })

        # Lade Concepts
        concepts_path = skill_path / "concepts"
        if concepts_path.exists():
            for concept_file in concepts_path.glob("*.md"):
                with open(concept_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                data.append({
                    'instruction': f"Erkläre das Konzept {concept_file.stem}",
                    'input': '',
                    'output': content
                })

        self.logger.info(f"{len(data)} Beispiele aus Skill extrahiert")
        return data

    def fine_tune_skill(self, skill_name: str, ft_config: FineTuningConfig) -> bool:
        """Fine-Tune für einen Skill"""
        self.logger.info(f"Starte Fine-Tuning für Skill: {skill_name}")

        # Bereite Daten vor
        data = self.prepare_skill_data(skill_name)
        if not data:
            self.logger.error("Keine Daten gefunden")
            return False

        # Lade Modell
        model_name = self.config.get('models.text.name', 'google/gemma-3-1b-it')
        if not self.fine_tuner.load_model(model_name):
            return False

        # Trainiere
        ft_config.output_dir = str(Path(ft_config.output_dir) / skill_name)
        success = self.fine_tuner.train(data, ft_config)

        if success:
            self.logger.info(f"Fine-Tuning für Skill '{skill_name}' erfolgreich")
        else:
            self.logger.error(f"Fine-Tuning für Skill '{skill_name}' fehlgeschlagen")

        return success

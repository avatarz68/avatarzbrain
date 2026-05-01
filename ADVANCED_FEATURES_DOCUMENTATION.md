# AVATARZBRAIN - Advanced Features Dokumentation

## 🎉 Phase 6: Erweiterte Features

AVATARZBRAIN wurde mit drei erweiterten Features erweitert:
1. **Fine-Tuning** - Anpassung von LLMs an spezifische Aufgaben
2. **RAG Integration** - Retrieval-Augmented Generation für verbesserte Antworten
3. **Knowledge Graph** - Strukturierte Wissensrepräsentation

## 📦 Installation

### Vollständige Installation
```bash
pip install -r requirements_advanced.txt
```

### Einzelne Features installieren

#### Fine-Tuning
```bash
pip install torch transformers peft datasets accelerate
```

#### RAG
```bash
pip install sentence-transformers faiss-cpu numpy
```

#### Knowledge Graph
```bash
pip install networkx matplotlib
```

## 🎯 Features

### 1. Fine-Tuning

#### Übersicht
Fine-Tuning ermöglicht die Anpassung von LLMs an spezifische Aufgaben und Domänen.

#### Komponenten
- **FineTuner**: Allgemeiner Fine-Tuner
- **SkillFineTuner**: Fine-Tuning für Skills
- **FineTuningConfig**: Konfiguration für Fine-Tuning

#### Verwendung

```python
from fine_tuning import FineTuner, SkillFineTuner, FineTuningConfig
from utils import Config, Logger

config = Config()
logger = Logger(config)

# Skill Fine-Tuning
skill_fine_tuner = SkillFineTuner(config, logger)

# Fine-Tuning Konfiguration
ft_config = FineTuningConfig({
    'model_name': 'google/gemma-3-1b-it',
    'output_dir': './data/models/fine_tuned',
    'num_train_epochs': 3,
    'per_device_train_batch_size': 4,
    'learning_rate': 5e-5,
    'use_lora': True,
    'lora_r': 8,
    'lora_alpha': 32
})

# Fine-Tune für Skill
success = skill_fine_tuner.fine_tune_skill('demo-skill', ft_config)
```

#### LoRA (Low-Rank Adaptation)
- Effizientes Fine-Tuning mit reduzierten Parametern
- Geringer Speicherbedarf
- Schnellere Training

#### Konfiguration
```python
ft_config = FineTuningConfig({
    'model_name': 'google/gemma-3-1b-it',
    'output_dir': './data/models/fine_tuned',
    'num_train_epochs': 3,
    'per_device_train_batch_size': 4,
    'gradient_accumulation_steps': 1,
    'learning_rate': 5e-5,
    'warmup_steps': 100,
    'logging_steps': 10,
    'save_steps': 500,
    'eval_steps': 500,
    'max_seq_length': 512,
    'use_lora': True,
    'lora_r': 8,
    'lora_alpha': 32,
    'lora_dropout': 0.1,
    'lora_target_modules': ['q_proj', 'v_proj']
})
```

### 2. RAG Integration

#### Übersicht
RAG (Retrieval-Augmented Generation) kombiniert Retrieval mit Generierung für verbesserte Antworten.

#### Komponenten
- **EmbeddingModel**: Embeddings für Texte
- **VectorStore**: Vektordatenbank
- **RAGSystem**: RAG System
- **RAGQueryProcessor**: Query Processing mit RAG

#### Verwendung

```python
from rag_integration import RAGSystem, RAGQueryProcessor
from utils import Config, Logger

config = Config()
logger = Logger(config)

# Erstelle RAG System
rag_system = RAGSystem(config, logger)

# Initialisiere
rag_system.initialize()

# Füge Dokumente aus Skill hinzu
rag_system.add_documents_from_skill('demo-skill')

# Retrieve relevante Dokumente
documents = rag_system.retrieve('Was sind die Hauptkomponenten?', k=5)

# Generiere Kontext
context = rag_system.generate_context('Was sind die Hauptkomponenten?', k=5)

# Query Processing mit RAG
rag_query_processor = RAGQueryProcessor(config, logger, rag_system)
result = rag_query_processor.process('Was sind die Hauptkomponenten?', skill='demo-skill')
```

#### Embedding Modelle
- **Standard**: sentence-transformers/all-MiniLM-L6-v2
- **Alternativen**: sentence-transformers/all-mpnet-base-v2

#### Vector Store
- **FAISS**: Effiziente Vektorsuche
- **NumPy**: Fallback ohne FAISS

#### Konfiguration
```yaml
rag:
  embedding_model: "sentence-transformers/all-MiniLM-L6-v2"
  device: "cuda"  # oder "cpu"
  embedding_dim: 384
  use_faiss: true
```

### 3. Knowledge Graph

#### Übersicht
Knowledge Graph repräsentiert Wissen als strukturierten Graph mit Entities und Relationen.

#### Komponenten
- **Entity**: Entity im Graph
- **Relation**: Relation zwischen Entities
- **KnowledgeGraph**: Knowledge Graph
- **SkillKnowledgeGraphBuilder**: Builder für Skills
- **KnowledgeGraphQuery**: Query für Graph

#### Verwendung

```python
from knowledge_graph import KnowledgeGraph, SkillKnowledgeGraphBuilder, KnowledgeGraphQuery
from utils import Config, Logger

config = Config()
logger = Logger(config)

# Erstelle Knowledge Graph Builder
kg_builder = SkillKnowledgeGraphBuilder(config, logger)

# Baue Knowledge Graph aus Skill
kg = kg_builder.build_from_skill('demo-skill')

# Statistiken
stats = kg.get_statistics()
print(f"Entities: {stats['entities']}")
print(f"Relationen: {stats['relations']}")

# Query
kg_query = KnowledgeGraphQuery(kg)
result = kg_query.query('Was sind die Hauptkomponenten?')

# Visualisierung
kg.visualize('./data/knowledge_graph/graph.png')

# Speichern
kg.save('./data/knowledge_graph')
```

#### Entity Typen
- **person**: Personen
- **organization**: Organisationen
- **location**: Orte
- **concept**: Konzepte
- **event**: Ereignisse

#### Relation Typen
- **is_a**: Ist-ein-Relation
- **has**: Hat-Relation
- **belongs_to**: Gehört-zu-Relation
- **refers_to**: Bezieht-sich-auf-Relation
- **related_to**: Verwandt-mit-Relation

#### Graph-Operationen
- **Nachbarn finden**: `get_neighbors(entity_id)`
- **Relationen finden**: `get_relations(entity_id)`
- **Pfade finden**: `find_path(source_id, target_id)`
- **Kürzeste Pfade**: `find_shortest_paths(source_id, max_length)`

## 📊 Demo

### Alle Demos starten
```bash
python demo_advanced_features.py
```

### Fine-Tuning Demo
```python
from demo_advanced_features import demo_fine_tuning

demo_fine_tuning()
```

### RAG Demo
```python
from demo_advanced_features import demo_rag

demo_rag()
```

### Knowledge Graph Demo
```python
from demo_advanced_features import demo_knowledge_graph

demo_knowledge_graph()
```

## 🔧 Konfiguration

### config.yaml
```yaml
# Fine-Tuning
fine_tuning:
  model_name: "google/gemma-3-1b-it"
  output_dir: "./data/models/fine_tuned"
  num_train_epochs: 3
  per_device_train_batch_size: 4
  learning_rate: 5e-5
  use_lora: true
  lora_r: 8
  lora_alpha: 32

# RAG
rag:
  embedding_model: "sentence-transformers/all-MiniLM-L6-v2"
  device: "cuda"
  embedding_dim: 384
  use_faiss: true

# Knowledge Graph
knowledge_graph:
  visualization: true
  max_path_length: 3
```

## 📝 Beispiele

### Fine-Tuning Beispiel

```python
from fine_tuning import FineTuner, FineTuningConfig
from utils import Config, Logger

config = Config()
logger = Logger(config)

# Erstelle Fine-Tuner
fine_tuner = FineTuner(config, logger)

# Lade Modell
fine_tuner.load_model('google/gemma-3-1b-it')

# Bereite Training-Daten vor
training_data = [
    {
        'instruction': 'Erkläre AVATARZBRAIN',
        'input': '',
        'output': 'AVATARZBRAIN ist ein lokales Second Brain...'
    },
    # ... mehr Daten
]

# Fine-Tuning Konfiguration
ft_config = FineTuningConfig({
    'model_name': 'google/gemma-3-1b-it',
    'output_dir': './data/models/fine_tuned',
    'num_train_epochs': 3,
    'use_lora': True
})

# Trainiere
success = fine_tuner.train(training_data, ft_config)

# Lade fine-tuned Modell
fine_tuner.load_fine_tuned_model('./data/models/fine_tuned')

# Generiere
answer = fine_tuner.generate('Was ist AVATARZBRAIN?')
```

### RAG Beispiel

```python
from rag_integration import RAGSystem
from utils import Config, Logger

config = Config()
logger = Logger(config)

# Erstelle RAG System
rag_system = RAGSystem(config, logger)
rag_system.initialize()

# Füge Dokumente hinzu
rag_system.add_documents_from_skill('demo-skill')

# Retrieve
documents = rag_system.retrieve('Was sind die Hauptkomponenten?', k=5)

# Generiere Kontext
context = rag_system.generate_context('Was sind die Hauptkomponenten?', k=5)

# Verwende Kontext für LLM
prompt = f"Kontext:\n{context}\n\nFrage: Was sind die Hauptkomponenten?\n\nAntwort:"
```

### Knowledge Graph Beispiel

```python
from knowledge_graph import KnowledgeGraph, Entity, Relation
from utils import Config, Logger

config = Config()
logger = Logger(config)

# Erstelle Knowledge Graph
kg = KnowledgeGraph(config, logger)

# Füge Entities hinzu
entity1 = Entity('AVATARZBRAIN', 'system')
entity2 = Entity('LLM', 'component')
entity3 = Entity('Vision', 'component')

kg.add_entity(entity1)
kg.add_entity(entity2)
kg.add_entity(entity3)

# Füge Relationen hinzu
relation1 = Relation('system:AVATARZBRAIN', 'component:LLM', 'has')
relation2 = Relation('system:AVATARZBRAIN', 'component:Vision', 'has')

kg.add_relation(relation1)
kg.add_relation(relation2)

# Statistiken
stats = kg.get_statistics()

# Visualisierung
kg.visualize('./data/knowledge_graph/graph.png')

# Speichern
kg.save('./data/knowledge_graph')
```

## 🎯 Integration

### Vollständiger Workflow

```python
from utils import Config, Logger
from avatarzbrain import AVATARZBRAIN
from fine_tuning import SkillFineTuner, FineTuningConfig
from rag_integration import RAGSystem
from knowledge_graph import SkillKnowledgeGraphBuilder

config = Config()
logger = Logger(config)

# 1. Erstelle Skill
avatar = AVATARZBRAIN()
avatar.create_skill('mein-skill')

# 2. Deep Research
# ... Führe Research durch ...

# 3. Knowledge Graph erstellen
kg_builder = SkillKnowledgeGraphBuilder(config, logger)
kg = kg_builder.build_from_skill('mein-skill')

# 4. RAG System initialisieren
rag_system = RAGSystem(config, logger)
rag_system.initialize()
rag_system.add_documents_from_skill('mein-skill')

# 5. Fine-Tuning
skill_fine_tuner = SkillFineTuner(config, logger)
ft_config = FineTuningConfig({...})
skill_fine_tuner.fine_tune_skill('mein-skill', ft_config)

# 6. Query mit RAG
result = rag_system.retrieve('Was ist AVATARZBRAIN?', k=5)
```

## 📈 Performance

### Fine-Tuning
- **LoRA**: 2-5x schneller als vollständiges Fine-Tuning
- **Speicher**: 50-70% weniger Speicherbedarf
- **Qualität**: Ähnliche Qualität bei weniger Parametern

### RAG
- **FAISS**: 10-100x schneller als lineare Suche
- **Genauigkeit**: Hohe Relevanz der Ergebnisse
- **Skalierbarkeit**: Bis zu Millionen von Dokumenten

### Knowledge Graph
- **Abfragen**: Millisekunden für einfache Queries
- **Pfade**: Sekunden für komplexe Pfad-Suchen
- **Speicher**: Effiziente Speicherung mit NetworkX

## 🎉 Zusammenfassung

Die erweiterten Features sind vollständig implementiert:
- ✅ Fine-Tuning mit LoRA
- ✅ RAG Integration mit FAISS
- ✅ Knowledge Graph mit NetworkX
- ✅ Vollständige Dokumentation
- ✅ Demos und Beispiele

## 🔄 Nächste Schritte

### Phase 7: Deployment
1. Docker Container
2. Cloud Deployment
3. Monitoring

### Phase 8: Erweiterungen
- Mehrere Modelle
- Distributed Processing
- Advanced Analytics

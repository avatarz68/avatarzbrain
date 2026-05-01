"""
AVATARZBRAIN - RAG Integration
Retrieval-Augmented Generation für verbesserte Antworten
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import json
import re

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

from utils import Config, Logger, Timer


class Document:
    """Dokument für RAG"""

    def __init__(self, content: str, metadata: Dict[str, Any] = None):
        self.content = content
        self.metadata = metadata or {}
        self.embedding = None

    def __repr__(self):
        return f"Document(content={self.content[:50]}..., metadata={self.metadata})"


class EmbeddingModel:
    """Embedding Model für RAG"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.model = None
        self.model_name = config.get('rag.embedding_model', 'sentence-transformers/all-MiniLM-L6-v2')
        self.device = 'cuda' if self.config.get('rag.device', 'cuda') == 'cuda' and self._cuda_available() else 'cpu'

    def _cuda_available(self) -> bool:
        """Prüfe ob CUDA verfügbar ist"""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False

    def load(self) -> bool:
        """Lade das Embedding Model"""
        self.logger.info(f"Lade Embedding Model: {self.model_name}")

        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            self.logger.error("Sentence Transformers nicht verfügbar")
            return False

        try:
            self.model = SentenceTransformer(self.model_name, device=self.device)
            self.logger.info("Embedding Model erfolgreich geladen")
            return True

        except Exception as e:
            self.logger.error(f"Fehler beim Laden des Embedding Models: {e}")
            return False

    def encode(self, texts: List[str]) -> List[List[float]]:
        """Encodiere Texte zu Embeddings"""
        if not self.model:
            self.logger.error("Modell nicht geladen")
            return []

        try:
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            return embeddings.tolist()

        except Exception as e:
            self.logger.error(f"Fehler beim Encodieren: {e}")
            return []

    def encode_single(self, text: str) -> List[float]:
        """Encodiere einen einzelnen Text"""
        embeddings = self.encode([text])
        return embeddings[0] if embeddings else []


class VectorStore:
    """Vector Store für RAG"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.index = None
        self.documents = []
        self.dimension = config.get('rag.embedding_dim', 384)
        self.use_faiss = config.get('rag.use_faiss', True) and FAISS_AVAILABLE

    def create_index(self):
        """Erstelle Vector Index"""
        self.logger.info(f"Erstelle Vector Index (FAISS: {self.use_faiss})")

        if self.use_faiss:
            try:
                self.index = faiss.IndexFlatL2(self.dimension)
                self.logger.info("FAISS Index erstellt")
            except Exception as e:
                self.logger.error(f"Fehler beim Erstellen des FAISS Index: {e}")
                self.use_faiss = False
                self.index = None
        else:
            self.logger.info("Verwende NumPy für Vektorsuche")

    def add_documents(self, documents: List[Document]):
        """Füge Dokumente hinzu"""
        self.logger.info(f"Füge {len(documents)} Dokumente hinzu")

        for doc in documents:
            if doc.embedding is not None:
                self.documents.append(doc)

                if self.use_faiss and self.index:
                    self.index.add(np.array([doc.embedding], dtype=np.float32))

        self.logger.info(f"{len(self.documents)} Dokumente im Index")

    def search(self, query_embedding: List[float], k: int = 5) -> List[Document]:
        """Suche nach ähnlichen Dokumenten"""
        if not self.documents:
            return []

        if self.use_faiss and self.index:
            try:
                query_array = np.array([query_embedding], dtype=np.float32)
                distances, indices = self.index.search(query_array, k)

                results = []
                for dist, idx in zip(distances[0], indices[0]):
                    if idx < len(self.documents):
                        results.append((self.documents[idx], dist))

                return [doc for doc, _ in sorted(results, key=lambda x: x[1])]

            except Exception as e:
                self.logger.error(f"Fehler bei FAISS Suche: {e}")

        # Fallback: NumPy
        if not NUMPY_AVAILABLE:
            self.logger.error("NumPy nicht verfügbar")
            return []

        try:
            query_array = np.array(query_embedding)
            similarities = []

            for doc in self.documents:
                if doc.embedding is not None:
                    doc_array = np.array(doc.embedding)
                    similarity = np.dot(query_array, doc_array) / (
                        np.linalg.norm(query_array) * np.linalg.norm(doc_array)
                    )
                    similarities.append((doc, similarity))

            # Sortiere nach Ähnlichkeit
            similarities.sort(key=lambda x: x[1], reverse=True)

            return [doc for doc, _ in similarities[:k]]

        except Exception as e:
            self.logger.error(f"Fehler bei NumPy Suche: {e}")
            return []

    def save(self, path: str):
        """Speichere Vector Store"""
        self.logger.info(f"Speichere Vector Store: {path}")

        try:
            os.makedirs(path, exist_ok=True)

            # Speichere Dokumente
            with open(os.path.join(path, 'documents.json'), 'w', encoding='utf-8') as f:
                documents_data = []
                for doc in self.documents:
                    documents_data.append({
                        'content': doc.content,
                        'metadata': doc.metadata,
                        'embedding': doc.embedding
                    })
                json.dump(documents_data, f, ensure_ascii=False, indent=2)

            # Speichere FAISS Index
            if self.use_faiss and self.index:
                faiss.write_index(self.index, os.path.join(path, 'index.faiss'))

            self.logger.info("Vector Store erfolgreich gespeichert")

        except Exception as e:
            self.logger.error(f"Fehler beim Speichern des Vector Store: {e}")

    def load(self, path: str):
        """Lade Vector Store"""
        self.logger.info(f"Lade Vector Store: {path}")

        try:
            # Lade Dokumente
            with open(os.path.join(path, 'documents.json'), 'r', encoding='utf-8') as f:
                documents_data = json.load(f)

            self.documents = []
            for doc_data in documents_data:
                doc = Document(doc_data['content'], doc_data['metadata'])
                doc.embedding = doc_data['embedding']
                self.documents.append(doc)

            # Lade FAISS Index
            if self.use_faiss and os.path.exists(os.path.join(path, 'index.faiss')):
                self.index = faiss.read_index(os.path.join(path, 'index.faiss'))

            self.logger.info(f"Vector Store erfolgreich geladen ({len(self.documents)} Dokumente)")

        except Exception as e:
            self.logger.error(f"Fehler beim Laden des Vector Store: {e}")


class RAGSystem:
    """RAG System"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.embedding_model = EmbeddingModel(config, logger)
        self.vector_store = VectorStore(config, logger)
        self.timer = Timer()

    def initialize(self) -> bool:
        """Initialisiere RAG System"""
        self.logger.info("Initialisiere RAG System...")

        # Lade Embedding Model
        if not self.embedding_model.load():
            return False

        # Erstelle Vector Index
        self.vector_store.create_index()

        self.logger.info("RAG System erfolgreich initialisiert")
        return True

    def add_documents_from_skill(self, skill_name: str):
        """Füge Dokumente aus einem Skill hinzu"""
        self.logger.info(f"Füge Dokumente aus Skill hinzu: {skill_name}")

        skill_path = Path(self.config.get('paths.skills', './data/skills')) / skill_name

        if not skill_path.exists():
            self.logger.error(f"Skill nicht gefunden: {skill_name}")
            return

        documents = []

        # Lade Entities
        entities_path = skill_path / "entities"
        if entities_path.exists():
            for entity_file in entities_path.glob("*.md"):
                with open(entity_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                doc = Document(
                    content=content,
                    metadata={
                        'source': str(entity_file),
                        'type': 'entity',
                        'skill': skill_name
                    }
                )
                documents.append(doc)

        # Lade Concepts
        concepts_path = skill_path / "concepts"
        if concepts_path.exists():
            for concept_file in concepts_path.glob("*.md"):
                with open(concept_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                doc = Document(
                    content=content,
                    metadata={
                        'source': str(concept_file),
                        'type': 'concept',
                        'skill': skill_name
                    }
                )
                documents.append(doc)

        # Erstelle Embeddings
        if documents:
            self.logger.info(f"Erstelle Embeddings für {len(documents)} Dokumente...")
            texts = [doc.content for doc in documents]
            embeddings = self.embedding_model.encode(texts)

            for doc, embedding in zip(documents, embeddings):
                doc.embedding = embedding

            # Füge Dokumente hinzu
            self.vector_store.add_documents(documents)

            self.logger.info(f"{len(documents)} Dokumente hinzugefügt")

    def retrieve(self, query: str, k: int = 5) -> List[Document]:
        """Retreive relevante Dokumente"""
        self.logger.info(f"Retreive für Query: {query}")

        # Erstelle Query Embedding
        query_embedding = self.embedding_model.encode_single(query)

        # Suche
        with self.timer:
            documents = self.vector_store.search(query_embedding, k)

        self.logger.info(f"{len(documents)} Dokumente in {self.timer.elapsed():.2f}s gefunden")

        return documents

    def generate_context(self, query: str, k: int = 5) -> str:
        """Generiere Kontext aus relevanten Dokumenten"""
        documents = self.retrieve(query, k)

        if not documents:
            return ""

        context_parts = []
        for i, doc in enumerate(documents):
            context_parts.append(f"[Dokument {i+1}]\n{doc.content}\n")

        return "\n".join(context_parts)

    def save(self, path: str):
        """Speichere RAG System"""
        self.logger.info(f"Speichere RAG System: {path}")
        self.vector_store.save(path)

    def load(self, path: str):
        """Lade RAG System"""
        self.logger.info(f"Lade RAG System: {path}")
        self.vector_store.load(path)

    def get_status(self) -> Dict[str, Any]:
        """Hole den Status"""
        return {
            'embedding_model_loaded': self.embedding_model.model is not None,
            'vector_store_size': len(self.vector_store.documents),
            'use_faiss': self.vector_store.use_faiss
        }


class RAGQueryProcessor:
    """Query Processor mit RAG"""

    def __init__(self, config: Config, logger: Logger, rag_system: RAGSystem):
        self.config = config
        self.logger = logger
        self.rag_system = rag_system

    def process(self, query: str, skill: str = None) -> Dict[str, Any]:
        """Verarbeite Query mit RAG"""
        self.logger.info(f"Verarbeite Query mit RAG: {query}")

        # Generiere Kontext
        context = self.rag_system.generate_context(query, k=5)

        # Erstelle Prompt mit Kontext
        if context:
            prompt = f"""Kontext:
{context}

Frage: {query}

Antwort:"""
        else:
            prompt = f"Frage: {query}\n\nAntwort:"

        return {
            'success': True,
            'query': query,
            'context': context,
            'prompt': prompt,
            'skill': skill
        }

"""
AVATARZBRAIN - Knowledge Graph
Knowledge Graph für strukturierte Wissensrepräsentation
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Set, Tuple
from datetime import datetime
import json
import re

try:
    import networkx as nx
    NETWORKX_AVAILABLE = True
except ImportError:
    NETWORKX_AVAILABLE = False

from utils import Config, Logger, Timer


class Entity:
    """Entity im Knowledge Graph"""

    def __init__(self, name: str, entity_type: str, properties: Dict[str, Any] = None):
        self.name = name
        self.entity_type = entity_type
        self.properties = properties or {}
        self.id = f"{entity_type}:{name}"

    def __repr__(self):
        return f"Entity(id={self.id}, type={self.entity_type})"

    def to_dict(self) -> Dict[str, Any]:
        """Konvertiere zu Dict"""
        return {
            'id': self.id,
            'name': self.name,
            'type': self.entity_type,
            'properties': self.properties
        }


class Relation:
    """Relation im Knowledge Graph"""

    def __init__(self, source: str, target: str, relation_type: str, properties: Dict[str, Any] = None):
        self.source = source
        self.target = target
        self.relation_type = relation_type
        self.properties = properties or {}
        self.id = f"{source}:{relation_type}:{target}"

    def __repr__(self):
        return f"Relation(id={self.id}, type={self.relation_type})"

    def to_dict(self) -> Dict[str, Any]:
        """Konvertiere zu Dict"""
        return {
            'id': self.id,
            'source': self.source,
            'target': self.target,
            'type': self.relation_type,
            'properties': self.properties
        }


class KnowledgeGraph:
    """Knowledge Graph"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.entities: Dict[str, Entity] = {}
        self.relations: Dict[str, Relation] = {}
        self.graph = None
        self.timer = Timer()

        if NETWORKX_AVAILABLE:
            self.graph = nx.DiGraph()

    def add_entity(self, entity: Entity):
        """Füge Entity hinzu"""
        self.entities[entity.id] = entity

        if self.graph:
            self.graph.add_node(entity.id, **entity.to_dict())

        self.logger.debug(f"Entity hinzugefügt: {entity.id}")

    def add_relation(self, relation: Relation):
        """Füge Relation hinzu"""
        self.relations[relation.id] = relation

        if self.graph:
            self.graph.add_edge(
                relation.source,
                relation.target,
                **relation.to_dict()
            )

        self.logger.debug(f"Relation hinzugefügt: {relation.id}")

    def get_entity(self, entity_id: str) -> Optional[Entity]:
        """Hole Entity"""
        return self.entities.get(entity_id)

    def get_relation(self, relation_id: str) -> Optional[Relation]:
        """Hole Relation"""
        return self.relations.get(relation_id)

    def find_entities_by_type(self, entity_type: str) -> List[Entity]:
        """Finde Entities nach Typ"""
        return [entity for entity in self.entities.values() if entity.entity_type == entity_type]

    def find_entities_by_name(self, name: str) -> List[Entity]:
        """Finde Entities nach Name"""
        return [entity for entity in self.entities.values() if entity.name == name]

    def find_relations_by_type(self, relation_type: str) -> List[Relation]:
        """Finde Relationen nach Typ"""
        return [relation for relation in self.relations.values() if relation.relation_type == relation_type]

    def get_neighbors(self, entity_id: str) -> List[Entity]:
        """Hole Nachbarn einer Entity"""
        if not self.graph:
            return []

        neighbors = []
        for neighbor_id in self.graph.neighbors(entity_id):
            entity = self.get_entity(neighbor_id)
            if entity:
                neighbors.append(entity)

        return neighbors

    def get_relations(self, entity_id: str) -> List[Relation]:
        """Hole Relationen einer Entity"""
        relations = []

        for relation in self.relations.values():
            if relation.source == entity_id or relation.target == entity_id:
                relations.append(relation)

        return relations

    def find_path(self, source_id: str, target_id: str) -> List[str]:
        """Finde Pfad zwischen zwei Entities"""
        if not self.graph:
            return []

        try:
            path = nx.shortest_path(self.graph, source_id, target_id)
            return path
        except nx.NetworkXNoPath:
            return []

    def find_shortest_paths(self, source_id: str, max_length: int = 3) -> Dict[str, List[str]]:
        """Finde kürzeste Pfade zu allen Entities"""
        if not self.graph:
            return {}

        paths = {}
        lengths = nx.single_source_shortest_path_length(self.graph, source_id, cutoff=max_length)

        for target_id, length in lengths.items():
            if length > 0:
                path = nx.shortest_path(self.graph, source_id, target_id)
                paths[target_id] = path

        return paths

    def get_statistics(self) -> Dict[str, Any]:
        """Hole Statistiken"""
        stats = {
            'entities': len(self.entities),
            'relations': len(self.relations),
            'entity_types': {},
            'relation_types': {}
        }

        # Entity Types
        for entity in self.entities.values():
            entity_type = entity.entity_type
            stats['entity_types'][entity_type] = stats['entity_types'].get(entity_type, 0) + 1

        # Relation Types
        for relation in self.relations.values():
            relation_type = relation.relation_type
            stats['relation_types'][relation_type] = stats['relation_types'].get(relation_type, 0) + 1

        # Graph Statistiken
        if self.graph:
            stats['nodes'] = self.graph.number_of_nodes()
            stats['edges'] = self.graph.number_of_edges()
            stats['density'] = nx.density(self.graph)

            # Connected Components
            if nx.is_directed(self.graph):
                stats['weakly_connected_components'] = nx.number_weakly_connected_components(self.graph)
                stats['strongly_connected_components'] = nx.number_strongly_connected_components(self.graph)
            else:
                stats['connected_components'] = nx.number_connected_components(self.graph)

        return stats

    def visualize(self, output_path: str = None):
        """Visualisiere Knowledge Graph"""
        if not self.graph:
            self.logger.error("Graph nicht verfügbar")
            return

        try:
            import matplotlib.pyplot as plt

            plt.figure(figsize=(12, 8))

            # Layout
            pos = nx.spring_layout(self.graph, k=1, iterations=50)

            # Nodes
            node_colors = []
            for node in self.graph.nodes():
                entity = self.get_entity(node)
                if entity:
                    # Farbe nach Typ
                    colors = {
                        'person': 'red',
                        'organization': 'blue',
                        'location': 'green',
                        'concept': 'purple',
                        'event': 'orange'
                    }
                    node_colors.append(colors.get(entity.entity_type, 'gray'))
                else:
                    node_colors.append('gray')

            nx.draw_networkx_nodes(self.graph, pos, node_color=node_colors, node_size=500)

            # Edges
            nx.draw_networkx_edges(self.graph, pos, alpha=0.5)

            # Labels
            labels = {}
            for node in self.graph.nodes():
                entity = self.get_entity(node)
                if entity:
                    labels[node] = entity.name

            nx.draw_networkx_labels(self.graph, pos, labels, font_size=8)

            plt.title("Knowledge Graph")
            plt.axis('off')

            if output_path:
                plt.savefig(output_path, dpi=300, bbox_inches='tight')
                self.logger.info(f"Graph gespeichert: {output_path}")
            else:
                plt.show()

        except Exception as e:
            self.logger.error(f"Fehler bei Visualisierung: {e}")

    def save(self, path: str):
        """Speichere Knowledge Graph"""
        self.logger.info(f"Speichere Knowledge Graph: {path}")

        try:
            os.makedirs(path, exist_ok=True)

            # Speichere Entities
            entities_data = [entity.to_dict() for entity in self.entities.values()]
            with open(os.path.join(path, 'entities.json'), 'w', encoding='utf-8') as f:
                json.dump(entities_data, f, ensure_ascii=False, indent=2)

            # Speichere Relationen
            relations_data = [relation.to_dict() for relation in self.relations.values()]
            with open(os.path.join(path, 'relations.json'), 'w', encoding='utf-8') as f:
                json.dump(relations_data, f, ensure_ascii=False, indent=2)

            # Speichere Graph
            if self.graph:
                nx.write_gexf(self.graph, os.path.join(path, 'graph.gexf'))

            self.logger.info("Knowledge Graph erfolgreich gespeichert")

        except Exception as e:
            self.logger.error(f"Fehler beim Speichern des Knowledge Graph: {e}")

    def load(self, path: str):
        """Lade Knowledge Graph"""
        self.logger.info(f"Lade Knowledge Graph: {path}")

        try:
            # Lade Entities
            with open(os.path.join(path, 'entities.json'), 'r', encoding='utf-8') as f:
                entities_data = json.load(f)

            for entity_data in entities_data:
                entity = Entity(
                    entity_data['name'],
                    entity_data['type'],
                    entity_data.get('properties', {})
                )
                self.add_entity(entity)

            # Lade Relationen
            with open(os.path.join(path, 'relations.json'), 'r', encoding='utf-8') as f:
                relations_data = json.load(f)

            for relation_data in relations_data:
                relation = Relation(
                    relation_data['source'],
                    relation_data['target'],
                    relation_data['type'],
                    relation_data.get('properties', {})
                )
                self.add_relation(relation)

            # Lade Graph
            if os.path.exists(os.path.join(path, 'graph.gexf')):
                self.graph = nx.read_gexf(os.path.join(path, 'graph.gexf'))

            self.logger.info(f"Knowledge Graph erfolgreich geladen ({len(self.entities)} Entities, {len(self.relations)} Relationen)")

        except Exception as e:
            self.logger.error(f"Fehler beim Laden des Knowledge Graph: {e}")


class SkillKnowledgeGraphBuilder:
    """Builder für Skill Knowledge Graphs"""

    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger

    def build_from_skill(self, skill_name: str) -> KnowledgeGraph:
        """Baue Knowledge Graph aus einem Skill"""
        self.logger.info(f"Baue Knowledge Graph aus Skill: {skill_name}")

        kg = KnowledgeGraph(self.config, self.logger)

        skill_path = Path(self.config.get('paths.skills', './data/skills')) / skill_name

        if not skill_path.exists():
            self.logger.error(f"Skill nicht gefunden: {skill_name}")
            return kg

        # Extrahiere Entities und Relationen aus Markdown-Dateien
        self._extract_from_entities(kg, skill_path / "entities")
        self._extract_from_concepts(kg, skill_path / "concepts")

        self.logger.info(f"Knowledge Graph erstellt: {len(kg.entities)} Entities, {len(kg.relations)} Relationen")

        return kg

    def _extract_from_entities(self, kg: KnowledgeGraph, entities_path: Path):
        """Extrahiere Entities aus Entity-Dateien"""
        if not entities_path.exists():
            return

        for entity_file in entities_path.glob("*.md"):
            with open(entity_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # Extrahiere Entity Name
            entity_name = entity_file.stem

            # Extrahiere Entity Typ aus Content
            entity_type = self._extract_entity_type(content)

            # Extrahiere Properties
            properties = self._extract_properties(content)

            # Erstelle Entity
            entity = Entity(entity_name, entity_type, properties)
            kg.add_entity(entity)

    def _extract_from_concepts(self, kg: KnowledgeGraph, concepts_path: Path):
        """Extrahiere Entities und Relationen aus Concept-Dateien"""
        if not concepts_path.exists():
            return

        for concept_file in concepts_path.glob("*.md"):
            with open(concept_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # Extrahiere Concept Name
            concept_name = concept_file.stem

            # Erstelle Concept Entity
            concept_entity = Entity(concept_name, 'concept', {'content': content})
            kg.add_entity(concept_entity)

            # Extrahiere Relationen
            self._extract_relations(kg, content, concept_name)

    def _extract_entity_type(self, content: str) -> str:
        """Extrahiere Entity Typ aus Content"""
        # Suche nach Typ-Muster
        type_patterns = [
            r'Typ:\s*(\w+)',
            r'Type:\s*(\w+)',
            r'Kategorie:\s*(\w+)',
            r'Category:\s*(\w+)'
        ]

        for pattern in type_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(1).lower()

        return 'entity'

    def _extract_properties(self, content: str) -> Dict[str, Any]:
        """Extrahiere Properties aus Content"""
        properties = {}

        # Extrahiere Schlüssel-Wert-Paare
        patterns = [
            r'(\w+):\s*([^\n]+)',
            r'(\w+)\s*=\s*([^\n]+)'
        ]

        for pattern in patterns:
            matches = re.findall(pattern, content)
            for key, value in matches:
                properties[key.lower()] = value.strip()

        return properties

    def _extract_relations(self, kg: KnowledgeGraph, content: str, source_name: str):
        """Extrahiere Relationen aus Content"""
        # Extrahiere Verweise auf andere Entities
        entity_patterns = [
            r'\[\[([^\]]+)\]\]',  # [[Entity]]
            r'@(\w+)',             # @Entity
            r'#(\w+)'              # #Entity
        ]

        mentioned_entities = set()

        for pattern in entity_patterns:
            matches = re.findall(pattern, content)
            mentioned_entities.update(matches)

        # Erstelle Relationen
        for entity_name in mentioned_entities:
            # Bestimme Relation Typ
            relation_type = self._determine_relation_type(content, entity_name)

            # Erstelle Relation
            source_id = f"concept:{source_name}"
            target_id = f"entity:{entity_name}"

            relation = Relation(source_id, target_id, relation_type)
            kg.add_relation(relation)

    def _determine_relation_type(self, content: str, entity_name: str) -> str:
        """Bestimme Relation Typ"""
        # Heuristische Bestimmung
        if f'ist ein {entity_name}' in content.lower():
            return 'is_a'
        elif f'hat {entity_name}' in content.lower():
            return 'has'
        elif f'gehört zu {entity_name}' in content.lower():
            return 'belongs_to'
        elif f'bezieht sich auf {entity_name}' in content.lower():
            return 'refers_to'
        else:
            return 'related_to'


class KnowledgeGraphQuery:
    """Query für Knowledge Graph"""

    def __init__(self, kg: KnowledgeGraph):
        self.kg = kg

    def query(self, query: str) -> Dict[str, Any]:
        """Führe Query aus"""
        # Extrahiere Entity Namen aus Query
        entity_names = self._extract_entity_names(query)

        results = {
            'query': query,
            'entities': [],
            'relations': [],
            'paths': []
        }

        # Finde Entities
        for entity_name in entity_names:
            entities = self.kg.find_entities_by_name(entity_name)
            results['entities'].extend([entity.to_dict() for entity in entities])

            # Finde Relationen
            for entity in entities:
                relations = self.kg.get_relations(entity.id)
                results['relations'].extend([relation.to_dict() for relation in relations])

                # Finde Pfade
                paths = self.kg.find_shortest_paths(entity.id, max_length=3)
                for target_id, path in paths.items():
                    results['paths'].append({
                        'source': entity.id,
                        'target': target_id,
                        'path': path
                    })

        return results

    def _extract_entity_names(self, query: str) -> List[str]:
        """Extrahiere Entity Namen aus Query"""
        # Einfache Extraktion von Wörtern
        words = re.findall(r'\b\w+\b', query)

        # Filtere Stopwords
        stopwords = {'ist', 'sind', 'hat', 'haben', 'was', 'wie', 'wo', 'wann', 'wer', 'warum'}
        entity_names = [word for word in words if word.lower() not in stopwords and len(word) > 2]

        return entity_names

"""
AVATARZBRAIN - WebSocket Server
WebSocket-basierter Server für Echtzeit-Kommunikation
"""

from fastapi import WebSocket, WebSocketDisconnect
from fastapi import APIRouter
from typing import Dict, Set, Optional
import json
import asyncio
from datetime import datetime
import sys
from pathlib import Path

# Füge src zum Pfad hinzu
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import Config, Logger
from avatarzbrain import AVATARZBRAIN


# WebSocket Router
router = APIRouter()


class ConnectionManager:
    """Manager für WebSocket-Verbindungen"""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.avatar: Optional[AVATARZBRAIN] = None

    async def connect(self, websocket: WebSocket, client_id: str):
        """Verbinde einen Client"""
        await websocket.accept()
        self.active_connections[client_id] = websocket

        # Sende Willkommensnachricht
        await self.send_message(client_id, {
            "type": "connected",
            "message": "Verbunden mit AVATARZBRAIN WebSocket",
            "timestamp": datetime.now().isoformat()
        })

    def disconnect(self, client_id: str):
        """Trenne einen Client"""
        if client_id in self.active_connections:
            del self.active_connections[client_id]

    async def send_message(self, client_id: str, message: dict):
        """Sende eine Nachricht an einen Client"""
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_json(message)
            except Exception as e:
                print(f"Fehler beim Senden an {client_id}: {e}")
                self.disconnect(client_id)

    async def broadcast(self, message: dict):
        """Sende eine Nachricht an alle Clients"""
        for client_id in self.active_connections:
            await self.send_message(client_id, message)

    def set_avatar(self, avatar: AVATARZBRAIN):
        """Setze AVATARZBRAIN instance"""
        self.avatar = avatar


# Global Connection Manager
manager = ConnectionManager()


@router.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket Endpoint"""
    await manager.connect(websocket, client_id)

    try:
        while True:
            # Empfange Nachricht
            data = await websocket.receive_json()

            # Verarbeite Nachricht
            await handle_message(client_id, data)

    except WebSocketDisconnect:
        manager.disconnect(client_id)
        print(f"Client {client_id} getrennt")
    except Exception as e:
        print(f"Fehler bei WebSocket-Verbindung {client_id}: {e}")
        manager.disconnect(client_id)


async def handle_message(client_id: str, data: dict):
    """Verarbeite eingehende Nachrichten"""
    message_type = data.get("type")

    try:
        if message_type == "query":
            # Query verarbeiten
            query = data.get("query")
            skill = data.get("skill")

            if not query:
                await manager.send_message(client_id, {
                    "type": "error",
                    "message": "Keine Query angegeben"
                })
                return

            # Sende Status
            await manager.send_message(client_id, {
                "type": "status",
                "message": "Verarbeite Query...",
                "timestamp": datetime.now().isoformat()
            })

            # Verarbeite Query
            if manager.avatar:
                answer = manager.avatar.query(query, skill=skill)

                await manager.send_message(client_id, {
                    "type": "response",
                    "answer": answer,
                    "query": query,
                    "skill": skill,
                    "timestamp": datetime.now().isoformat()
                })
            else:
                await manager.send_message(client_id, {
                    "type": "error",
                    "message": "AVATARZBRAIN nicht initialisiert"
                })

        elif message_type == "status":
            # Status abrufen
            if manager.avatar:
                status = manager.avatar.status()

                await manager.send_message(client_id, {
                    "type": "status_response",
                    "status": status,
                    "timestamp": datetime.now().isoformat()
                })
            else:
                await manager.send_message(client_id, {
                    "type": "error",
                    "message": "AVATARZBRAIN nicht initialisiert"
                })

        elif message_type == "create_skill":
            # Skill erstellen
            skill_name = data.get("name")

            if not skill_name:
                await manager.send_message(client_id, {
                    "type": "error",
                    "message": "Kein Skill-Name angegeben"
                })
                return

            if manager.avatar:
                manager.avatar.create_skill(skill_name)

                await manager.send_message(client_id, {
                    "type": "skill_created",
                    "skill_name": skill_name,
                    "message": f"Skill '{skill_name}' erstellt",
                    "timestamp": datetime.now().isoformat()
                })
            else:
                await manager.send_message(client_id, {
                    "type": "error",
                    "message": "AVATARZBRAIN nicht initialisiert"
                })

        elif message_type == "list_skills":
            # Skills auflisten
            if manager.avatar:
                skills = manager.avatar._list_skills()

                await manager.send_message(client_id, {
                    "type": "skills_list",
                    "skills": skills,
                    "count": len(skills),
                    "timestamp": datetime.now().isoformat()
                })
            else:
                await manager.send_message(client_id, {
                    "type": "error",
                    "message": "AVATARZBRAIN nicht initialisiert"
                })

        elif message_type == "ping":
            # Ping-Pong
            await manager.send_message(client_id, {
                "type": "pong",
                "timestamp": datetime.now().isoformat()
            })

        else:
            await manager.send_message(client_id, {
                "type": "error",
                "message": f"Unbekannter Nachrichtentyp: {message_type}"
            })

    except Exception as e:
        await manager.send_message(client_id, {
            "type": "error",
            "message": str(e)
        })


# Hilfsfunktionen
def get_connection_manager() -> ConnectionManager:
    """Hole den Connection Manager"""
    return manager


def set_avatar_instance(avatar: AVATARZBRAIN):
    """Setze AVATARZBRAIN instance"""
    manager.set_avatar(avatar)

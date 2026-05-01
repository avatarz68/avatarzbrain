# AVATARZBRAIN - Web Interface Dokumentation

## 🌐 Web Interface

AVATARZBRAIN bietet drei verschiedene Web-Interfaces:

1. **Streamlit Web UI** - Benutzerfreundliche Web-Oberfläche
2. **FastAPI REST API** - RESTful API für Integration
3. **WebSocket Server** - Echtzeit-Kommunikation

## 📦 Installation

### Requirements installieren
```bash
pip install -r requirements_web.txt
```

### Vollständige Installation (inkl. LLM-Unterstützung)
```bash
pip install -r requirements_web.txt
pip install torch torchvision torchaudio transformers accelerate soundfile librosa Pillow
```

## 🚀 Starten

### Alle Services starten
```bash
./start_web.sh
```

### Einzelne Services starten

#### Streamlit Web UI
```bash
streamlit run web_ui.py
```
URL: http://localhost:8501

#### FastAPI REST API
```bash
python3 api.py
```
URL: http://localhost:8000
API Docs: http://localhost:8000/docs

#### WebSocket Server
```bash
python3 -c "
from fastapi import FastAPI
from websocket_server import router, set_avatar_instance
from avatarzbrain import AVATARZBRAIN
import uvicorn

app = FastAPI()
app.include_router(router)

avatar = AVATARZBRAIN()
avatar.initialize_models()
set_avatar_instance(avatar)

uvicorn.run(app, host='0.0.0.0', port=8000)
"
```
URL: ws://localhost:8000/ws/{client_id}

## 💬 Streamlit Web UI

### Features

#### 1. Chat Interface
- Echtzeit-Chat mit AVATARZBRAIN
- Chat-Historie
- Skill-Unterstützung

#### 2. Query Interface
- Erweiterte Query-Verarbeitung
- Skill-Auswahl
- Detaillierte Antworten

#### 3. Vision Interface
- Bild-Upload
- Bild-Analyse
- Query zum Bild

#### 4. Audio Interface
- Audio-Upload
- Speech-to-Text
- Transkription

#### 5. Multimodal Interface
- Kombinierte Bild- und Audio-Verarbeitung
- Multimodale Queries

### Verwendung

1. **Initialisierung**
   - Klicke auf "🚀 Initialisieren" in der Sidebar
   - Warte bis alle Modelle geladen sind

2. **Chat**
   - Gehe zum "💬 Chat" Tab
   - Stelle eine Frage
   - Warte auf die Antwort

3. **Query**
   - Gehe zum "🔍 Query" Tab
   - Gib eine Query ein
   - Wähle optional einen Skill
   - Klicke auf "Query ausführen"

4. **Vision**
   - Gehe zum "👁️ Vision" Tab
   - Lade ein Bild hoch
   - Gib eine Query zum Bild ein
   - Klicke auf "Bild analysieren"

5. **Audio**
   - Gehe zum "🎤 Audio" Tab
   - Lade eine Audio-Datei hoch
   - Klicke auf "Audio transkribieren"

6. **Multimodal**
   - Gehe zum "🎭 Multimodal" Tab
   - Lade optional ein Bild hoch
   - Lade optional eine Audio-Datei hoch
   - Gib eine Query ein
   - Klicke auf "Multimodal verarbeiten"

## 🔌 FastAPI REST API

### Endpoints

#### Root
```http
GET /
```

Response:
```json
{
  "name": "AVATARZBRAIN API",
  "version": "1.0.0",
  "status": "running",
  "timestamp": "2026-05-01T10:00:00"
}
```

#### Health Check
```http
GET /health
```

Response:
```json
{
  "status": "healthy",
  "timestamp": "2026-05-01T10:00:00"
}
```

#### Status
```http
GET /status
```

Response:
```json
{
  "name": "AVATARZBRAIN",
  "version": "1.0.0",
  "models_loaded": {
    "text": true,
    "vision": true,
    "audio": true
  },
  "skills": ["demo-skill", "test-skill"],
  "components": {
    "query_processor": true,
    "research_pipeline": true,
    "multimodal_processor": true
  }
}
```

#### Query
```http
POST /query
Content-Type: application/json

{
  "query": "Was ist AVATARZBRAIN?",
  "skill": "demo-skill"
}
```

Response:
```json
{
  "success": true,
  "answer": "AVATARZBRAIN ist ein lokales Second Brain...",
  "timestamp": "2026-05-01T10:00:00",
  "skill": "demo-skill"
}
```

#### Skill erstellen
```http
POST /skills
Content-Type: application/json

{
  "name": "neuer-skill"
}
```

Response:
```json
{
  "success": true,
  "message": "Skill 'neuer-skill' erstellt",
  "skill_name": "neuer-skill"
}
```

#### Skills auflisten
```http
GET /skills
```

Response:
```json
{
  "success": true,
  "skills": ["demo-skill", "test-skill"],
  "count": 2
}
```

#### Vision
```http
POST /vision
Content-Type: multipart/form-data

image: [file]
query: "Was ist auf diesem Bild zu sehen?"
```

Response:
```json
{
  "success": true,
  "analysis": "Bild-Analyse...",
  "timestamp": "2026-05-01T10:00:00",
  "image_path": "image.png"
}
```

#### Audio
```http
POST /audio
Content-Type: multipart/form-data

audio: [file]
```

Response:
```json
{
  "success": true,
  "transcription": "Transkribierter Text...",
  "timestamp": "2026-05-01T10:00:00",
  "audio_path": "audio.wav"
}
```

#### Multimodal
```http
POST /multimodal
Content-Type: multipart/form-data

image: [file] (optional)
audio: [file] (optional)
query: "Analysiere Bild und Audio"
```

Response:
```json
{
  "success": true,
  "results": {
    "vision": {
      "success": true,
      "analysis": "Bild-Analyse..."
    },
    "audio": {
      "success": true,
      "transcription": "Transkribierter Text..."
    }
  },
  "timestamp": "2026-05-01T10:00:00"
}
```

### API Documentation

Interaktive API-Dokumentation unter:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🔌 WebSocket Server

### Verbindung herstellen

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/my-client-id');

ws.onopen = () => {
  console.log('Verbunden');
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Nachricht:', data);
};

ws.onerror = (error) => {
  console.error('Fehler:', error);
};

ws.onclose = () => {
  console.log('Verbindung getrennt');
};
```

### Nachrichten

#### Query senden
```json
{
  "type": "query",
  "query": "Was ist AVATARZBRAIN?",
  "skill": "demo-skill"
}
```

#### Status abrufen
```json
{
  "type": "status"
}
```

#### Skill erstellen
```json
{
  "type": "create_skill",
  "name": "neuer-skill"
}
```

#### Skills auflisten
```json
{
  "type": "list_skills"
}
```

#### Ping
```json
{
  "type": "ping"
}
```

### Antworten

#### Connected
```json
{
  "type": "connected",
  "message": "Verbunden mit AVATARZBRAIN WebSocket",
  "timestamp": "2026-05-01T10:00:00"
}
```

#### Response
```json
{
  "type": "response",
  "answer": "Antwort...",
  "query": "Was ist AVATARZBRAIN?",
  "skill": "demo-skill",
  "timestamp": "2026-05-01T10:00:00"
}
```

#### Status Response
```json
{
  "type": "status_response",
  "status": {
    "name": "AVATARZBRAIN",
    "version": "1.0.0",
    "models_loaded": {...},
    "skills": [...]
  },
  "timestamp": "2026-05-01T10:00:00"
}
```

#### Skill Created
```json
{
  "type": "skill_created",
  "skill_name": "neuer-skill",
  "message": "Skill 'neuer-skill' erstellt",
  "timestamp": "2026-05-01T10:00:00"
}
```

#### Skills List
```json
{
  "type": "skills_list",
  "skills": ["demo-skill", "test-skill"],
  "count": 2,
  "timestamp": "2026-05-01T10:00:00"
}
```

#### Pong
```json
{
  "type": "pong",
  "timestamp": "2026-05-01T10:00:00"
}
```

#### Error
```json
{
  "type": "error",
  "message": "Fehlerbeschreibung"
}
```

## 🔧 Konfiguration

### Streamlit Konfiguration

Erstelle `.streamlit/config.toml`:
```toml
[theme]
primaryColor = "#F63366"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F0F2F6"
textColor = "#262730"
font = "sans serif"

[server]
port = 8501
enableCORS = false
enableXsrfProtection = false

[browser]
gatherUsageStats = false
```

### FastAPI Konfiguration

Die API-Konfiguration ist in `api.py` enthalten:
- CORS: Alle Origins erlaubt
- Host: 0.0.0.0
- Port: 8000

## 📝 Beispiele

### Python Client

```python
import requests

# Query
response = requests.post('http://localhost:8000/query', json={
    'query': 'Was ist AVATARZBRAIN?'
})
print(response.json())

# Vision
with open('image.png', 'rb') as f:
    response = requests.post('http://localhost:8000/vision', files={
        'image': f
    }, data={
        'query': 'Was ist auf diesem Bild zu sehen?'
    })
print(response.json())

# Audio
with open('audio.wav', 'rb') as f:
    response = requests.post('http://localhost:8000/audio', files={
        'audio': f
    })
print(response.json())
```

### JavaScript Client

```javascript
// REST API
fetch('http://localhost:8000/query', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    query: 'Was ist AVATARZBRAIN?'
  })
})
.then(response => response.json())
.then(data => console.log(data));

// WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/my-client-id');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(data);
};

ws.send(JSON.stringify({
  type: 'query',
  query: 'Was ist AVATARZBRAIN?'
}));
```

## 🎉 Zusammenfassung

Das Web Interface ist vollständig implementiert und bietet:
- ✅ Streamlit Web UI
- ✅ FastAPI REST API
- ✅ WebSocket Server
- ✅ Interaktive API-Dokumentation
- ✅ Chat Interface
- ✅ Vision Interface
- ✅ Audio Interface
- ✅ Multimodal Interface
- ✅ Skill-Management
- ✅ Echtzeit-Kommunikation

## 🔄 Nächste Schritte

### Phase 6: Erweiterte Features
1. Fine-Tuning
2. RAG Integration
3. Knowledge Graph

### Phase 7: Deployment
1. Docker Container
2. Cloud Deployment
3. Monitoring

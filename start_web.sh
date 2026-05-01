#!/bin/bash

# AVATARZBRAIN - Web Interface Start-Skript

echo "╔════════════════════════════════════════════════════════════╗"
echo "║         AVATARZBRAIN - Web Interface Start                 ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Prüfe ob Python installiert ist
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 ist nicht installiert!"
    exit 1
fi

echo "✓ Python 3 gefunden: $(python3 --version)"
echo ""

# Prüfe ob requirements installiert sind
echo "📦 Prüfe Requirements..."
if ! python3 -c "import streamlit" 2>/dev/null; then
    echo "⚠️  Streamlit nicht installiert. Installiere Requirements..."
    pip3 install -r requirements_web.txt
    if [ $? -ne 0 ]; then
        echo "❌ Fehler beim Installieren der Requirements!"
        exit 1
    fi
    echo "✓ Requirements installiert"
else
    echo "✓ Requirements bereits installiert"
fi
echo ""

# Menü
echo "Wähle eine Option:"
echo "  1) Streamlit Web UI"
echo "  2) FastAPI REST API"
echo "  3) WebSocket Server"
echo "  4) Alle Services"
echo "  5) Beenden"
echo ""
read -p "Auswahl [1-5]: " choice

case $choice in
    1)
        echo ""
        echo "🚀 Starte Streamlit Web UI..."
        echo "   URL: http://localhost:8501"
        echo ""
        streamlit run web_ui.py
        ;;
    2)
        echo ""
        echo "🚀 Starte FastAPI REST API..."
        echo "   URL: http://localhost:8000"
        echo "   Docs: http://localhost:8000/docs"
        echo ""
        python3 api.py
        ;;
    3)
        echo ""
        echo "🚀 Starte WebSocket Server..."
        echo "   URL: ws://localhost:8000/ws/{client_id}"
        echo ""
        python3 -c "
from fastapi import FastAPI
from websocket_server import router, set_avatar_instance
from avatarzbrain import AVATARZBRAIN
import uvicorn

app = FastAPI()
app.include_router(router)

# Initialisiere AVATARZBRAIN
avatar = AVATARZBRAIN()
avatar.initialize_models()
set_avatar_instance(avatar)

uvicorn.run(app, host='0.0.0.0', port=8000)
"
        ;;
    4)
        echo ""
        echo "🚀 Starte alle Services..."
        echo ""
        echo "Starte Streamlit Web UI (Port 8501)..."
        streamlit run web_ui.py --server.port 8501 &
        STREAMLIT_PID=$!

        echo "Starte FastAPI REST API (Port 8000)..."
        python3 api.py &
        API_PID=$!

        echo ""
        echo "✓ Alle Services gestartet!"
        echo "  Streamlit: http://localhost:8501"
        echo "  API: http://localhost:8000"
        echo "  API Docs: http://localhost:8000/docs"
        echo ""
        echo "Drücke STRG+C zum Beenden..."

        # Warte auf Prozesse
        wait $STREAMLIT_PID $API_PID
        ;;
    5)
        echo ""
        echo "👋 Beende..."
        exit 0
        ;;
    *)
        echo ""
        echo "❌ Ungültige Auswahl!"
        exit 1
        ;;
esac

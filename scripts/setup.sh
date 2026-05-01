#!/bin/bash

# AVATARZBRAIN - Setup Script
# Initialisiert das Projekt und installiert alle Abhängigkeiten

set -e  # Beende bei Fehlern

echo "=========================================="
echo "AVATARZBRAIN - Setup"
echo "=========================================="
echo ""

# Prüfe Python-Version
echo "Prüfe Python-Version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python-Version: $python_version"

# Prüfe ob Python 3.8 oder höher
if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)"; then
    echo "FEHLER: Python 3.8 oder höher erforderlich"
    exit 1
fi

echo ""

# Erstelle Virtual Environment
echo "Erstelle Virtual Environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "Virtual Environment erstellt"
else
    echo "Virtual Environment existiert bereits"
fi

echo ""

# Aktiviere Virtual Environment
echo "Aktiviere Virtual Environment..."
source venv/bin/activate

echo ""

# Upgrade pip
echo "Upgrade pip..."
pip install --upgrade pip

echo ""

# Installiere Abhängigkeiten
echo "Installiere Abhängigkeiten..."
pip install -r requirements.txt

echo ""

# Erstelle Verzeichnisstruktur
echo "Erstelle Verzeichnisstruktur..."
mkdir -p src models data/{raw,processed} scripts knowledge_base/{skills,shared} logs

echo ""

# Erstelle __init__.py Dateien
echo "Erstelle Python-Module..."
touch src/__init__.py

echo ""

# Prüfe CUDA (optional)
echo "Prüfe CUDA-Unterstützung..."
if command -v nvidia-smi &> /dev/null; then
    echo "CUDA gefunden:"
    nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
else
    echo "Kein CUDA gefunden - wird CPU verwenden"
fi

echo ""

# Erstelle Beispiel-Konfiguration
echo "Erstelle Beispiel-Konfiguration..."
if [ ! -f "config.yaml" ]; then
    echo "config.yaml existiert bereits"
else
    echo "config.yaml erstellt"
fi

echo ""

echo "=========================================="
echo "Setup abgeschlossen!"
echo "=========================================="
echo ""
echo "Nächste Schritte:"
echo "1. Aktiviere das Virtual Environment:"
echo "   source venv/bin/activate"
echo ""
echo "2. Teste die Installation:"
echo "   python -c 'import torch; print(f\"PyTorch: {torch.__version__}\")'"
echo ""
echo "3. Starte AVATARZBRAIN:"
echo "   python src/avatarzbrain.py --help"
echo ""
echo "4. Erstelle deinen ersten Skill:"
echo "   python src/avatarzbrain.py --create-skill test"
echo ""

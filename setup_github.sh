#!/bin/bash
# AVATARZBRAIN - GitHub Setup Script

echo "╔════════════════════════════════════════════════════════════╗"
echo "║         AVATARZBRAIN - GitHub Setup                        ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Prüfe GitHub CLI
if ! command -v gh &> /dev/null; then
    echo "📦 Installiere GitHub CLI..."
    if command -v apt-get &> /dev/null; then
        # Ubuntu/Debian
        sudo apt-get update
        sudo apt-get install -y gh
    elif command -v brew &> /dev/null; then
        # macOS
        brew install gh
    else
        echo "❌ Bitte installieren Sie gh: https://github.com/cli/cli#installation"
        exit 1
    fi
fi

# Authenticate with GitHub
echo "🔐 Authentifiziere mit GitHub..."
gh auth login -h github.com -p https -w

# Repository erstellen
REPO_NAME="avatarzbrain"
echo "📦 Erstelle Repository: $REPO_NAME..."

gh repo create $REPO_NAME --public --source=. --push

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║         ✅ Repository erstellt!                             ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "🌐 Ihr Repository: https://github.com/YOUR_USERNAME/$REPO_NAME"
echo "📦 Klonen Sie es mit: git clone https://github.com/YOUR_USERNAME/$REPO_NAME.git"
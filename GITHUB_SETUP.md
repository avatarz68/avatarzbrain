# AVATARZBRAIN GitHub Setup Guide

## Option 1: GitHub Web Interface (Empfohlen)

1. **Öffne GitHub**: https://github.com/new

2. **Repository erstellen**:
   - Repository Name: `avatarzbrain`
   - Beschreibung: `AVATARZBRAIN - Lokales Second Brain mit 1B Multimodalem LLM`
   - Sichtbarkeit: Public oder Private
   - ❌ NICHT "Add a README" auswählen (wir haben bereits eines)
   - Klicke auf "Create repository"

3. **SSH oder HTTPS URL kopieren**:
   ```
   https://github.com/YOUR_USERNAME/avatarzbrain.git
   # oder
   git@github.com:YOUR_USERNAME/avatarzbrain.git
   ```

4. **Remote hinzufügen und pushen**:
   ```bash
   cd /opt/open-design/AVATARZBRAIN
   
   # Remote hinzufügen (URL ersetzen)
   git remote add origin https://github.com/YOUR_USERNAME/avatarzbrain.git
   # oder mit SSH:
   # git remote add origin git@github.com:YOUR_USERNAME/avatarzbrain.git
   
   # Branch umbenennen
   git branch -M main
   
   # Push!
   git push -u origin main
   ```

## Option 2: GitHub CLI (Terminal)

1. **GitHub CLI installieren**:
   ```bash
   # Ubuntu/Debian
   sudo apt-get update
   sudo apt-get install -y gh
   
   # Oder: https://github.com/cli/cli#installation
   ```

2. **Authentifizieren**:
   ```bash
   gh auth login
   ```

3. **Repository erstellen und pushen**:
   ```bash
   cd /opt/open-design/AVATARZBRAIN
   gh repo create avatarzbrain --public --source=. --push
   ```

## Option 3: GitHub Token (API)

1. **Token erstellen**:
   - Gehe zu: https://github.com/settings/tokens
   - Klicke auf "Generate new token (classic)"
   - Wähle: `repo` Scope
   - Kopiere den Token

2. **Token in Environment Variable speichern**:
   ```bash
   export GITHUB_TOKEN="ghp_xxxxxxxxxxxx"
   ```

3. **Script ausführen**:
   ```bash
   cd /opt/open-design/AVATARZBRAIN
   bash scripts/create_github_repo.sh
   ```

## Nach dem Push

```bash
# Repository URL
echo "🌐 https://github.com/YOUR_USERNAME/avatarzbrain"
echo "📦 Klonen: git clone https://github.com/YOUR_USERNAME/avatarzbrain.git"
```

## GitHub Actions aktivieren

Nach dem Push sollte die CI/CD Pipeline automatisch starten:
- Lint & Type Check
- Unit Tests
- Integration Tests
- Docker Build

Du kannst den Status hier sehen:
```
https://github.com/YOUR_USERNAME/avatarzbrain/actions
```
"""
AVATARZBRAIN - REST API
FastAPI-basierte REST API für AVATARZBRAIN
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import sys
from pathlib import Path
import tempfile
import os
import json
from datetime import datetime

# Füge src zum Pfad hinzu
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import Config, Logger
from avatarzbrain import AVATARZBRAIN


# Pydantic Models
class QueryRequest(BaseModel):
    query: str
    skill: Optional[str] = None


class QueryResponse(BaseModel):
    success: bool
    answer: str
    timestamp: str
    skill: Optional[str] = None


class StatusResponse(BaseModel):
    name: str
    version: str
    models_loaded: Dict[str, bool]
    skills: List[str]
    components: Dict[str, bool]


class SkillCreateRequest(BaseModel):
    name: str


class SkillResponse(BaseModel):
    success: bool
    message: str
    skill_name: str


class VisionRequest(BaseModel):
    query: str


class VisionResponse(BaseModel):
    success: bool
    analysis: str
    timestamp: str
    image_path: str


class AudioResponse(BaseModel):
    success: bool
    transcription: str
    timestamp: str
    audio_path: str


class MultimodalRequest(BaseModel):
    query: str


class MultimodalResponse(BaseModel):
    success: bool
    results: Dict[str, Any]
    timestamp: str


# FastAPI App
app = FastAPI(
    title="AVATARZBRAIN API",
    description="REST API für AVATARZBRAIN - Lokales Second Brain",
    version="1.0.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global AVATARZBRAIN instance
avatar: Optional[AVATARZBRAIN] = None


@app.on_event("startup")
async def startup_event():
    """Startup Event"""
    global avatar
    try:
        avatar = AVATARZBRAIN()
        avatar.initialize_models()
        print("✓ AVATARZBRAIN API gestartet")
    except Exception as e:
        print(f"✗ Fehler beim Starten: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown Event"""
    global avatar
    if avatar:
        print("✓ AVATARZBRAIN API gestoppt")


@app.get("/")
async def root():
    """Root Endpoint"""
    return {
        "name": "AVATARZBRAIN API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/health")
async def health():
    """Health Check"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/status", response_model=StatusResponse)
async def get_status():
    """Hole den Status"""
    if not avatar:
        raise HTTPException(status_code=503, detail="AVATARZBRAIN nicht initialisiert")

    status = avatar.status()

    return StatusResponse(
        name=status['name'],
        version=status['version'],
        models_loaded=status['models_loaded'],
        skills=status['skills'],
        components={
            'query_processor': status.get('query_processor_available', False),
            'research_pipeline': status.get('research_pipeline_available', False),
            'multimodal_processor': status.get('multimodal_processor_available', False)
        }
    )


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """Verarbeite eine Query"""
    if not avatar:
        raise HTTPException(status_code=503, detail="AVATARZBRAIN nicht initialisiert")

    try:
        answer = avatar.query(request.query, skill=request.skill)

        return QueryResponse(
            success=True,
            answer=answer,
            timestamp=datetime.now().isoformat(),
            skill=request.skill
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/skills", response_model=SkillResponse)
async def create_skill(request: SkillCreateRequest):
    """Erstelle einen neuen Skill"""
    if not avatar:
        raise HTTPException(status_code=503, detail="AVATARZBRAIN nicht initialisiert")

    try:
        avatar.create_skill(request.name)

        return SkillResponse(
            success=True,
            message=f"Skill '{request.name}' erstellt",
            skill_name=request.name
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/skills")
async def list_skills():
    """Liste alle Skills auf"""
    if not avatar:
        raise HTTPException(status_code=503, detail="AVATARZBRAIN nicht initialisiert")

    try:
        skills = avatar._list_skills()
        return {
            "success": True,
            "skills": skills,
            "count": len(skills)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/vision", response_model=VisionResponse)
async def analyze_vision(
    image: UploadFile = File(...),
    query: str = Form("Was ist auf diesem Bild zu sehen?")
):
    """Analysiere ein Bild"""
    if not avatar:
        raise HTTPException(status_code=503, detail="AVATARZBRAIN nicht initialisiert")

    try:
        # Speichere Bild temporär
        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
            tmp.write(await image.read())
            tmp_path = tmp.name

        try:
            analysis = avatar.analyze_image(tmp_path, query)

            return VisionResponse(
                success=True,
                analysis=analysis,
                timestamp=datetime.now().isoformat(),
                image_path=image.filename
            )
        finally:
            # Lösche temporäre Datei
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/audio", response_model=AudioResponse)
async def transcribe_audio(audio: UploadFile = File(...)):
    """Transkribiere Audio"""
    if not avatar:
        raise HTTPException(status_code=503, detail="AVATARZBRAIN nicht initialisiert")

    try:
        # Speichere Audio temporär
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
            tmp.write(await audio.read())
            tmp_path = tmp.name

        try:
            transcription = avatar.speech_to_text(tmp_path)

            return AudioResponse(
                success=True,
                transcription=transcription,
                timestamp=datetime.now().isoformat(),
                audio_path=audio.filename
            )
        finally:
            # Lösche temporäre Datei
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/multimodal", response_model=MultimodalResponse)
async def process_multimodal(
    image: Optional[UploadFile] = File(None),
    audio: Optional[UploadFile] = File(None),
    query: str = Form("Analysiere Bild und Audio")
):
    """Verarbeite multimodale Eingaben"""
    if not avatar:
        raise HTTPException(status_code=503, detail="AVATARZBRAIN nicht initialisiert")

    if not image and not audio:
        raise HTTPException(status_code=400, detail="Mindestens eine Datei erforderlich")

    try:
        inputs = {'query': query}

        # Speichere Bild temporär
        if image:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                tmp.write(await image.read())
                inputs['image'] = tmp.name

        # Speichere Audio temporär
        if audio:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
                tmp.write(await audio.read())
                inputs['audio'] = tmp.name

        try:
            results = avatar.multimodal_processor.process_multimodal(inputs)

            return MultimodalResponse(
                success=True,
                results=results,
                timestamp=datetime.now().isoformat()
            )
        finally:
            # Lösche temporäre Dateien
            for key in ['image', 'audio']:
                if key in inputs and os.path.exists(inputs[key]):
                    os.remove(inputs[key])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

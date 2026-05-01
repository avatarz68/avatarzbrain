"""
AVATARZBRAIN - Vision and Audio Demo
Demonstriert Vision und Audio Integration
"""

import sys
from pathlib import Path

# Füge src zum Pfad hinzu
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import Config, Logger
from avatarzbrain import AVATARZBRAIN
from vision_integration import VisionFallback
from audio_integration import AudioFallback


def demo_vision():
    """Demo: Vision Integration"""
    print("=" * 60)
    print("Demo: Vision Integration")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Erstelle AVATARZBRAIN
    avatar = AVATARZBRAIN()
    print(f"\n✓ AVATARZBRAIN initialisiert: {avatar}")

    # Status prüfen
    status = avatar.status()
    print(f"\nStatus:")
    print(f"  Vision-LLM: {'✓' if status['models_loaded'].get('vision_llm') else '✗'}")

    # Test-Bild-Analyse
    print("\n" + "-" * 60)
    print("Test: Bild-Analyse")
    print("-" * 60)

    # Erstelle Test-Bild
    from PIL import Image
    import numpy as np

    test_image_path = "/tmp/test_image.png"
    print(f"\nErstelle Test-Bild: {test_image_path}")

    # Erstelle einfaches Test-Bild
    img_array = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    test_image = Image.fromarray(img_array)
    test_image.save(test_image_path)

    print(f"✓ Test-Bild erstellt")

    # Analysiere Bild
    query = "Was ist auf diesem Bild zu sehen?"
    print(f"\nQuery: {query}")

    answer = avatar.analyze_image(test_image_path, query)
    print(f"\nAntwort:\n{answer}")

    # Cleanup
    import os
    if os.path.exists(test_image_path):
        os.remove(test_image_path)
        print(f"\n✓ Test-Bild gelöscht")


def demo_audio():
    """Demo: Audio Integration"""
    print("\n" + "=" * 60)
    print("Demo: Audio Integration")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Erstelle AVATARZBRAIN
    avatar = AVATARZBRAIN()
    print(f"\n✓ AVATARZBRAIN initialisiert: {avatar}")

    # Status prüfen
    status = avatar.status()
    print(f"\nStatus:")
    print(f"  Audio: {'✓' if status['models_loaded'].get('audio') else '✗'}")

    # Test-Speech-to-Text
    print("\n" + "-" * 60)
    print("Test: Speech-to-Text")
    print("-" * 60)

    # Erstelle Test-Audio
    test_audio_path = "/tmp/test_audio.wav"
    print(f"\nErstelle Test-Audio: {test_audio_path}")

    try:
        import wave
        import numpy as np

        # Erstelle einfaches Test-Audio
        sample_rate = 16000
        duration = 1.0  # 1 Sekunde
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        audio_data = np.sin(2 * np.pi * 440 * t)  # 440 Hz Ton

        # Konvertiere zu 16-bit PCM
        audio_data = (audio_data * 32767).astype(np.int16)

        # Speichere als WAV
        with wave.open(test_audio_path, 'w') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data.tobytes())

        print(f"✓ Test-Audio erstellt")

        # Transkribiere Audio
        print(f"\nTranskribiere Audio...")

        transcription = avatar.speech_to_text(test_audio_path)
        print(f"\nTranskription:\n{transcription}")

        # Cleanup
        import os
        if os.path.exists(test_audio_path):
            os.remove(test_audio_path)
            print(f"\n✓ Test-Audio gelöscht")

    except Exception as e:
        print(f"\n✗ Test-Audio konnte nicht erstellt werden: {e}")
        print("Installieren Sie numpy und wave für Audio-Tests")


def demo_multimodal():
    """Demo: Multimodale Verarbeitung"""
    print("\n" + "=" * 60)
    print("Demo: Multimodale Verarbeitung")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Erstelle AVATARZBRAIN
    avatar = AVATARZBRAIN()
    avatar.initialize_models()

    print(f"\n✓ AVATARZBRAIN mit allen Modellen initialisiert")

    # Status prüfen
    status = avatar.status()
    print(f"\nStatus:")
    print(f"  Text-LLM: {'✓' if status['models_loaded'].get('text') else '✗'}")
    print(f"  Vision-LLM: {'✓' if status['models_loaded'].get('vision_llm') else '✗'}")
    print(f"  Audio: {'✓' if status['models_loaded'].get('audio') else '✗'}")
    print(f"  Multimodal Processor: {'✓' if status.get('multimodal_processor_available') else '✗'}")

    # Multimodale Query
    print("\n" + "-" * 60)
    print("Test: Multimodale Query")
    print("-" * 60)

    # Erstelle Test-Bild und Audio
    from PIL import Image
    import numpy as np
    import wave
    import os

    test_image_path = "/tmp/test_multimodal_image.png"
    test_audio_path = "/tmp/test_multimodal_audio.wav"

    print(f"\nErstelle Test-Bild: {test_image_path}")
    img_array = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    test_image = Image.fromarray(img_array)
    test_image.save(test_image_path)
    print(f"✓ Test-Bild erstellt")

    print(f"\nErstelle Test-Audio: {test_audio_path}")
    sample_rate = 16000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    audio_data = np.sin(2 * np.pi * 440 * t)
    audio_data = (audio_data * 32767).astype(np.int16)

    with wave.open(test_audio_path, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data.tobytes())
    print(f"✓ Test-Audio erstellt")

    # Verarbeite multimodal
    print(f"\nVerarbeite multimodale Eingaben...")

    if avatar.multimodal_processor:
        inputs = {
            'image': test_image_path,
            'query': 'Was ist auf diesem Bild zu sehen?',
            'audio': test_audio_path
        }

        results = avatar.multimodal_processor.process_multimodal(inputs)

        print(f"\nErgebnisse:")
        if 'vision' in results:
            print(f"  Vision: {results['vision']['success']}")
            if results['vision']['success']:
                print(f"  Analyse: {results['vision']['analysis'][:100]}...")

        if 'audio' in results:
            print(f"  Audio: {results['audio']['success']}")
            if results['audio']['success']:
                print(f"  Transkription: {results['audio']['transcription'][:100]}...")

    # Cleanup
    for path in [test_image_path, test_audio_path]:
        if os.path.exists(path):
            os.remove(path)
            print(f"\n✓ {path} gelöscht")


def demo_fallback():
    """Demo: Fallback ohne PyTorch"""
    print("\n" + "=" * 60)
    print("Demo: Fallback ohne PyTorch")
    print("=" * 60)

    config = Config()
    logger = Logger(config)

    # Vision Fallback
    print("\n" + "-" * 60)
    print("Vision Fallback")
    print("-" * 60)

    vision_fallback = VisionFallback(logger)

    # Erstelle Test-Bild
    from PIL import Image
    import numpy as np
    import os

    test_image_path = "/tmp/test_fallback_image.png"
    img_array = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    test_image = Image.fromarray(img_array)
    test_image.save(test_image_path)

    print(f"\nAnalysiere Bild mit Fallback: {test_image_path}")
    result = vision_fallback.analyze_image(test_image_path, "Was ist das?")

    if result['success']:
        print(f"\n✓ Fallback erfolgreich")
        print(f"\nAnalyse:\n{result['analysis']}")

    # Audio Fallback
    print("\n" + "-" * 60)
    print("Audio Fallback")
    print("-" * 60)

    audio_fallback = AudioFallback(logger)

    # Erstelle Test-Audio
    test_audio_path = "/tmp/test_fallback_audio.wav"
    sample_rate = 16000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    audio_data = np.sin(2 * np.pi * 440 * t)
    audio_data = (audio_data * 32767).astype(np.int16)

    import wave
    with wave.open(test_audio_path, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data.tobytes())

    print(f"\nTranskribiere Audio mit Fallback: {test_audio_path}")
    result = audio_fallback.transcribe_audio(test_audio_path)

    if result['success']:
        print(f"\n✓ Fallback erfolgreich")
        print(f"\nTranskription:\n{result['transcription']}")

    # Cleanup
    for path in [test_image_path, test_audio_path]:
        if os.path.exists(path):
            os.remove(path)
            print(f"\n✓ {path} gelöscht")


def main():
    """Führe alle Demos durch"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 18 + "AVATARZBRAIN - Vision & Audio Demo" + " " * 18 + "║")
    print("╚" + "=" * 58 + "╝")
    print("\n")

    demos = [
        demo_vision,
        demo_audio,
        demo_multimodal,
        demo_fallback
    ]

    for demo in demos:
        try:
            demo()
        except Exception as e:
            print(f"\n✗ Demo fehlgeschlagen mit Exception: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 60)
    print("Alle Demos abgeschlossen!")
    print("=" * 60)


if __name__ == "__main__":
    main()

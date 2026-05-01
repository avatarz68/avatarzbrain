"""
AVATARZBRAIN - Web Interface
Streamlit-basierte Web-UI für AVATARZBRAIN
"""

import streamlit as st
import sys
from pathlib import Path
import time
from datetime import datetime

# Füge src zum Pfad hinzu
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils import Config, Logger
from avatarzbrain import AVATARZBRAIN


def init_session_state():
    """Initialisiere Session State"""
    if 'avatar' not in st.session_state:
        st.session_state.avatar = None
    if 'initialized' not in st.session_state:
        st.session_state.initialized = False
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    if 'current_skill' not in st.session_state:
        st.session_state.current_skill = None


def initialize_avatar():
    """Initialisiere AVATARZBRAIN"""
    if st.session_state.avatar is None:
        with st.spinner("Initialisiere AVATARZBRAIN..."):
            try:
                avatar = AVATARZBRAIN()
                avatar.initialize_models()
                st.session_state.avatar = avatar
                st.session_state.initialized = True
                st.success("✓ AVATARZBRAIN erfolgreich initialisiert!")
                return True
            except Exception as e:
                st.error(f"✗ Fehler bei der Initialisierung: {e}")
                return False
    return True


def get_status():
    """Hole den Status"""
    if st.session_state.avatar:
        return st.session_state.avatar.status()
    return None


def render_sidebar():
    """Rendere Sidebar"""
    with st.sidebar:
        st.title("🧠 AVATARZBRAIN")
        st.markdown("---")

        # Initialisierung
        if not st.session_state.initialized:
            if st.button("🚀 Initialisieren", type="primary"):
                initialize_avatar()
        else:
            st.success("✓ Initialisiert")

        st.markdown("---")

        # Status
        if st.session_state.initialized:
            status = get_status()

            st.subheader("📊 Status")
            st.write(f"**Name:** {status['name']}")
            st.write(f"**Version:** {status['version']}")

            st.markdown("**Modelle:**")
            for model, loaded in status['models_loaded'].items():
                icon = "✓" if loaded else "✗"
                st.write(f"  {icon} {model}")

            st.markdown("**Komponenten:**")
            st.write(f"  {'✓' if status.get('query_processor_available') else '✗'} Query Processor")
            st.write(f"  {'✓' if status.get('research_pipeline_available') else '✗'} Research Pipeline")
            st.write(f"  {'✓' if status.get('multimodal_processor_available') else '✗'} Multimodal Processor")

            st.markdown("---")

            # Skills
            st.subheader("📚 Skills")
            skills = status['skills']
            if skills:
                selected_skill = st.selectbox(
                    "Skill auswählen",
                    ["Kein Skill"] + skills,
                    index=0
                )
                if selected_skill != "Kein Skill":
                    st.session_state.current_skill = selected_skill
                else:
                    st.session_state.current_skill = None
            else:
                st.info("Keine Skills vorhanden")

            st.markdown("---")

            # Neuer Skill
            st.subheader("➕ Neuer Skill")
            new_skill_name = st.text_input("Skill Name")
            if st.button("Skill erstellen"):
                if new_skill_name:
                    try:
                        st.session_state.avatar.create_skill(new_skill_name)
                        st.success(f"✓ Skill '{new_skill_name}' erstellt!")
                        time.sleep(1)
                        st.rerun()
                    except Exception as e:
                        st.error(f"✗ Fehler: {e}")

            st.markdown("---")

            # Chat History
            st.subheader("💬 Chat History")
            if st.button("Chat leeren"):
                st.session_state.chat_history = []
                st.success("✓ Chat geleert!")


def render_chat():
    """Rendere Chat Interface"""
    st.subheader("💬 Chat")

    # Chat History anzeigen
    chat_container = st.container()
    with chat_container:
        for i, message in enumerate(st.session_state.chat_history):
            if message['role'] == 'user':
                st.chat_message("user").write(message['content'])
            else:
                st.chat_message("assistant").write(message['content'])

    # Neue Nachricht
    if prompt := st.chat_input("Stelle eine Frage..."):
        # User Nachricht
        st.session_state.chat_history.append({
            'role': 'user',
            'content': prompt,
            'timestamp': datetime.now()
        })

        # Assistant Antwort
        with st.chat_message("user"):
            st.write(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Denke nach..."):
                try:
                    if st.session_state.avatar:
                        answer = st.session_state.avatar.query(
                            prompt,
                            skill=st.session_state.current_skill
                        )
                        st.write(answer)

                        st.session_state.chat_history.append({
                            'role': 'assistant',
                            'content': answer,
                            'timestamp': datetime.now()
                        })
                    else:
                        st.error("Bitte initialisiere AVATARZBRAIN zuerst!")
                except Exception as e:
                    st.error(f"Fehler: {e}")


def render_query():
    """Rendere Query Interface"""
    st.subheader("🔍 Query")

    query = st.text_area("Query", height=100)
    skill = st.selectbox(
        "Skill",
        ["Kein Skill"] + (st.session_state.avatar._list_skills() if st.session_state.avatar else []),
        index=0
    )

    if st.button("Query ausführen", type="primary"):
        if query:
            with st.spinner("Verarbeite Query..."):
                try:
                    if st.session_state.avatar:
                        skill_name = skill if skill != "Kein Skill" else None
                        answer = st.session_state.avatar.query(query, skill=skill_name)

                        st.markdown("### Antwort")
                        st.markdown(answer)
                    else:
                        st.error("Bitte initialisiere AVATARZBRAIN zuerst!")
                except Exception as e:
                    st.error(f"Fehler: {e}")


def render_vision():
    """Rendere Vision Interface"""
    st.subheader("👁️ Vision")

    uploaded_file = st.file_uploader(
        "Bild hochladen",
        type=['png', 'jpg', 'jpeg', 'gif', 'webp']
    )

    if uploaded_file:
        # Bild anzeigen
        st.image(uploaded_file, caption="Hochgeladenes Bild", use_column_width=True)

        query = st.text_input("Query zum Bild", "Was ist auf diesem Bild zu sehen?")

        if st.button("Bild analysieren", type="primary"):
            with st.spinner("Analysiere Bild..."):
                try:
                    if st.session_state.avatar:
                        # Speichere Bild temporär
                        import tempfile
                        import os

                        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                            tmp.write(uploaded_file.getvalue())
                            tmp_path = tmp.name

                        try:
                            answer = st.session_state.avatar.analyze_image(tmp_path, query)

                            st.markdown("### Analyse")
                            st.markdown(answer)
                        finally:
                            # Lösche temporäre Datei
                            if os.path.exists(tmp_path):
                                os.remove(tmp_path)
                    else:
                        st.error("Bitte initialisiere AVATARZBRAIN zuerst!")
                except Exception as e:
                    st.error(f"Fehler: {e}")


def render_audio():
    """Rendere Audio Interface"""
    st.subheader("🎤 Audio")

    uploaded_file = st.file_uploader(
        "Audio hochladen",
        type=['wav', 'mp3', 'ogg', 'flac']
    )

    if uploaded_file:
        # Audio-Info
        st.info(f"Datei: {uploaded_file.name}")
        st.audio(uploaded_file)

        if st.button("Audio transkribieren", type="primary"):
            with st.spinner("Transkribiere Audio..."):
                try:
                    if st.session_state.avatar:
                        # Speichere Audio temporär
                        import tempfile
                        import os

                        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
                            tmp.write(uploaded_file.getvalue())
                            tmp_path = tmp.name

                        try:
                            transcription = st.session_state.avatar.speech_to_text(tmp_path)

                            st.markdown("### Transkription")
                            st.markdown(transcription)
                        finally:
                            # Lösche temporäre Datei
                            if os.path.exists(tmp_path):
                                os.remove(tmp_path)
                    else:
                        st.error("Bitte initialisiere AVATARZBRAIN zuerst!")
                except Exception as e:
                    st.error(f"Fehler: {e}")


def render_multimodal():
    """Rendere Multimodal Interface"""
    st.subheader("🎭 Multimodal")

    col1, col2 = st.columns(2)

    with col1:
        uploaded_image = st.file_uploader(
            "Bild hochladen",
            type=['png', 'jpg', 'jpeg', 'gif', 'webp'],
            key="multimodal_image"
        )

    with col2:
        uploaded_audio = st.file_uploader(
            "Audio hochladen",
            type=['wav', 'mp3', 'ogg', 'flac'],
            key="multimodal_audio"
        )

    query = st.text_input("Query", "Analysiere Bild und Audio")

    if st.button("Multimodal verarbeiten", type="primary"):
        if uploaded_image or uploaded_audio:
            with st.spinner("Verarbeite multimodal..."):
                try:
                    if st.session_state.avatar and st.session_state.avatar.multimodal_processor:
                        import tempfile
                        import os

                        inputs = {}

                        if uploaded_image:
                            with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                                tmp.write(uploaded_image.getvalue())
                                inputs['image'] = tmp.name

                        if uploaded_audio:
                            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
                                tmp.write(uploaded_audio.getvalue())
                                inputs['audio'] = tmp.name

                        inputs['query'] = query

                        try:
                            results = st.session_state.avatar.multimodal_processor.process_multimodal(inputs)

                            st.markdown("### Ergebnisse")

                            if 'vision' in results:
                                st.markdown("#### Vision")
                                if results['vision']['success']:
                                    st.markdown(results['vision']['analysis'])
                                else:
                                    st.error(results['vision'].get('message', 'Fehler'))

                            if 'audio' in results:
                                st.markdown("#### Audio")
                                if results['audio']['success']:
                                    st.markdown(results['audio']['transcription'])
                                else:
                                    st.error(results['audio'].get('message', 'Fehler'))

                        finally:
                            # Lösche temporäre Dateien
                            for key in ['image', 'audio']:
                                if key in inputs and os.path.exists(inputs[key]):
                                    os.remove(inputs[key])
                    else:
                        st.error("Bitte initialisiere AVATARZBRAIN zuerst!")
                except Exception as e:
                    st.error(f"Fehler: {e}")
        else:
            st.warning("Bitte mindestens eine Datei hochladen!")


def main():
    """Main-Funktion"""
    st.set_page_config(
        page_title="AVATARZBRAIN",
        page_icon="🧠",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Initialisiere Session State
    init_session_state()

    # Sidebar
    render_sidebar()

    # Main Content
    st.title("🧠 AVATARZBRAIN - Lokales Second Brain")

    if not st.session_state.initialized:
        st.info("👋 Willkommen! Bitte initialisiere AVATARZBRAIN in der Sidebar.")
        return

    # Tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["💬 Chat", "🔍 Query", "👁️ Vision", "🎤 Audio", "🎭 Multimodal"])

    with tab1:
        render_chat()

    with tab2:
        render_query()

    with tab3:
        render_vision()

    with tab4:
        render_audio()

    with tab5:
        render_multimodal()


if __name__ == "__main__":
    main()

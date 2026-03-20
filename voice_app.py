import streamlit as st
import os
import json
import time
from pathlib import Path
import torch
from TTS.api import TTS

# --- Configuration ---
WAV_OUTPUT_DIR = Path("data/generated_audio")
HISTORY_FILE = Path("data/history.json")
FAVORITES_FILE = Path("data/favorites.json")

# Ensure directories exist
WAV_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
Path("data").mkdir(parents=True, exist_ok=True)

# --- App State & Data Loading ---
def load_json(file_path):
    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

if "history" not in st.session_state:
    st.session_state.history = load_json(HISTORY_FILE)

if "favorites" not in st.session_state:
    st.session_state.favorites = load_json(FAVORITES_FILE)

# --- Model Loading (Cached) ---
@st.cache_resource
def load_tts_model(model_name_or_path, is_custom=False):
    # Using Coqui TTS (XTTS v2 is common for voice cloning)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    
    if is_custom:
        # For custom models, model_name_or_path is the directory containing config.json
        config_path = os.path.join(model_name_or_path, "config.json")
        return TTS(model_path=model_name_or_path, config_path=config_path, gpu=(device=="cuda"))
    else:
        # We specify the model name. For voice cloning, "tts_models/multilingual/multi-dataset/xtts_v2" is standard.
        return TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)

# --- UI Layout ---
st.set_page_config(page_title="Antigravity TTS", page_icon="🎙️", layout="wide")

st.title("🎙️ VoiceCloneProject: TTS Web App")
st.markdown("Generate human-like speech using voice cloning features.")

# Sidebar Settings
with st.sidebar:
    st.header("⚙️ Synthesis Settings")
    
    # Model Selection
    st.subheader("🤖 Model Selection")
    model_type = st.radio("Model Type", ["Base Model (XTTS v2)", "Custom Fine-tuned Model"])
    
    selected_model_path = "tts_models/multilingual/multi-dataset/xtts_v2"
    is_custom = False
    
    if model_type == "Custom Fine-tuned Model":
        custom_root = Path("models/custom_tts/run/training")
        if custom_root.exists():
            runs = [d for d in custom_root.iterdir() if d.is_dir()]
            if runs:
                selected_run = st.selectbox("Select Training Run", options=runs, format_func=lambda x: x.name)
                selected_model_path = str(selected_run)
                is_custom = True
                st.info(f"Using model from: {selected_run.name}")
            else:
                st.warning("No custom training runs found in `models/custom_tts/run/training`.")
        else:
            st.warning("Custom model directory not found.")

    st.divider()
    st.subheader("🎙️ Voice Settings")
    # Speaker Selection (Look for wav files in a specific directory or use a default)
    ref_dir = Path("data/raw")
    available_refs = list(ref_dir.glob("*.wav"))
    
    if available_refs:
        speaker_wav = st.selectbox(
            "Select Reference Voice (Voice Cloning Source)",
            options=available_refs,
            format_func=lambda x: x.name
        )
    else:
        st.warning("No reference .wav files found in `corpus_dir`.")
        speaker_wav = None

    language = st.selectbox("Text Language", ["ja", "en", "zh-cn"], index=0)
    
    st.divider()
    if st.button("Clear History"):
        st.session_state.history = []
        save_json(HISTORY_FILE, [])
        st.rerun()

# Main Interaction Area
tabs = st.tabs(["🚀 Generate", "📜 History", "⭐ Favorites"])

with tabs[0]:
    default_text = "こんにちは、これはテストです。音声合成の性能を確認しています。"
    text_input = st.text_area("Target Text", value=default_text, placeholder="ここに読み上げたいテキストを入力してください...", height=150)
    
    col1, col2 = st.columns([1, 4])
    with col1:
        generate_btn = st.button("Generate Audio", type="primary", use_container_width=True)
    
    if generate_btn:
        if not text_input:
            st.error("Please enter some text.")
        elif not speaker_wav:
            st.error("Please select a reference voice.")
        else:
            with st.spinner("🚀 Generating high-quality audio..."):
                try:
                    tts = load_tts_model(selected_model_path, is_custom=is_custom)
                    
                    # Generate filename based on timestamp
                    timestamp = int(time.time())
                    output_filename = f"output_{timestamp}.wav"
                    output_path = WAV_OUTPUT_DIR / output_filename
                    
                    # TTS Generation
                    tts.tts_to_file(
                        text=text_input,
                        speaker_wav=str(speaker_wav),
                        language=language,
                        file_path=str(output_path)
                    )
                    
                    # Success
                    st.success("Generation complete!")
                    st.audio(str(output_path))
                    
                    # Save to history
                    entry = {
                        "id": timestamp,
                        "text": text_input,
                        "path": str(output_path),
                        "speaker": speaker_wav.name,
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                    }
                    st.session_state.history.insert(0, entry)
                    save_json(HISTORY_FILE, st.session_state.history)
                    
                except Exception as e:
                    st.error(f"Error during generation: {e}")

with tabs[1]:
    if not st.session_state.history:
        st.info("No history yet. Start generating!")
    else:
        for item in st.session_state.history:
            with st.expander(f"{item['timestamp']} - {item['text'][:30]}..."):
                st.write(f"**Text:** {item['text']}")
                st.write(f"**Speaker:** {item['speaker']}")
                if os.path.exists(item['path']):
                    st.audio(item['path'])
                else:
                    st.error("Audio file deleted or moved.")
                
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Add to Favorites", key=f"fav_{item['id']}"):
                        if item not in st.session_state.favorites:
                            st.session_state.favorites.insert(0, item)
                            save_json(FAVORITES_FILE, st.session_state.favorites)
                            st.toast("Added to favorites!")
                with c2:
                    if st.button("Delete", key=f"del_{item['id']}"):
                        st.session_state.history = [i for i in st.session_state.history if i['id'] != item['id']]
                        save_json(HISTORY_FILE, st.session_state.history)
                        st.rerun()

with tabs[2]:
    if not st.session_state.favorites:
        st.info("Your favorites will appear here.")
    else:
        for item in st.session_state.favorites:
            with st.expander(f"{item['text'][:50]}..."):
                st.write(f"**Text:** {item['text']}")
                if os.path.exists(item['path']):
                    st.audio(item['path'])
                
                if st.button("Remove from Favorites", key=f"rem_{item['id']}"):
                    st.session_state.favorites = [i for i in st.session_state.favorites if i['id'] != item['id']]
                    save_json(FAVORITES_FILE, st.session_state.favorites)
                    st.rerun()

# Styling
st.markdown("""
<style>
    .stMain {
        background: #f8f9fa;
    }
    .stButton>button {
        border-radius: 8px;
    }
    .stTextArea>div>div>textarea {
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)

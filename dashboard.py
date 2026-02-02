import streamlit as st
import sys
import os
from pathlib import Path
from main import VideoCreator
from providers import get_voice_provider
import time
import copy

# Set page config
st.set_page_config(
    page_title="Automated YouTube Creator",
    page_icon="🎬",
    layout="wide"
)

# Title
st.title("🎬 Automated YouTube Video Creator")

# Initialize Creator
@st.cache_resource
def get_creator():
    return VideoCreator("config.json")

try:
    creator = get_creator()
except Exception as e:
    st.error(f"Failed to initialize VideoCreator: {e}")
    st.stop()

# Sidebar - Configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    st.subheader("Providers")
    st.info(f"AI: {type(creator.ai).__name__}")
    st.info(f"Voice: {type(creator.voice).__name__}")
    st.info(f"Media: {type(creator.media).__name__}")
    st.info(f"Image: {type(creator.image).__name__}")
    st.info(f"Research: {type(creator.research).__name__}")
    
    st.divider()
    
    # Recent Videos
    st.subheader("📂 Output Folder")
    if st.button("Open Output Folder"):
        os.startfile(os.path.abspath("output"))

# Main Content
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Create New Video")
    
    st.subheader("Config")
    
    # Define Voice Options
    VOICE_OPTIONS = [ 
        ("Coqui XTTS - Claribel (Female, Warm)", "coqui:Claribel Dervla"),
        ("Coqui XTTS - Daisy (Female, Clear)", "coqui:Daisy Studious"),
        ("Coqui XTTS - Gracie (Female, Bright)", "coqui:Gracie Wise"),
        ("Coqui XTTS - Tammie (Female, Soft)", "coqui:Tammie Ema"),
        ("Coqui XTTS - Alison (Female, Professional)", "coqui:Alison Dietlinde"),
        ("Coqui XTTS - Ana (Female, Spanish accent)", "coqui:Ana Florence"),
        ("Coqui XTTS - Annmarie (Female, Southern)", "coqui:Annmarie Nele"),
        ("Coqui XTTS - Asya (Female, Russian accent)", "coqui:Asya Anara"),
        ("Coqui XTTS - Brenda (Female, Mature)", "coqui:Brenda Stern"),
        ("Coqui XTTS - Gitta (Female, German accent)", "coqui:Gitta Nikolina"),
        ("Coqui XTTS - Henriette (Female, French accent)", "coqui:Henriette Udarci"),
        ("Coqui XTTS - Sofia (Female, Italian accent)", "coqui:Sofia Hellen"),
        ("Coqui XTTS - Tammy (Female, British)", "coqui:Tammy Grit"),
        ("Coqui XTTS - Tanja (Female, Nordic)", "coqui:Tanja Adelina"),
        ("Coqui XTTS - Vjollca (Female, Eastern European)", "coqui:Vjollca Johnnie"),
        ("Coqui XTTS - Andrew (Male, Deep)", "coqui:Andrew Chipper"),
        ("Coqui XTTS - Badr (Male, Arabic accent)", "coqui:Badr Odhiambo"),
        ("Coqui XTTS - Dionisio (Male, Spanish accent)", "coqui:Dionisio Schuyler"),
        ("Coqui XTTS - Royston (Male, British)", "coqui:Royston Min"),
        ("Coqui XTTS - Viktor (Male, Russian accent)", "coqui:Viktor Eka"),
        ("Coqui XTTS - Abrahan (Male, Latino)", "coqui:Abrahan Mack"),
        ("Coqui XTTS - Adde (Male, Nordic)", "coqui:Adde Michal"),
        ("Coqui XTTS - Baldur (Male, Icelandic)", "coqui:Baldur Sansen"),
        ("Coqui XTTS - Craig (Male, Australian)", "coqui:Craig Gutsy"),
        ("Coqui XTTS - Damien (Male, Irish)", "coqui:Damien Black"),
        ("Coqui XTTS - Gilberto (Male, Brazilian)", "coqui:Gilberto Mathias"),
        ("Coqui XTTS - Ilkin (Male, Turkish)", "coqui:Ilkin Urbano"),
        ("Coqui XTTS - Kazuhiko (Male, Japanese accent)", "coqui:Kazuhiko Atallah"),
        ("Coqui XTTS - Ludvig (Male, Swedish)", "coqui:Ludvig Milivoj"),
        ("Coqui XTTS - Suad (Male, Middle Eastern)", "coqui:Suad Qasim"),
        ("Coqui XTTS - Torcull (Male, Scottish)", "coqui:Torcull Diarmuid"),
        ("Coqui XTTS - Uta (Male, German accent)", "coqui:Uta Obando"),
        ("Coqui XTTS - Wulf (Male, Nordic)", "coqui:Wulf Carlevaro"),
        ("Coqui XTTS - Zacharie (Male, French)", "coqui:Zacharie Aimilios"),
        ("🎤 Clone My Voice (Upload Audio)", "coqui:clone"),
        ("ElevenLabs - Adam (Male, Deep)", "pNInz6obpgDQGcFmaJgB"),
        ("ElevenLabs - Rachel (Female, Clear)", "21m00Tcm4TlvDq8ikWAM"),
        ("ElevenLabs - Antoni (Male, Energetic)", "ErXwobaYiN019PkySvjV"),
        ("ElevenLabs - Josh (Male, Deep)", "TxGEqnHWrfWFTfGW9XjX"),
        ("ElevenLabs - Nicole (Female, Whisper)", "piTKgcLEGmPE4e6mEKli"),
        ("Piper - Ryan (Male, High)", "en_US-ryan-high.onnx"),
        ("Piper - Lessac (Female, High)", "en_US-lessac-high.onnx"),
        ("Piper - Lessac (Female, Medium)", "en_US-lessac-medium.onnx"),
        ("Piper - Amy (Female, Medium)", "en_US-amy-medium.onnx"),
        ("Piper - Danny (Male, Low)", "en_US-danny-low.onnx"),
        ("Piper - Kathleen (Female, Low)", "en_US-kathleen-low.onnx"),
        ("Piper - Joe (Male, Medium)", "en_US-joe-medium.onnx"),
        ("Piper - John (Male, Medium)", "en_US-john-medium.onnx"),
        ("Piper - Bryce (Male, Medium)", "en_US-bryce-medium.onnx"),
        ("Piper - Kristin (Female, Medium)", "en_US-kristin-medium.onnx"),
        ("Piper - HFC Male (Male, Medium)", "en_US-hfc_male-medium.onnx"),
        ("Piper - HFC Female (Female, Medium)", "en_US-hfc_female-medium.onnx"),
        ("Piper - Alan (UK Male, Low)", "en_GB-alan-low.onnx"),
        ("Piper - Jenny (UK Female, Medium)", "en_GB-jenny_dioco-medium.onnx"),
        ("Piper - Alba (UK Female, Medium)", "en_GB-alba-medium.onnx"),
        ("Piper - Cori (UK Female, High)", "en_GB-cori-high.onnx"),
        ("Piper - Northern Male (UK, Medium)", "en_GB-northern_english_male-medium.onnx"),
        ("Piper - Southern Female (UK, Low)", "en_GB-southern_english_female-low.onnx"),
    ]

    vc_col1, vc_col2 = st.columns([3, 1])
    with vc_col1:
        voice_choice = st.selectbox(
            "Select Voice", 
            VOICE_OPTIONS, 
            format_func=lambda x: x[0]
        )
    with vc_col2:
        st.write("") # Spacer
        st.write("")
        if st.button("🔊 Preview"):
            try:
                with st.spinner("Generating preview..."):
                    # Setup temp provider for preview
                    v_name, v_id = voice_choice
                    temp_config = copy.deepcopy(creator.config)
                    
                    if v_id == "coqui:clone":
                        st.warning("Upload a voice sample below to clone your voice!")
                    elif v_id.startswith("coqui:"):
                        temp_config["providers"]["voice"] = "coqui"
                        if "coqui" not in temp_config: temp_config["coqui"] = {}
                        temp_config["coqui"]["speaker"] = v_id.replace("coqui:", "")
                    elif "ElevenLabs" in v_name:
                        temp_config["providers"]["voice"] = "elevenlabs"
                        if "elevenlabs" not in temp_config: temp_config["elevenlabs"] = {}
                        temp_config["elevenlabs"]["voice_id"] = v_id
                        
                        # Debug: Check key
                        current_key = creator.config.get("elevenlabs", {}).get("api_key") or os.getenv("ELEVENLABS_API_KEY")
                        if not current_key or current_key == "YOUR_API_KEY":
                            st.error("Missing ElevenLabs API Key. Please set it in .env file.")
                            st.stop()
                            
                        temp_config["elevenlabs"]["api_key"] = current_key
                        
                    else: # Piper
                        temp_config["providers"]["voice"] = "piper"
                        if "piper" not in temp_config: temp_config["piper"] = {}
                        temp_config["piper"]["voice_path"] = f"voices/{v_id}"
                    
                    # Get provider
                    preview_provider = get_voice_provider(temp_config)
                    
                    # Generate
                    preview_path = preview_provider.generate_voiceover("Hello! This is a preview of the selected voice.")
                    
                    if preview_path and os.path.exists(preview_path):
                        # Read file bytes to avoid path issues
                        with open(preview_path, "rb") as audio_file:
                            audio_bytes = audio_file.read()
                        st.audio(audio_bytes, format="audio/wav" if preview_path.endswith(".wav") else "audio/mp3")
                    else:
                        st.error("Failed to generate preview. Check console logs for details.")
            except Exception as e:
                st.error(f"Preview Error: {str(e)}")
    
    # Voice Cloning Section
    v_name, v_id = voice_choice
    if v_id == "coqui:clone":
        st.divider()
        st.subheader("🎤 Voice Cloning")
        st.info("Upload a 10-30 second audio sample of your voice. Speak clearly in a quiet environment.")
        
        uploaded_voice = st.file_uploader(
            "Upload Voice Sample (WAV/MP3)", 
            type=["wav", "mp3"],
            help="Record yourself reading a paragraph for best results"
        )
        
        if uploaded_voice:
            # Save uploaded file
            voices_dir = Path("voices")
            voices_dir.mkdir(exist_ok=True)
            voice_path = voices_dir / f"my_voice_{uploaded_voice.name}"
            
            with open(voice_path, "wb") as f:
                f.write(uploaded_voice.getbuffer())
            
            st.success(f"✓ Voice sample saved: {voice_path.name}")
            st.session_state.custom_voice_path = str(voice_path)
            
            # Preview cloned voice
            if st.button("🎧 Preview Cloned Voice"):
                with st.spinner("Cloning voice and generating preview..."):
                    try:
                        from TTS.api import TTS
                        import torch
                        
                        device = "cuda" if torch.cuda.is_available() else "cpu"
                        tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
                        
                        preview_path = "temp/audio/clone_preview.wav"
                        Path("temp/audio").mkdir(parents=True, exist_ok=True)
                        
                        tts.tts_to_file(
                            text="Hello! This is what I sound like with your cloned voice.",
                            file_path=preview_path,
                            speaker_wav=str(voice_path),
                            language="en"
                        )
                        
                        with open(preview_path, "rb") as f:
                            st.audio(f.read(), format="audio/wav")
                        st.success("Voice cloned successfully!")
                        
                    except ImportError:
                        st.error("Coqui TTS not installed. Run: pip install TTS")
                    except Exception as e:
                        st.error(f"Cloning error: {e}")

# Session State Management
if 'stage' not in st.session_state: st.session_state.stage = 'input'
if 'concepts' not in st.session_state: st.session_state.concepts = []
if 'selected_concept' not in st.session_state: st.session_state.selected_concept = None
if 'topic' not in st.session_state: st.session_state.topic = ""

# Main Content
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Create New Video")
    
    # --- STAGE 1: INPUT ---
    if st.session_state.stage == 'input':
        tab1, tab2 = st.tabs(["🤖 Brainstorm with AI", "✏️ Direct Input"])
        
        # TAB 1: AI Brainstorming
        with tab1:
            with st.form("topic_form"):
                topic_input = st.text_input("Video Topic", placeholder="e.g. The Mystery of the Mary Celeste")
                
                c1, c2 = st.columns(2)
                with c1:
                    video_type = st.selectbox("Format", ["video", "shorts"], format_func=lambda x: "Long Form (16:9)" if x == "video" else "YouTube Short (9:16)")
                with c2:
                    auto_shorts = st.checkbox("Auto-Shorts Highlights?", value=True, disabled=(video_type=="shorts"))
                
                script_length = st.selectbox(
                    "Script Length",
                    ["short", "medium", "long", "extra_long", "epic"],
                    format_func=lambda x: {
                        "short": "Short (~3 min)",
                        "medium": "Medium (~7 min)",
                        "long": "Long (~12 min)",
                        "extra_long": "Extra Long (~20-30 min)",
                        "epic": "Epic (30+ min)"
                    }[x],
                    index=1  # Default to medium
                )

                submit_topic = st.form_submit_button("✨ Generate Story Concepts", type="primary")
            
            if submit_topic and topic_input:
                st.session_state.topic = topic_input
                st.session_state.video_type = video_type
                st.session_state.auto_shorts = auto_shorts
                st.session_state.script_length = script_length
                
                with st.spinner("Brainstorming concepts..."):
                    concepts = creator.ai.generate_story_concepts(topic_input, count=5)
                    
                    if not concepts:
                        st.error("AI failed to generate concepts. Please check the console logs for details.")
                    else:
                        st.session_state.concepts = concepts
                        st.session_state.stage = 'select'
                        st.rerun()

        # TAB 2: Manual Input
        with tab2:
            with st.form("manual_form"):
                m_topic = st.text_input("Video Topic", key="m_topic")
                m_title = st.text_input("Title", placeholder="Catchy YouTube Title")
                m_hook = st.text_input("Hook", placeholder="The main question or mystery...")
                m_tone = st.text_input("Tone", placeholder="Educational, Mysterious, etc.")
                
                c3, c4 = st.columns(2)
                with c3:
                    m_video_type = st.selectbox("Format", ["video", "shorts"], key="m_fmt", format_func=lambda x: "Long Form (16:9)" if x == "video" else "YouTube Short (9:16)")
                with c4:
                    m_auto_shorts = st.checkbox("Auto-Shorts Highlights?", value=True, key="m_shorts", disabled=(m_video_type=="shorts"))
                
                m_script_length = st.selectbox(
                    "Script Length",
                    ["short", "medium", "long", "extra_long", "epic"],
                    key="m_length",
                    format_func=lambda x: {
                        "short": "Short (~3 min)",
                        "medium": "Medium (~7 min)",
                        "long": "Long (~12 min)",
                        "extra_long": "Extra Long (~20-30 min)",
                        "epic": "Epic (30+ min)"
                    }[x],
                    index=1
                )
                
                submit_manual = st.form_submit_button("🚀 Build Script", type="primary")
            
            if submit_manual and m_topic and m_title:
                st.session_state.topic = m_topic
                st.session_state.video_type = m_video_type
                st.session_state.auto_shorts = m_auto_shorts
                st.session_state.script_length = m_script_length
                
                # Create synthetic concept object
                manual_concept = {
                    "topic": m_topic,
                    "title": m_title,
                    "hook": m_hook,
                    "tone": m_tone
                }
                
                st.session_state.selected_concept = manual_concept
                st.session_state.stage = 'generating'
                st.rerun()

    # --- STAGE 2: CONCEPT SELECTION ---
    elif st.session_state.stage == 'select':
        st.info(f"Topic: {st.session_state.topic} | Found {len(st.session_state.concepts)} concepts")
        
        selection = st.radio(
            "Select a Story Concept:",
            st.session_state.concepts,
            format_func=lambda x: f"**{x.get('title', 'Untitled')}** - {x.get('hook', '')} ({x.get('tone', 'General')})"
        )
        
        col_back, col_go = st.columns([1, 4])
        if col_back.button("← Back"):
            st.session_state.stage = 'input'
            st.rerun()
            
        if col_go.button("🚀 Build Structured Script & Video", type="primary"):
            st.session_state.selected_concept = selection
            st.session_state.stage = 'generating'
            st.rerun()

    # --- STAGE 3: GENERATION ---
    elif st.session_state.stage == 'generating':
        if not st.session_state.selected_concept:
            st.warning("⚠️ Session lost. Please start over.")
            st.session_state.stage = 'input'
            st.rerun()

        st.success(f"Selected: {st.session_state.selected_concept['title']}")
        
        progress_bar = st.progress(0, text="Initializing...")
        log_area = st.empty()
        
        try:
            # 1. Structure
            log_area.info("🏗️  Building Characters, Setting & Outline...")
            progress_bar.progress(10, text="Architecting Story...")
            
            structure = creator.ai.develop_story_structure(
                st.session_state.selected_concept,
                script_length=st.session_state.get('script_length', 'medium')
            )
            
            if not structure:
                st.error("Failed to develop story structure. The AI might have timed out.")
                if st.button("🔄 Retry Generation"):
                    st.rerun()
                st.stop()
            
            with st.expander("👁️ View Generated Structure", expanded=True):
                st.markdown("### Characters & Setting")
                st.text(structure['elements'])
                st.markdown("### Story Outline")
                st.text(structure['outline'])
            
            # 2. Scripting
            log_area.info("📝  Writing Script from Outline...")
            progress_bar.progress(30, text="Writing Script...")
            
            is_shorts = (st.session_state.video_type == 'shorts')
            script_length = st.session_state.get('script_length', 'medium')
            content = creator.ai.generate_content_from_structure(structure, is_shorts=is_shorts, script_length=script_length)
            
            # 3. Production (Video)
            log_area.info("🎬  Producing Video (Voice -> Media -> Edit)...")
            progress_bar.progress(50, text="Producing Video...")
            
            # Configure selected voice
            voice_name, voice_id = voice_choice
            
            # Check current ElevenLabs key
            current_eleven_key = creator.config.get("elevenlabs", {}).get("api_key", "")
            if not current_eleven_key:
                current_eleven_key = os.getenv("ELEVENLABS_API_KEY", "")
            
            if voice_id.startswith("coqui:"):
                # Coqui XTTS voice
                creator.config["providers"]["voice"] = "coqui"
                if "coqui" not in creator.config: creator.config["coqui"] = {}
                
                if voice_id == "coqui:clone" and "custom_voice_path" in st.session_state:
                    # Voice cloning mode
                    creator.config["coqui"]["speaker_wav"] = st.session_state.custom_voice_path
                    creator.config["coqui"]["speaker"] = None
                else:
                    # Pre-defined speaker
                    creator.config["coqui"]["speaker"] = voice_id.replace("coqui:", "")
                    creator.config["coqui"]["speaker_wav"] = None
                    
            elif "ElevenLabs" in voice_name:
                creator.config["providers"]["voice"] = "elevenlabs"
                if "elevenlabs" not in creator.config: creator.config["elevenlabs"] = {}
                creator.config["elevenlabs"]["voice_id"] = voice_id
                creator.config["elevenlabs"]["api_key"] = current_eleven_key
            elif "Piper" in voice_name:
                creator.config["providers"]["voice"] = "piper"
                if "piper" not in creator.config: creator.config["piper"] = {}
                creator.config["piper"]["voice_path"] = f"voices/{voice_id}"
            
            creator.voice = get_voice_provider(creator.config)
            
            output_dir = Path("output/dashboard")
            output_dir.mkdir(parents=True, exist_ok=True)
            
            result = creator.produce_video(content, output_dir, is_shorts=is_shorts)
            
            # 4. Auto Shorts
            if st.session_state.auto_shorts and not is_shorts and result:
                log_area.info("📱  Generating Highlights...")
                progress_bar.progress(80, text="Generating Shorts...")
                
                shorts_contents = creator.ai.generate_shorts_from_long(content, count=2)
                shorts_results = []
                for s_content in shorts_contents:
                    shorts_dir = output_dir / "shorts"
                    shorts_dir.mkdir(exist_ok=True)
                    s_res = creator.produce_video(s_content, shorts_dir, is_shorts=True)
                    if s_res: shorts_results.append(s_res)
                
                result["shorts"] = shorts_results

            progress_bar.progress(100, text="Done!")
            st.balloons()
            
            # Save and Reset
            st.session_state['last_video'] = result
            if st.button("Create Another Video"):
                st.session_state.stage = 'input'
                st.rerun()

        except Exception as e:
            st.error(f"Generation Error: {e}")
            if st.button("Try Again"):
                st.session_state.stage = 'input'
                st.rerun()

with col2:
    st.subheader("Preview")
    
    if 'last_video' in st.session_state and st.session_state['last_video']:
        video_data = st.session_state['last_video']
        st.video(video_data['video_path'])
        
        with st.expander("Metadata", expanded=True):
            st.text_input("Title", video_data['title'])
            st.text_area("Description", video_data['description'], height=150)
            
            if video_data.get("shorts"):
                st.subheader(f"📱 {len(video_data['shorts'])} Shorts Generated")
                for s in video_data["shorts"]:
                    st.text(f"Short: {s['title']}")
    else:
        st.info("Your generated video will appear here.")

# Footer
st.divider()
st.caption("Automated YouTube Creator v2.0 | Local AI Powered")

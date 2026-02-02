# 📘 Automated YouTube Creator - User Guide

This guide will help you get the most out of the **Automated YouTube Creator V2.0**. This tool allows you to create professional faceless videos (Long-form and Shorts) completely automatically using AI.

---

## 🚀 Getting Started

### 1. The Web Dashboard (Recommended)
The easiest way to use the tool is via the Web Dashboard.

#### Windows (Standard)
1.  **Double-click** the `run_dashboard.bat` file in the project folder.
2.  A browser window will open automatically.

#### Windows (Command Line with Venv)
1.  Open your terminal/command prompt.
2.  Activate the virtual environment:
    ```bash
    .\venv\Scripts\activate
    ```
3.  Run the dashboard command:
    ```bash
    streamlit run dashboard.py
    ```

#### Mac / Linux (Command Line with Venv)
1.  Open your terminal.
2.  Activate the virtual environment:
    ```bash
    source venv/bin/activate
    ```
3.  Run the dashboard command:
    ```bash
    streamlit run dashboard.py
    ```

### 2. Dashboard Features

**🎥 Create New Video**
*   **Video Topic**: Enter what your video should be about (e.g., "The History of Espresso").
*   **Format**:
    *   **Long Form (16:9)**: Standard YouTube video (3-10 mins).
    *   **YouTube Short (9:16)**: Vertical video (under 60s).
*   **Generative Viral Shorts?**: (Only for Long Form) If checked, the AI will *also* extract 2 viral highlights from your long video and create separate vertical Shorts for TikTok/Reels automatically.
*   **Voice**: Select your narrator.
    *   **ElevenLabs**: Premium, ultra-realistic voices (Requires API Key).
    *   **Piper TTS**: Free, local voices. Runs offline.
*   **Preview**: Click **🔊 Preview** to hear a sample of the selected voice instantly.

**⚙️ Configuration**
The sidebar shows which providers are active (e.g., if you have an ElevenLabs key or A1111 connected).

---

## 🌟 Key Features Explained

### 🧠 1. Smart Research Agent
**Problem**: AI models hallucinate (make up facts).
**Solution**: This tool automatically uses **DuckDuckGo** to search the web for the latest facts about your topic *before* writing the script.
*   **No configuration needed**. It runs automatically for every video.

### 📱 2. Auto-Shorts & TikTok Mode
You can create separate Shorts or have them auto-generated from long videos.
*   **Smart Cropping**: Takes standard stock footage and automatically crops it to vertical 9:16 without losing the subject.
*   **Fast-Paced**: Scripts are written to be punchy (Hook -> Body -> CTA) under 60 seconds.

### 🎨 3. Local AI Image Generation (Stable Diffusion)
The system defaults to stock footage. However, you can use your local **Automatic1111** setup to generate custom images that match your script exactly.

**How to Enable it:**
1.  Locate your Stable Diffusion installation folder.
2.  Find the `webui-user.bat` file (Windows) or `webui-user.sh` (Linux/Mac).
3.  **Right-click** and select **Edit** (use Notepad).
4.  Find the line `set COMMANDLINE_ARGS=` and change it to:
    ```bat
    set COMMANDLINE_ARGS=--api
    ```
    *(If you have other args like `--xformers`, just add `--api` to the end)*.
5.  Save and double-click `webui-user.bat` to verify it starts.
6.  Once you see "Running on local URL: http://127.0.0.1:7860" in the console, this tool will automatically connect to it.

### 🗣️ 4. Voice Options
*   **ElevenLabs (Paid)**: Best quality. Set `ELEVENLABS_API_KEY` in your `.env` file.
*   **Piper TTS (Free)**: Good quality local TTS.
    *   **Auto-Download**: If you select a voice (e.g., "Storm") that you don't have, the dashboard automatically downloads it for you.

---

## 💻 Command Line Usage (Advanced)

If you prefer the terminal or want to schedule cron jobs:

**Create a Short:**
```bash
python main.py --topic "Quick Space Facts" --type shorts
```

**Create Long Video with Auto-Shorts:**
```bash
python main.py --topic "Mars Colonization" --auto-shorts
```

**Run a Managed Channel:**
Configure channels in `config.json` and run:
```bash
python main.py --channel history_revealed --count 3
```

---

## 🔧 Configuration

### Environment Variables (`.env`)
Manage your keys safely in the `.env` file:

| Variable | Description |
|----------|-------------|
| `OPENROUTER_API_KEY` | For AI Scripting (GPT-4/Claude). |
| `ELEVENLABS_API_KEY` | For premium voiceovers. |
| `PEXELS_API_KEY` | For high-quality stock footage. |
| `AUTOMATIC1111_URL` | URL for local Stable Diffusion (default: `http://127.0.0.1:7860`). |

### Config File (`config.json`)
Use this for non-sensitive settings like default video duration, aspect ratios, or channel definitions.

---

## ❓ Troubleshooting

**Q: "FFmpeg not found"**
A: FFmpeg is required for video assembly.
*   **Windows**: `winget install ffmpeg`
*   **Mac**: `brew install ffmpeg`
*   **Linux**: `sudo apt install ffmpeg`

**Q: "No module named streamlit"**
A: Support was added in V2.0. Run:
```bash
pip install -r requirements.txt
```

**Q: Search returns no results**
A: The research agent uses DuckDuckGo. If you are on a restricted network, it might fail. The system will auto-fallback to AI knowledge.

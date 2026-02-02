# Automated YouTube Video Creator

Fully automated pipeline to create and upload faceless YouTube videos using AI.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Copy and configure environment
cp .env.example .env
# Edit .env with your API keys

# 3. Create a video
python main.py --topic "The History of the Internet"
```

## 📚 Documentation
> **[📖 Read the Detailed User Guide](USER_GUIDE.md)** for full instructions on using the Web Dashboard, Shorts, and configuration.

## ✨ V2.0 Features

- 🖥️ **Web Dashboard**: Friendly UI to create videos and preview voices (`python -m streamlit run dashboard.py`).
- 🧠 **Research Agent**: Scours the web for factual accuracy using DuckDuckGo.
- 📱 **Shorts & TikTok**: Native support for 9:16 vertical videos.
- 🎬 **Auto-Shorts**: Automatically extracts viral highlights from long videos.
- 🎨 **Local Image Gen**: Connects to AUTOMATIC1111 for custom AI images.
- 🗣️ **Voice Preview**: Listen to voices before generating.

## Quick Start

## Usage

### Create Single Video
```bash
python main.py --topic "Why the Titanic Really Sank"
```

### Run Channel Automation
```bash
python main.py --channel history_revealed --count 3
```

### With YouTube Upload
```bash
python main.py --topic "AI Revolution" --upload
```

### Dry Run (preview)
```bash
python main.py --topic "Test" --dry-run
```

## Configuration

### API Keys (.env file)

```bash
# Paid (higher quality)
OPENROUTER_API_KEY=sk-or-...
ELEVENLABS_API_KEY=...
PEXELS_API_KEY=...

# Free alternatives (auto-fallback)
# - Ollama: Install locally, no key needed
# - Piper TTS: pip install piper-tts
# - Wikimedia: No key needed
```

### Channels (config.json)

```json
{
  "channels": {
    "my_channel": {
      "name": "My Channel",
      "niche": "technology",
      "video_style": "explainer",
      "target_duration": 10
    }
  }
}
```

## Requirements

- Python 3.9+
- FFmpeg (for video assembly)
- At least one AI provider (OpenRouter key OR Ollama running)

## Project Structure

```
├── main.py              # Entry point
├── config.py            # Config loader
├── config.json          # Channel settings
├── .env                 # API keys (create from .env.example)
├── providers/
│   ├── ai.py            # OpenRouter + Ollama
│   ├── voice.py         # ElevenLabs + Piper
│   ├── media.py         # Pexels + Wikimedia
│   └── youtube.py       # YouTube uploader
└── output/              # Generated videos
```

## Cost Breakdown

| Provider | Cost per Video |
|----------|---------------|
| OpenRouter (GPT-4o-mini) | ~$0.02 |
| ElevenLabs | ~$0.10-0.15 |
| **With paid providers** | ~$0.15-0.20 |
| **With free providers** | $0.00 |

## License

MIT - Use it however you want.
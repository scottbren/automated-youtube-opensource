"""Configuration loader with environment variable support"""

import os
import json
from pathlib import Path
from typing import Dict, Any


def load_config(config_path: str = "config.json") -> Dict[str, Any]:
    """
    Load configuration from JSON file with environment variable overrides.
    Environment variables take precedence over config file values.
    """
    config_file = Path(config_path)
    
    # Default configuration
    config = {
        "providers": {
            "ai": "auto",
            "voice": "auto",
            "media": "auto"
        },
        "youtube": {
            "privacy_status": "private"
        },
        "channels": {}
    }
    
    # Load from file if exists
    if config_file.exists():
        with open(config_file, 'r') as f:
            file_config = json.load(f)
            config = _deep_merge(config, file_config)
    
    # Override with environment variables
    env_mappings = {
        "OPENROUTER_API_KEY": ("openrouter", "api_key"),
        "OPENROUTER_MODEL": ("openrouter", "model"),
        "ELEVENLABS_API_KEY": ("elevenlabs", "api_key"),
        "ELEVENLABS_VOICE_ID": ("elevenlabs", "voice_id"),
        "PEXELS_API_KEY": ("pexels", "api_key"),
        "OLLAMA_BASE_URL": ("ollama", "base_url"),
        "OLLAMA_MODEL": ("ollama", "model"),
        "AUTOMATIC1111_URL": ("image", "automatic1111_url"),
        "COMFYUI_URL": ("image", "comfyui_url"),
        "IMAGE_WIDTH": ("image", "width"),
        "IMAGE_HEIGHT": ("image", "height"),
        "IMAGE_STEPS": ("image", "steps"),
        "YOUTUBE_PRIVACY": ("youtube", "privacy_status"),
    }
    
    for env_var, (section, key) in env_mappings.items():
        value = os.getenv(env_var)
        if value:
            if section not in config:
                config[section] = {}
            config[section][key] = value
    
    return config


def save_config(config: Dict[str, Any], config_path: str = "config.json"):
    """Save configuration to JSON file"""
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)


def _deep_merge(base: Dict, override: Dict) -> Dict:
    """Deep merge two dictionaries"""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def create_default_config(config_path: str = "config.json"):
    """Create a default configuration file"""
    default = {
        "providers": {
            "ai": "auto",
            "voice": "auto",
            "media": "auto"
        },
        "youtube": {
            "privacy_status": "private"
        },
        "channels": {
            "my_channel": {
                "name": "My Channel",
                "niche": "technology and science",
                "video_style": "explainer",
                "target_duration": 10
            }
        },
        "openrouter": {
            "model": "openai/gpt-4o-mini"
        },
        "ollama": {
            "base_url": "http://localhost:11434",
            "model": "qwen2.5:latest"
        },
        "elevenlabs": {
            "voice_id": "pNInz6obpgDQGcFmaJgB"
        }
    }
    
    save_config(default, config_path)
    print(f"Created default config: {config_path}")
    return default
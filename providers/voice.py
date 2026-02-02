"""
Unified Voice Provider - Supports ElevenLabs (paid) and Piper TTS (free)
Auto-falls back from paid to free if API key not available
"""

import os
import sys
import subprocess
import tempfile
import requests
import platform
import zipfile
import shutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Optional


class VoiceProvider(ABC):
    """Base class for voice providers"""
    
    @abstractmethod
    def generate_voiceover(self, text: str, output_path: Optional[str] = None) -> Optional[str]:
        """Generate voiceover audio from text. Returns path to audio file."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if this provider is available"""
        pass


class ElevenLabsVoice(VoiceProvider):
    """ElevenLabs cloud TTS (high quality, paid)"""
    
    def __init__(self, api_key: str, voice_id: str = "pNInz6obpgDQGcFmaJgB"):
        self.api_key = api_key
        self.voice_id = voice_id
        self.base_url = "https://api.elevenlabs.io/v1"
    
    def is_available(self) -> bool:
        return bool(self.api_key and self.api_key != "YOUR_API_KEY")
    
    def generate_voiceover(self, text: str, output_path: Optional[str] = None) -> Optional[str]:
        if not output_path:
            temp_dir = Path("temp/audio")
            temp_dir.mkdir(parents=True, exist_ok=True)
            output_path = str(temp_dir / f"voiceover_{hash(text) % 10000}.mp3")
        
        try:
            response = requests.post(
                f"{self.base_url}/text-to-speech/{self.voice_id}",
                headers={
                    "xi-api-key": self.api_key,
                    "Content-Type": "application/json"
                },
                json={
                    "text": text,
                    "model_id": "eleven_monolingual_v1",
                    "voice_settings": {
                        "stability": 0.5,
                        "similarity_boost": 0.75
                    }
                },
                timeout=120
            )
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            return output_path
            
        except Exception as e:
            print(f"ElevenLabs error: {e}")
            return None


class PiperVoice(VoiceProvider):
    """Piper TTS local voice synthesis (free)"""
    
    def __init__(self, voice_path: str = "voices/en_US-amy-medium.onnx"):
        self.voice_path = Path(voice_path)
        self.voice_config = Path(f"{voice_path}.json")
        self.piper_binary = self._find_piper_binary()
    
    def _find_piper_binary(self):
        """Find the piper executable, checking bin, PATH and user script dirs"""
        # 1. Check local bin directory (Auto-downloaded location)
        local_bin = Path("bin/piper/piper.exe" if platform.system() == "Windows" else "bin/piper/piper")
        if local_bin.exists():
            return [str(local_bin)]

        # 2. Check PATH
        try:
            result = subprocess.run(["piper", "--help"], capture_output=True, timeout=2)
            if result.returncode == 0:
                return ["piper"]
        except:
            pass
            
        return None

    def _download_piper_binary(self) -> bool:
        """Download standalone Piper binary"""
        print("Downloading Piper TTS binary...")
        
        system = platform.system().lower()
        machine = platform.machine().lower()
        
        url = None
        if system == "windows":
            url = "https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_windows_amd64.zip"
        elif system == "linux" and "x86_64" in machine:
            url = "https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_linux_x86_64.tar.gz"
        elif system == "darwin" and "x86_64" in machine:
            url = "https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_macos_x64.tar.gz"
        # Add arm64 support if needed
            
        if not url:
            print(f"Auto-download not supported for {system} {machine}. Please install Piper manually.")
            return False
            
        try:
            # Create bin directory
            bin_dir = Path("bin")
            bin_dir.mkdir(exist_ok=True)
            
            # Download file
            temp_zip = bin_dir / "piper.zip"
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            with open(temp_zip, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            print(f"Downloaded piper archive. Extracting...")
            
            # Extract
            if url.endswith(".zip"):
                with zipfile.ZipFile(temp_zip, 'r') as zip_ref:
                    zip_ref.extractall(bin_dir)
            else:
                shutil.unpack_archive(temp_zip, bin_dir)
                
            # Cleanup
            os.unlink(temp_zip)
            
            # Verify
            self.piper_binary = self._find_piper_binary()
            if self.piper_binary:
                print("Piper setup complete.")
                return True
            else:
                print("Piper setup failed: Binary not found after extraction.")
                return False
                
        except Exception as e:
            print(f"Failed to download Piper: {e}")
            import traceback
            traceback.print_exc()
            return False

    def is_available(self) -> bool:
        """Check if Piper CLI is installed or can be downloaded"""
        return True
    
    def _ensure_voice_downloaded(self) -> bool:
        """Download voice model if not present"""
        if self.voice_path.exists() and self.voice_config.exists():
            return True
        
        print(f"Downloading Piper voice: {self.voice_path.name}...")
        voice_dir = Path("voices")
        voice_dir.mkdir(exist_ok=True)
        
        # Parse filename: en_US-ryan-high.onnx -> ryan, high
        try:
            # Format: LOCALE-NAME-QUALITY.onnx
            # Example: en_US-ryan-high.onnx -> locale=en_US, name=ryan, quality=high
            # Example: en_GB-alan-medium.onnx -> locale=en_GB, name=alan, quality=medium
            
            parts = self.voice_path.stem.split('-')
            
            if len(parts) >= 3:
                # Standard format: LOCALE-NAME-QUALITY
                # locale is parts[0] + parts[1] (if it has region) or just parts[0]
                # But splits are by dash. 
                # en_US-ryan-high -> ['en_US', 'ryan', 'high'] (split by -?? No, en_US has underscore)
                # IF filename is actually en_US-ryan-high.onnx, split('-') gives: ['en_US', 'ryan', 'high']
                # IF filename is en-ryan-high.onnx, split('-') gives: ['en', 'ryan', 'high']
                
                # Careful: some locales might have dashes like en-us? Piper usually uses underscores for regions: en_US
                
                locale = parts[0]
                name = parts[-2]
                quality = parts[-1]
            else:
                # Fallback
                print(f"Unknown voice format '{self.voice_path.stem}'. Defaulting to Amy Medium.")
                locale = "en_US"
                name = "amy"
                quality = "medium"
            
            # Determine language code from locale (first 2 chars usually)
            # en_US -> en
            # en_GB -> en
            # fr_FR -> fr
            lang = locale.split('_')[0]
            
            base_url = f"https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/{lang}/{locale}/{name}/{quality}"
            filename = self.voice_path.name
            config_filename = f"{filename}.json"
            
            files = [
                (filename, filename),
                (config_filename, config_filename)
            ]
            
            for remote, local in files:
                response = requests.get(f"{base_url}/{remote}?download=true", timeout=60)
                if response.status_code != 200:
                    # Try without ?download=true
                    response = requests.get(f"{base_url}/{remote}", timeout=60)
                
                response.raise_for_status()
                
                with open(voice_dir / local, 'wb') as f:
                    f.write(response.content)
                print(f"  Downloaded {local}")
            
            # Update paths just in case
            self.voice_path = voice_dir / filename
            self.voice_config = voice_dir / config_filename
            return True
            
        except Exception as e:
            print(f"Failed to download voice {self.voice_path.name}: {e}")
            return False

    def generate_voiceover(self, text: str, output_path: Optional[str] = None) -> Optional[str]:
        # Ensure binary exists
        if not self.piper_binary:
            if not self._download_piper_binary():
                print("Piper TTS binary not found and synthesis failed.")
                return None
        
        if not self._ensure_voice_downloaded():
            return None
        
        if not output_path:
            temp_dir = Path("temp/audio")
            temp_dir.mkdir(parents=True, exist_ok=True)
            output_path = str(temp_dir / f"voiceover_{hash(text) % 10000}.wav")
        
        # Clean text: remove markdown formatting and script cues that TTS would read aloud
        import re
        clean_text = re.sub(r'\*+', '', text)  # Remove asterisks (bold/italic)
        clean_text = re.sub(r'#+\s*', '', clean_text)  # Remove headers
        clean_text = re.sub(r'\[[^\]]*\](\([^\)]*\))?', '', clean_text)  # Remove [any brackets] and [text](urls)
        clean_text = re.sub(r'`+', '', clean_text)  # Remove backticks
        clean_text = re.sub(r'_{2,}', '', clean_text)  # Remove underscores
        # Remove sound cues and stage directions in parentheses
        clean_text = re.sub(r'\((?:SOUND|SFX|MUSIC|PAUSE|BEAT|CUE|NOTE)[^)]*\)', '', clean_text, flags=re.IGNORECASE)
        # Remove any remaining parenthetical stage directions
        clean_text = re.sub(r'\([^)]{0,50}\)', '', clean_text)  # Remove short parentheticals (likely stage directions)
        clean_text = re.sub(r'\s{2,}', ' ', clean_text)  # Collapse multiple spaces
        clean_text = clean_text.strip()
        
        text_file = None
        try:
            # Write text to temp file
            # Encode as utf-8 explicitly
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write(clean_text)
                text_file = f.name
            
            cmd = self.piper_binary + [
                "--model", str(self.voice_path),
                "--config", str(self.voice_config),
                "--output_file", output_path,
                "--length-scale", "1.15"  # Slow down speech (1.0 = normal, higher = slower)
            ]
            
            # Run with explicit error capture
            with open(text_file, 'r', encoding='utf-8') as stdin:
                result = subprocess.run(
                    cmd, 
                    stdin=stdin, 
                    capture_output=True, 
                    text=True, # Ensure stdout/stderr are strings
                    timeout=300
                )
            
            if result.returncode != 0:
                print(f"Error: Piper TTS failed (Exit Code: {result.returncode})")
                print(f"STDERR: {result.stderr}")
                print(f"STDOUT: {result.stdout}")
                return None
            
            return output_path
            
        except Exception as e:
            print(f"Piper TTS error: {e}")
            import traceback
            traceback.print_exc()
            return None
        finally:
            if text_file and os.path.exists(text_file):
                try:
                    os.unlink(text_file)
                except:
                    pass


class CoquiVoice(VoiceProvider):
    """Coqui TTS with XTTS v2 (high quality, free, local)"""
    
    def __init__(self, model_name: str = "tts_models/multilingual/multi-dataset/xtts_v2", speaker: str = None, speaker_wav: str = None):
        self.model_name = model_name
        self.speaker = speaker  # Optional: specific speaker for multi-speaker models
        self.speaker_wav = speaker_wav  # Optional: path to WAV for voice cloning
        self.tts = None
        self._available = None
    
    def is_available(self) -> bool:
        """Check if Coqui TTS is installed and working"""
        if self._available is not None:
            return self._available
        
        try:
            from TTS.api import TTS
            self._available = True
            return True
        except ImportError:
            self._available = False
            return False
    
    def _init_tts(self):
        """Lazy initialization of TTS model"""
        if self.tts is None:
            try:
                import torch
                
                # PyTorch 2.6+ changed default weights_only=True which breaks TTS loading
                # Patch torch.load to use weights_only=False for TTS models (trusted source)
                _original_torch_load = torch.load
                def _patched_load(*args, **kwargs):
                    if 'weights_only' not in kwargs:
                        kwargs['weights_only'] = False
                    return _original_torch_load(*args, **kwargs)
                torch.load = _patched_load
                
                from TTS.api import TTS
                
                # Check for GPU
                device = "cuda" if torch.cuda.is_available() else "cpu"
                print(f"   Loading Coqui XTTS on {device}...")
                
                self.tts = TTS(model_name=self.model_name, progress_bar=False).to(device)
                
                # Restore original torch.load
                torch.load = _original_torch_load
                
                # Get default speaker if multi-speaker and none specified (and no cloning wav)
                if hasattr(self.tts, 'speakers') and self.tts.speakers and not self.speaker and not self.speaker_wav:
                    self.speaker = self.tts.speakers[0]
                    
            except Exception as e:
                print(f"   Failed to load Coqui TTS: {e}")
                self.tts = None
    
    def generate_voiceover(self, text: str, output_path: Optional[str] = None) -> Optional[str]:
        if not self.is_available():
            return None
        
        if not output_path:
            temp_dir = Path("temp/audio")
            temp_dir.mkdir(parents=True, exist_ok=True)
            output_path = str(temp_dir / f"voiceover_{hash(text) % 10000}.wav")
        
        # Clean text: remove markdown formatting and script cues that TTS would read aloud
        import re
        clean_text = re.sub(r'\*+', '', text)  # Remove asterisks (bold/italic)
        clean_text = re.sub(r'#+\s*', '', clean_text)  # Remove headers
        clean_text = re.sub(r'\[[^\]]*\](\([^\)]*\))?', '', clean_text)  # Remove [brackets] and [text](urls)
        clean_text = re.sub(r'`+', '', clean_text)  # Remove backticks
        clean_text = re.sub(r'_{2,}', '', clean_text)  # Remove underscores
        # Remove sound cues and stage directions in parentheses
        clean_text = re.sub(r'\((?:SOUND|SFX|MUSIC|PAUSE|BEAT|CUE|NOTE)[^)]*\)', '', clean_text, flags=re.IGNORECASE)
        # Remove any remaining parenthetical stage directions
        clean_text = re.sub(r'\([^)]{0,50}\)', '', clean_text)  # Remove short parentheticals (likely stage directions)
        clean_text = re.sub(r'\s{2,}', ' ', clean_text)  # Collapse multiple spaces
        clean_text = clean_text.strip()
        
        if not clean_text:
            return None
        
        try:
            self._init_tts()
            if self.tts is None:
                return None
            
            # Ensure we have a speaker for multi-speaker models
            speaker_to_use = self.speaker
            if not speaker_to_use and hasattr(self.tts, 'speakers') and self.tts.speakers:
                speaker_to_use = self.tts.speakers[0]  # Use first available speaker
                print(f"   Using default speaker: {speaker_to_use}")
            
            # Voice cloning mode (uses speaker_wav)
            if self.speaker_wav and os.path.exists(self.speaker_wav):
                print(f"   🎙️ Generating voiceover with cloned voice...")
                self.tts.tts_to_file(
                    text=clean_text,
                    file_path=output_path,
                    speaker_wav=self.speaker_wav,
                    language="en"
                )
            # Pre-defined speaker mode
            elif speaker_to_use:
                print(f"   🎙️ Generating voiceover with Coqui XTTS ({speaker_to_use})...")
                self.tts.tts_to_file(
                    text=clean_text,
                    file_path=output_path,
                    speaker=speaker_to_use,
                    language="en"
                )
            # Fallback for non-multi-speaker models
            else:
                print(f"   🎙️ Generating voiceover with Coqui XTTS...")
                self.tts.tts_to_file(text=clean_text, file_path=output_path, language="en")
            
            print(f"   ✓ Generated voiceover: {Path(output_path).name}")
            return output_path
            
        except Exception as e:
            print(f"   Coqui TTS error: {e}")
            return None


class SilentVoice(VoiceProvider):
    """Fallback: No voiceover (creates silent video)"""
    
    def is_available(self) -> bool:
        return True
    
    def generate_voiceover(self, text: str, output_path: Optional[str] = None) -> Optional[str]:
        print("No voice provider available - video will be silent")
        return None


def get_voice_provider(config: Dict) -> VoiceProvider:
    """
    Factory function to get the appropriate voice provider.
    Priority: ElevenLabs (paid) > Coqui XTTS (local, high quality) > Piper (local, fast) > Silent
    """
    provider_choice = config.get("providers", {}).get("voice", "auto")
    print(f"   Voice provider choice: {provider_choice}")
    
    # Check for ElevenLabs API key
    elevenlabs_key = os.getenv("ELEVENLABS_API_KEY") or config.get("elevenlabs", {}).get("api_key", "")
    elevenlabs_voice = os.getenv("ELEVENLABS_VOICE_ID") or config.get("elevenlabs", {}).get("voice_id", "pNInz6obpgDQGcFmaJgB")
    
    # Check for Piper settings
    piper_voice = config.get("piper", {}).get("voice_path", "voices/en_US-amy-medium.onnx")
    
    # Check for Coqui settings
    coqui_model = os.getenv("COQUI_MODEL") or config.get("coqui", {}).get("model", "tts_models/multilingual/multi-dataset/xtts_v2")
    coqui_speaker = os.getenv("COQUI_SPEAKER") or config.get("coqui", {}).get("speaker", None)
    coqui_speaker_wav = os.getenv("COQUI_SPEAKER_WAV") or config.get("coqui", {}).get("speaker_wav", None)
    
    print(f"   Coqui config: model={coqui_model}, speaker={coqui_speaker}")
    
    # 1. ElevenLabs (if explicitly chosen or has API key)
    if provider_choice == "elevenlabs" or (provider_choice == "auto" and elevenlabs_key and elevenlabs_key != "YOUR_API_KEY"):
        elevenlabs = ElevenLabsVoice(elevenlabs_key, elevenlabs_voice)
        if elevenlabs.is_available():
            print("✓ Using ElevenLabs for voice (cloud)")
            return elevenlabs
    
    # 2. Coqui XTTS (high quality local)
    if provider_choice in ("coqui", "auto"):
        coqui = CoquiVoice(model_name=coqui_model, speaker=coqui_speaker, speaker_wav=coqui_speaker_wav)
        if coqui.is_available():
            if coqui_speaker_wav:
                print("✓ Using Coqui XTTS with cloned voice")
            elif coqui_speaker:
                print(f"✓ Using Coqui XTTS with speaker: {coqui_speaker}")
            else:
                print("✓ Using Coqui XTTS for voice (local, high quality)")
            return coqui
        elif provider_choice == "coqui":
            print("⚠ Coqui TTS requested but not installed. Install with: pip install TTS")
    
    # 3. Piper TTS (fast local fallback)
    if provider_choice in ("piper", "auto"):
        piper = PiperVoice(piper_voice)
        print("✓ Using Piper TTS for voice (local, fast)")
        return piper
    
    # 4. Try ElevenLabs as last resort
    if elevenlabs_key and elevenlabs_key != "YOUR_API_KEY":
        print("✓ Falling back to ElevenLabs for voice")
        return ElevenLabsVoice(elevenlabs_key, elevenlabs_voice)
    
    print("⚠ No voice provider available - videos will be silent")
    return SilentVoice()

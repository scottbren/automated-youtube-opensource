"""
Image Generation Provider - Uses local Stable Diffusion (AUTOMATIC1111)
Generates custom AI images for video segments
"""

import os
import io
import base64
import requests
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Optional


class ImageProvider(ABC):
    """Base class for image generation providers"""
    
    @abstractmethod
    def generate_image(self, prompt: str, output_path: Path, negative_prompt: str = "", width: int = None, height: int = None) -> bool:
        """Generate an image from a text prompt. Returns True on success."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if this provider is available"""
        pass


class Automatic1111Provider(ImageProvider):
    """AUTOMATIC1111 Stable Diffusion WebUI API provider"""
    
    def __init__(
        self,
        base_url: str = "http://localhost:7860",
        width: int = 768,      # Reduced from 1920 for faster generation
        height: int = 512,     # Reduced from 1080 for faster generation
        steps: int = 15,       # Reduced from 20 for faster generation
        cfg_scale: float = 7.0,
        sampler: str = "DPM++ 2M Karras"
    ):
        self.base_url = base_url.rstrip('/')
        self.width = width
        self.height = height
        self.steps = steps
        self.cfg_scale = cfg_scale
        self.sampler = sampler
    
    def is_available(self) -> bool:
        """Check if AUTOMATIC1111 is running"""
        try:
            response = requests.get(f"{self.base_url}/sdapi/v1/options", timeout=5)
            if response.status_code == 200:
                print(f"   ✓ A1111 available at {self.base_url}")
                return True
            print(f"   ⚠ A1111 returned status {response.status_code}")
            return False
        except requests.exceptions.ConnectionError:
            print(f"   ⚠ Cannot connect to A1111 at {self.base_url}")
            return False
        except Exception as e:
            print(f"   ⚠ A1111 check failed: {e}")
            return False
    
    def get_models(self) -> list:
        """Get list of available models"""
        try:
            response = requests.get(f"{self.base_url}/sdapi/v1/sd-models", timeout=5)
            if response.status_code == 200:
                return [m.get("model_name", m.get("title", "")) for m in response.json()]
        except:
            pass
        return []
    
    def generate_image(self, prompt: str, output_path: Path, negative_prompt: str = "", width: int = None, height: int = None) -> bool:
        """Generate an image using txt2img API"""
        
        # Default negative prompt optimized for SD models
        if not negative_prompt:
            negative_prompt = (
                "(worst quality, low quality:1.4), blurry, noisy, jpeg artifacts, "
                "watermark, signature, text, logo, username, artist name, "
                "deformed, distorted, disfigured, bad anatomy, wrong anatomy, "
                "extra limb, missing limb, floating limbs, mutated hands, "
                "poorly drawn hands, poorly drawn face, mutation, ugly, "
                "duplicate, morbid, mutilated, out of frame, grainy"
            )
        
        # Enhance prompt with SD-optimized quality boosters (append, don't prefix)
        quality_tags = "(masterpiece, best quality, highly detailed, sharp focus, professional, 8k uhd)"
        style_tags = "photorealistic, dramatic lighting, cinematic composition"
        
        # Build enhanced prompt: subject first, then quality tags
        enhanced_prompt = f"{prompt}, {style_tags}, {quality_tags}"
        
        payload = {
            "prompt": enhanced_prompt,
            "negative_prompt": negative_prompt,
            "width": width or self.width,
            "height": height or self.height,
            "steps": self.steps,
            "cfg_scale": self.cfg_scale,
            "sampler_name": self.sampler,
            "batch_size": 1,
            "n_iter": 1,
        }
        
        try:
            print(f"   🎨 Generating: {prompt[:50]}...")
            
            response = requests.post(
                f"{self.base_url}/sdapi/v1/txt2img",
                json=payload,
                timeout=300  # Image generation can take a while
            )
            response.raise_for_status()
            
            result = response.json()
            
            if "images" not in result or not result["images"]:
                print("   ⚠ No image returned from API")
                return False
            
            # Decode base64 image and save
            image_data = base64.b64decode(result["images"][0])
            
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'wb') as f:
                f.write(image_data)
            
            print(f"   ✓ Generated: {output_path.name}")
            return True
            
        except requests.exceptions.Timeout:
            print("   ⚠ Image generation timed out")
            return False
        except requests.exceptions.ConnectionError:
            print("   ⚠ Cannot connect to AUTOMATIC1111")
            return False
        except Exception as e:
            print(f"   ⚠ Image generation error: {e}")
            return False
    
    def generate_thumbnail(self, title: str, output_path: Path) -> bool:
        """Generate a thumbnail image for the video"""
        prompt = (
            f"YouTube thumbnail, eye-catching, vibrant colors, "
            f"professional, engaging, topic: {title}"
        )
        return self.generate_image(prompt, output_path)


class ComfyUIProvider(ImageProvider):
    """ComfyUI API provider (basic support)"""
    
    def __init__(self, base_url: str = "http://localhost:8188"):
        self.base_url = base_url.rstrip('/')
    
    def is_available(self) -> bool:
        """Check if ComfyUI is running"""
        try:
            response = requests.get(f"{self.base_url}/system_stats", timeout=3)
            return response.status_code == 200
        except:
            return False
    
    def generate_image(self, prompt: str, output_path: Path, negative_prompt: str = "") -> bool:
        """Generate image using ComfyUI API"""
        # ComfyUI requires a workflow JSON - this is a simplified implementation
        # For full support, you'd need to create/load a workflow template
        print("   ⚠ ComfyUI support is basic - consider using AUTOMATIC1111")
        return False


def get_image_provider(config: Dict) -> Optional[ImageProvider]:
    """
    Factory function to get the appropriate image provider.
    Returns None if no image generator is available.
    """
    provider_choice = config.get("providers", {}).get("image", "auto")
    
    # Get settings
    a1111_url = os.getenv("AUTOMATIC1111_URL") or config.get("image", {}).get("automatic1111_url", "http://localhost:7860")
    comfyui_url = os.getenv("COMFYUI_URL") or config.get("image", {}).get("comfyui_url", "http://localhost:8188")
    
    width = int(os.getenv("IMAGE_WIDTH", config.get("image", {}).get("width", 1920)))
    height = int(os.getenv("IMAGE_HEIGHT", config.get("image", {}).get("height", 1080)))
    steps = int(os.getenv("IMAGE_STEPS", config.get("image", {}).get("steps", 20)))
    
    # Check AUTOMATIC1111 first (most common)
    if provider_choice in ("automatic1111", "auto"):
        a1111 = Automatic1111Provider(
            base_url=a1111_url,
            width=width,
            height=height,
            steps=steps
        )
        if a1111.is_available():
            print("✓ Using AUTOMATIC1111 for image generation")
            return a1111
        elif provider_choice == "automatic1111":
            print("⚠ AUTOMATIC1111 requested but not available at", a1111_url)
    
    # Check ComfyUI
    if provider_choice in ("comfyui", "auto"):
        comfy = ComfyUIProvider(base_url=comfyui_url)
        if comfy.is_available():
            print("✓ Using ComfyUI for image generation")
            return comfy
        elif provider_choice == "comfyui":
            print("⚠ ComfyUI requested but not available at", comfyui_url)
    
    # No image provider available
    if provider_choice != "none":
        print("⚠ No image generator available - will use stock footage only")
    
    return None

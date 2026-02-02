"""
Unified Media Provider - Combines Pexels (paid) and Wikimedia Commons (free)
Provides stock footage and thumbnail generation
"""

import os
import random
import subprocess
import requests
from pathlib import Path
from typing import Dict, List, Optional


class MediaProvider:
    """Unified media provider for stock footage, AI images, and thumbnails"""
    
    def __init__(self, config: Dict, image_provider=None):
        self.config = config
        self.pexels_key = os.getenv("PEXELS_API_KEY") or config.get("pexels", {}).get("api_key", "")
        self.image_provider = image_provider  # Optional AI image generator
        self.temp_dir = Path("temp/media")
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.ffmpeg_binary = os.getenv("FFMPEG_BINARY", "ffmpeg")
    
    def search_footage(self, query: str, count: int = 1, use_ai: bool = True, is_shorts: bool = False) -> List[Dict]:
        """
        Search for footage. If AI image generation is available and use_ai=True,
        generates custom images first. Falls back to stock footage.
        """
        results = []
        
        # Try AI image generation first (always if available)
        if use_ai and self.image_provider and self.image_provider.is_available():
            results.append({
                "url": None,
                "type": "ai_generated",
                "source": "stable_diffusion",
                "prompt": query,
                "duration": 8
            })
            if len(results) >= count:
                return results[:count]
        
        # Try Pexels (higher quality stock footage) - only if no AI
        if not results and self.pexels_key and self.pexels_key != "YOUR_PEXELS_KEY":
            pexels_results = self._search_pexels(query, count - len(results))
            results.extend(pexels_results)
        
        # Skip Wikimedia - use generated color backgrounds as fallback instead
        # This ensures we don't hit rate limits or get 403 errors
        
        # Create fallback videos if needed
        if not results:
            results.append(self._create_fallback_info(query))
        
        return results[:count]
    
    def _search_pexels(self, query: str, count: int) -> List[Dict]:
        """Search Pexels for stock videos"""
        try:
            response = requests.get(
                "https://api.pexels.com/videos/search",
                headers={"Authorization": self.pexels_key},
                params={"query": query, "per_page": count, "size": "medium"},
                timeout=10
            )
            
            if response.status_code != 200:
                return []
            
            results = []
            for video in response.json().get("videos", []):
                files = video.get("video_files", [])
                # Get medium quality file
                video_file = next((f for f in files if f.get("quality") == "hd"), files[0] if files else None)
                if video_file:
                    results.append({
                        "url": video_file["link"],
                        "type": "video",
                        "source": "pexels",
                        "duration": video.get("duration", 10)
                    })
            
            return results
            
        except Exception as e:
            print(f"Pexels search error: {e}")
            return []
    
    def _search_wikimedia(self, query: str, count: int) -> List[Dict]:
        """Search Wikimedia Commons for media"""
        try:
            # Sanitize query - remove markdown, special chars, and truncate
            import re
            clean_query = re.sub(r'[#*\[\]():"\']', '', query)  # Remove markdown
            clean_query = clean_query.split('\n')[0][:50].strip()  # First line, max 50 chars
            if not clean_query or len(clean_query) < 3:
                clean_query = "abstract background"
            
            params = {
                "action": "query",
                "format": "json",
                "prop": "imageinfo",
                "generator": "search",
                "formatversion": 2,
                "iiprop": "url|mime",
                "gsrsearch": f"{clean_query} filetype:video OR filetype:image",
                "gsrnamespace": 6,
                "gsrlimit": count * 2
            }
            
            response = requests.get(
                "https://commons.wikimedia.org/w/api.php",
                params=params,
                timeout=10
            )
            response.raise_for_status()
            
            results = []
            data = response.json()
            
            for page in data.get("query", {}).get("pages", []):
                info = page.get("imageinfo", [{}])[0]
                url = info.get("url", "")
                mime = info.get("mime", "")
                
                if url and ("video" in mime or "image" in mime):
                    results.append({
                        "url": url,
                        "type": "video" if "video" in mime else "image",
                        "source": "wikimedia",
                        "duration": 8
                    })
            
            return results[:count]
            
        except Exception as e:
            print(f"Wikimedia search error: {e}")
            return []
    
    def _create_fallback_info(self, query: str) -> Dict:
        """Create info for a fallback colored video"""
        return {
            "url": None,
            "type": "generated",
            "source": "fallback",
            "query": query,
            "duration": 8
        }
    
    def download_media(self, media_info: Dict, output_path: Path, is_shorts: bool = False, negative_prompt: str = "") -> bool:
        """Download or generate media file"""
        
        # Handle AI-generated images
        if media_info.get("source") == "stable_diffusion" or media_info.get("type") == "ai_generated":
            return self._generate_ai_image(media_info, output_path, is_shorts, negative_prompt=negative_prompt)
        
        # Handle fallback/generated media
        if media_info.get("source") == "fallback" or not media_info.get("url"):
            return self._create_color_video(output_path, media_info.get("duration", 8), is_shorts)
        
        url = media_info["url"]
        
        try:
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # If it's an image, convert to video
            if media_info.get("type") == "image":
                return self._image_to_video(output_path, media_info.get("duration", 8), is_shorts)
            
            # If it's a video and shorts, crop it
            if is_shorts:
                return self._crop_to_shorts(output_path)
            
            return True
            
        except Exception as e:
            print(f"Download error: {e}")
            return self._create_color_video(output_path, media_info.get("duration", 8), is_shorts)
    
    def _generate_ai_image(self, media_info: Dict, output_path: Path, is_shorts: bool = False, negative_prompt: str = "") -> bool:
        """Generate an AI image and convert to video"""
        if not self.image_provider:
            return self._create_color_video(output_path, media_info.get("duration", 8), is_shorts)
        
        prompt = media_info.get("prompt", "abstract background")
        duration = media_info.get("duration", 8)
        
        # Use negative prompt from visual plan if provided, otherwise use default in image provider
        neg = negative_prompt or media_info.get("negative_prompt", "")
        
        # Generate image at lower resolution for faster generation
        width, height = (512, 768) if is_shorts else (768, 512)
        image_path = output_path.with_suffix('.png')
        
        print(f"   🎨 Generating: {prompt[:50]}...")
        if not self.image_provider.generate_image(prompt, image_path, width=width, height=height, negative_prompt=neg):
            return self._create_color_video(output_path, duration, is_shorts)
        
        # Convert image to video with Ken Burns effect
        return self._image_to_video_kenburns(image_path, output_path, duration, is_shorts)
    
    def _create_color_video(self, output_path: Path, duration: float, is_shorts: bool = False) -> bool:
        """Create a colored background video"""
        colors = ["#1a1a2e", "#16213e", "#0f3460", "#533483", "#e94560", "#1b262c"]
        color = random.choice(colors)
        
        resolution = "1080x1920" if is_shorts else "1920x1080"
        
        cmd = [
            self.ffmpeg_binary, "-y",
            "-f", "lavfi",
            "-i", f"color=c={color}:s={resolution}:r=30:d={min(duration, 20)}",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            str(output_path)
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=30)
            return True
        except Exception as e:
            print(f"Failed to create color video: {e}")
            return False
    
    def _image_to_video(self, image_path: Path, duration: float, is_shorts: bool = False) -> bool:
        """Convert an image to a video with Ken Burns effect"""
        video_path = image_path.with_suffix('.mp4')
        
        scale_crop = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='min(zoom+0.001,1.2)':d=1:s=1080x1920" if is_shorts else \
                    "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,zoompan=z='min(zoom+0.001,1.2)':d=1:s=1920x1080"
        
        cmd = [
            self.ffmpeg_binary, "-y",
            "-loop", "1",
            "-i", str(image_path),
            "-c:v", "libx264",
            "-t", str(duration),
            "-pix_fmt", "yuv420p",
            "-vf", scale_crop,
            str(video_path)
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=30)
            # Replace image with video
            image_path.unlink()
            video_path.rename(image_path)
            return True
        except:
            return True  # Keep original image as-is
    
    def _image_to_video_kenburns(self, image_path: Path, output_path: Path, duration: float, is_shorts: bool = False) -> bool:
        """Convert an AI-generated image to video with smooth Ken Burns effect"""
        # Ensure output is .mp4
        output_path = output_path.with_suffix('.mp4')
        
        # Calculate zoom parameters for smooth Ken Burns
        fps = 30
        total_frames = int(duration * fps)
        
        scale = "scale=1440:2560" if is_shorts else "scale=2560:1440"
        res = "1080x1920" if is_shorts else "1920x1080"
        
        cmd = [
            self.ffmpeg_binary, "-y",
            "-loop", "1",
            "-i", str(image_path),
            "-c:v", "libx264",
            "-t", str(duration),
            "-pix_fmt", "yuv420p",
            "-vf", f"{scale},zoompan=z='1.1+0.1*on/{total_frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={res}:fps={fps}",
            "-r", str(fps),
            str(output_path)
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=60)
            # Clean up the source image
            image_path.unlink(missing_ok=True)
            return True
        except Exception as e:
            print(f"   ⚠ Ken Burns conversion failed: {e}")
            # Try simpler conversion
            return self._simple_image_to_video(image_path, output_path, duration, is_shorts)
    
    def _simple_image_to_video(self, image_path: Path, output_path: Path, duration: float, is_shorts: bool = False) -> bool:
        """Simple image to video conversion without effects"""
        resolution = "1080:1920" if is_shorts else "1920:1080"
        cmd = [
            self.ffmpeg_binary, "-y",
            "-loop", "1",
            "-i", str(image_path),
            "-c:v", "libx264",
            "-t", str(duration),
            "-pix_fmt", "yuv420p",
            "-vf", f"scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2",
            str(output_path)
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=30)
            image_path.unlink(missing_ok=True)
            return True
        except:
            return False
    
    def _crop_to_shorts(self, video_path: Path) -> bool:
        """Crop 16:9 video to 9:16"""
        temp_path = video_path.with_suffix('.tmp.mp4')
        
        cmd = [
            self.ffmpeg_binary, "-y",
            "-i", str(video_path),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-vf", "scale=-1:1920,crop=1080:1920:((iw-1080)/2):0",
            str(temp_path)
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=60)
            video_path.unlink()
            temp_path.rename(video_path)
            return True
        except Exception as e:
            print(f"Failed to crop to shorts: {e}")
            if temp_path.exists():
                temp_path.unlink()
            return False
    
    def generate_thumbnail(self, title: str, output_path: Path) -> bool:
        """Generate a thumbnail with text overlay"""
        # Clean title for display
        display_text = title[:45] + "..." if len(title) > 45 else title
        display_text = display_text.replace("'", "\\'").replace('"', '\\"')
        
        # Random gradient colors
        gradients = [
            ("ff6b6b", "4ecdc4"),
            ("a8e6cf", "dcedc1"),
            ("ffd93d", "ff6b6b"),
            ("6c5ce7", "a29bfe"),
            ("fd79a8", "e84393"),
        ]
        c1, c2 = random.choice(gradients)
        
        cmd = [
            self.ffmpeg_binary, "-y",
            "-f", "lavfi",
            "-i", f"gradients=s=1280x720:c0=#{c1}:c1=#{c2}:duration=1",
            "-vf", f"drawtext=text='{display_text}':fontsize=56:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2:shadowcolor=black:shadowx=3:shadowy=3",
            "-frames:v", "1",
            str(output_path)
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=10)
            return True
        except:
            # Simpler fallback without gradient
            cmd_simple = [
                self.ffmpeg_binary, "-y",
                "-f", "lavfi",
                "-i", "color=c=#4a90d9:s=1280x720",
                "-vf", f"drawtext=text='{display_text}':fontsize=56:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2",
                "-frames:v", "1",
                str(output_path)
            ]
            try:
                subprocess.run(cmd_simple, capture_output=True, check=True, timeout=10)
                return True
            except Exception as e:
                print(f"Thumbnail generation failed: {e}")
                return False


def get_media_provider(config: Dict, image_provider=None) -> MediaProvider:
    """Factory function to get media provider"""
    if image_provider and image_provider.is_available():
        print("✓ Media provider initialized (AI Images + Pexels + Wikimedia)")
    else:
        print("✓ Media provider initialized (Pexels + Wikimedia)")
    return MediaProvider(config, image_provider)

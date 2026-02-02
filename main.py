#!/usr/bin/env python3
"""
Automated YouTube Video Creator
Single entry point for the entire video creation pipeline.

Usage:
    python main.py --topic "Your Video Topic"
    python main.py --channel my_channel --count 3
    python main.py --topic "Test" --dry-run
"""

import os
import sys
import time

# Fix Windows console encoding for emoji support
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import shutil
import argparse
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

# Load environment variables from .env file if it exists
from dotenv import load_dotenv
load_dotenv()

# Add providers to path
sys.path.insert(0, str(Path(__file__).parent))

from providers import get_ai_provider, get_voice_provider, get_media_provider, get_image_provider, get_research_provider, YouTubeUploader
from config import load_config


class VideoCreator:
    """Main orchestrator for automated video creation"""
    
    def __init__(self, config_path: str = "config.json"):
        print("🎬 Initializing Video Creator")
        print("=" * 50)
        
        self.config = load_config(config_path)
        
        # Initialize providers with auto-fallback
        self.ai = get_ai_provider(self.config)
        self.voice = get_voice_provider(self.config)
        self.image = get_image_provider(self.config)
        self.media = get_media_provider(self.config, self.image)
        self.research = get_research_provider(self.config)
        self.youtube = YouTubeUploader(self.config)
        
        # Setup directories
        self.output_dir = Path("output")
        self.temp_dir = Path("temp")
        self.output_dir.mkdir(exist_ok=True)
        self.temp_dir.mkdir(exist_ok=True)
        
        print("=" * 50)
        print()
        
        # FFmpeg binary path
        self.ffmpeg_binary = os.getenv("FFMPEG_BINARY", "ffmpeg")
    
    def create_video(self, topic: str, output_dir: Optional[Path] = None, video_type: str = "video", auto_shorts: bool = False) -> Optional[Dict]:
        """
        Create a complete video from a topic.
        video_type: 'video' (16:9) or 'shorts' (9:16)
        auto_shorts: if True and video_type='video', generate accompany shorts
        """
        output_dir = output_dir or self.output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        
        is_shorts = (video_type == "shorts")
        print(f"🎬 Creating {video_type}: {topic}")
        print("-" * 40)
        
        # Step 1: Research topic (if available)
        print("🔎 Researching topic...")
        research_context = self.research.search(topic)
        if research_context:
            print("   ✓ Research gathered")
            
        # Step 2: Generate content with AI
        print(f"   ✓ Title: {content['title']}")
        print(f"   ✓ Segments: {len(content['segments'])}")
        
        # Step 3: Generate Visual Plan (Dedicated Pass)
        print("🎨 Generating visual plan...")
        visual_plan = self.ai.generate_visual_plan(content['segments'], topic)
        content['visual_plan'] = visual_plan
        
        # Step 4: Save prompts for review
        self._save_prompts(content, output_dir)
        
        # Step 5: Produce Video from Content
        result = self.produce_video(content, output_dir, is_shorts)
        
        # Step 6: Auto-Generate Shorts
        if auto_shorts and not is_shorts and result:
            print("\n📱 Generating Auto-Shorts highlights...")
            shorts_contents = self.ai.generate_shorts_from_long(content, count=2)
            
            shorts_results = []
            for i, short_content in enumerate(shorts_contents):
                print(f"\n🎬 Creating Highlight Short {i+1}: {short_content['title']}")
                
                # Create subfolder for shorts
                shorts_dir = output_dir / "shorts"
                shorts_dir.mkdir(exist_ok=True)
                
                # Each short needs its own visual plan
                print("🎨 Planning visuals for short...")
                short_content['visual_plan'] = self.ai.generate_visual_plan(short_content['segments'], short_content['title'])
                
                short_result = self.produce_video(short_content, shorts_dir, is_shorts=True)
                if short_result:
                    shorts_results.append(short_result)
            
            result["shorts"] = shorts_results
            
        return result

    def _save_prompts(self, content: Dict, output_dir: Path):
        """Save structured prompts to JSON for review/editing"""
        import json
        prompts_path = output_dir / "prompts.json"
        try:
            with open(prompts_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "title": content.get("title"),
                    "topic": content.get("topic"),
                    "visual_plan": content.get("visual_plan", [])
                }, f, indent=4)
            print(f"   ✓ Visual plan saved to: {prompts_path}")
        except Exception as e:
            print(f"   ⚠ Failed to save prompts.json: {e}")

    def produce_video(self, content: Dict, output_dir: Path, is_shorts: bool = False) -> Optional[Dict]:
        """Produce video from content (Voice -> Media -> Assemble)"""
        
        # Validate content has segments
        segments = content.get("segments", [])
        if not segments:
            print("❌ No script segments to produce video from. Script generation may have failed.")
            return None
        
        # Step 1: Generate voiceover
        print("🎙️ Generating voiceover...")
        full_script = " ".join(seg["text"] for seg in segments)
        voiceover_path = self.voice.generate_voiceover(full_script)
        if voiceover_path:
            print(f"   ✓ Voiceover: {voiceover_path}")
        else:
            print("   ⚠ No voiceover (video will be silent)")
        
        # Step 2: Gather media assets
        print("🎥 Gathering footage...")
        footage_clips = self._gather_footage(content, is_shorts)
        print(f"   ✓ Clips: {len(footage_clips)}")
        
        # Step 3: Assemble video
        print("🔧 Assembling video...")
        video_path = self._assemble_video(
            content, footage_clips, voiceover_path, output_dir, is_shorts
        )
        if not video_path:
            print("❌ Failed to assemble video")
            return None
        print(f"   ✓ Video: {video_path}")
        
        # Step 4: Generate thumbnail
        print("🖼️ Generating thumbnail...")
        thumbnail_path = output_dir / f"{self._sanitize(content['title'])}_thumb.png"
        if self.media.generate_thumbnail(content["title"], thumbnail_path):
            print(f"   ✓ Thumbnail: {thumbnail_path}")
        else:
            thumbnail_path = None
        
        print("-" * 40)
        print(f"✅ Video complete: {video_path}")
        print()
        
        return {
            "video_path": str(video_path),
            "title": content["title"],
            "description": content["description"],
            "tags": content["tags"],
            "thumbnail_path": str(thumbnail_path) if thumbnail_path else None
        }
    
    def _gather_footage(self, content: Dict, is_shorts: bool = False) -> List[Path]:
        """Download/generate footage using the visual plan"""
        clips = []
        media_dir = self.temp_dir / "media"
        media_dir.mkdir(exist_ok=True)
        
        segments = content.get("segments", [])
        visual_plan = {p['segment_index']: p for p in content.get('visual_plan', [])}
        
        for i, segment in enumerate(segments):
            seg_idx = i + 1
            plan_item = visual_plan.get(seg_idx, {})
            
            # Use planned prompt, fall back to basic extraction
            query = plan_item.get("prompt", "")
            negative_prompt = plan_item.get("negative_prompt", "")
            
            if not query:
                # Fallback if no visual plan exists for this segment
                query = self._extract_visual_prompt(segment.get("text", ""))
                query = self._enhance_visual_prompt(query, segment.get("text", ""))
            
            query = query.strip()
            if len(query) < 3:
                query = "abstract background"
            
            # Search for footage / Generate image
            # The media provider handles both stock search and AI generation based on config
            results = self.media.search_footage(query, count=1, is_shorts=is_shorts)
            if not results:
                continue
            
            # Download/Save clip
            clip_path = media_dir / f"clip_{i:03d}.mp4"
            
            if self.media.download_media(results[0], clip_path, is_shorts, negative_prompt=negative_prompt):
                clips.append({
                    "path": clip_path,
                    "duration": segment.get("duration", 8)
                })
            
            time.sleep(0.5)  # Rate limiting
        
        return clips
    
    def _enhance_visual_prompt(self, hint: str, context: str = "") -> str:
        """Use AI to enhance a visual hint into a detailed SD-optimized prompt"""
        import re
        
        # Skip enhancement for already-good prompts (comma-separated elements or long)
        if len(hint.split(',')) >= 3 or len(hint) > 100:
            return hint
        
        # Skip generic/fallback hints - generate from context instead
        if hint.lower() in ('abstract background', 'background', 'scene'):
            if context:
                hint = context[:100]  # Use the script text as basis
            else:
                return hint
        
        try:
            # Use a direct, structured prompt that demands a specific output format
            enhance_prompt = f"""IMAGE PROMPT GENERATOR

INPUT: {hint}
CONTEXT: {context[:150] if context else 'general scene'}

OUTPUT FORMAT: Write ONLY the image prompt inside quotes. Nothing else.

REQUIRED ELEMENTS:
1. Subject (person/object with details)
2. Action/pose
3. Setting/location
4. Lighting type
5. Mood/atmosphere
6. Camera angle

EXAMPLE OUTPUT:
"A young explorer with weathered leather jacket discovering ancient ruins, golden sunset light streaming through crumbling stone archways, mysterious adventurous atmosphere, wide establishing shot"

YOUR OUTPUT:"""
            
            enhanced = self.ai.generate_text(enhance_prompt, max_tokens=120)
            
            if enhanced:
                # Extract content from quotes if present
                quote_match = re.search(r'"([^"]{20,})"', enhanced)
                if quote_match:
                    enhanced = quote_match.group(1)
                else:
                    # Try to find the actual prompt (skip reasoning)
                    lines = enhanced.strip().split('\n')
                    for line in lines:
                        line = line.strip().strip('"\'')
                        # Skip lines that look like reasoning
                        if line and len(line) > 20 and not any(skip in line.lower() for skip in 
                            ['we are', 'the user', 'given a', 'visual hint', 'i need', 'let me', 'okay', 'output:']):
                            enhanced = line
                            break
                    else:
                        # No good line found, use hint
                        return hint
                
                enhanced = enhanced.strip().strip('"\'')
                if len(enhanced) > 15:
                    print(f"   📸 Enhanced: {hint[:25]}... → {enhanced[:45]}...")
                    return enhanced
                    
        except Exception as e:
            print(f"   (Prompt enhancement skipped: {e})")
        
        return hint
    
    def _extract_visual_prompt(self, text: str) -> str:
        """Extract a meaningful visual prompt from script text"""
        import re
        
        # Remove markdown formatting
        clean = re.sub(r'[#*_`]', '', text)
        
        # Remove common script directions and narrator cues
        clean = re.sub(r'(SOUND|CUT TO|FADE|V\.O\.|MUSIC|SFX|NARRATOR|OPENS?|CLOSES?)[:\s]*', '', clean, flags=re.IGNORECASE)
        
        # Remove URLs
        clean = re.sub(r'https?://\S+', '', clean)
        
        # Extract bracketed visual hints like [show image of X]
        visual_hints = re.findall(r'\[([^\]]+)\]', text)
        if visual_hints:
            hint = visual_hints[0]
            # Remove action words, keep the subject
            hint = re.sub(r'(show|showing|image of|display|cut to|scene of|footage of)\s*', '', hint, flags=re.IGNORECASE)
            hint = hint.strip()
            if len(hint) > 5:
                return hint
        
        # Remove parenthetical content (usually stage directions)
        clean = re.sub(r'\([^)]+\)', '', clean)
        
        # Remove quotation marks and their content (dialogue is not visual)
        clean = re.sub(r'"[^"]*"', '', clean)
        clean = re.sub(r"'[^']*'", '', clean)
        
        # Get the main subject from the text
        sentences = re.split(r'[.!?]', clean)
        
        for sentence in sentences:
            sentence = sentence.strip()
            # Skip very short or very long sentences
            if len(sentence) < 15 or len(sentence) > 150:
                continue
            
            # Remove filler words to get core content
            filler_words = r'\b(the|a|an|and|but|or|is|are|was|were|have|has|been|being|will|would|could|should|this|that|these|those|it|its|very|really|just|also|however|therefore|furthermore|moreover|meanwhile|additionally)\b'
            core = re.sub(filler_words, '', sentence, flags=re.IGNORECASE)
            core = re.sub(r'\s+', ' ', core).strip()
            
            if len(core) > 10:
                # Limit to reasonable length for image generation
                words = core.split()[:12]
                return ' '.join(words)
        
        # Fallback: extract key phrases from the whole text
        clean = re.sub(r'\s+', ' ', clean).strip()
        if len(clean) > 10:
            words = clean.split()[:10]
            return ' '.join(words)
        
        return "abstract background"
    def _assemble_video(
        self,
        content: Dict,
        clips: List[Dict],
        voiceover_path: Optional[str],
        output_dir: Path,
        is_shorts: bool = False
    ) -> Optional[Path]:
        """Assemble clips and audio into final video"""
        
        if not clips:
            return self._create_text_video(content["title"], output_dir)
        
        output_path = output_dir / f"{self._sanitize(content['title'])}.mp4"
        
        # Create concat file for FFmpeg
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            for clip in clips:
                path = str(clip["path"].absolute()).replace('\\', '/')
                f.write(f"file '{path}'\n")
                f.write(f"duration {clip['duration']}\n")
            concat_file = f.name
        
        try:
            # Step 1: Concatenate video clips
            temp_video = self.temp_dir / "_concat.mp4"
            cmd = [
                self.ffmpeg_binary, "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", concat_file,
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-r", "30",
                str(temp_video)
            ]
            subprocess.run(cmd, capture_output=True, check=True, timeout=300)
            
            # Step 2: Add voiceover if available
            if voiceover_path and Path(voiceover_path).exists():
                cmd = [
                    self.ffmpeg_binary, "-y",
                    "-i", str(temp_video),
                    "-i", voiceover_path,
                    "-c:v", "copy",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-shortest",
                    "-map", "0:v:0",
                    "-map", "1:a:0",
                    str(output_path)
                ]
                subprocess.run(cmd, capture_output=True, check=True, timeout=120)
            else:
                # No audio - just copy video
                shutil.copy(temp_video, output_path)
            
            return output_path
            
        except subprocess.CalledProcessError as e:
            print(f"FFmpeg error: {e}")
            return self._create_text_video(content["title"], output_dir)
        finally:
            Path(concat_file).unlink(missing_ok=True)
            (self.temp_dir / "_concat.mp4").unlink(missing_ok=True)
    
    def _create_text_video(self, title: str, output_dir: Path) -> Optional[Path]:
        """Create a simple text-on-color video as fallback"""
        output_path = output_dir / f"{self._sanitize(title)}.mp4"
        text = title[:50].replace("'", "\\'")
        
        cmd = [
            self.ffmpeg_binary, "-y",
            "-f", "lavfi",
            "-i", "color=c=#1a1a2e:s=1920x1080:r=30:d=60",
            "-vf", f"drawtext=text='{text}':fontsize=64:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            str(output_path)
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=60)
            return output_path
        except Exception as e:
            print(f"Fallback video failed: {e}")
            return None
    
    def _sanitize(self, filename: str) -> str:
        """Sanitize filename for filesystem"""
        return "".join(c for c in filename if c.isalnum() or c in " -_")[:60].strip()
    
    def upload(self, video_meta: Dict, schedule_time: Optional[str] = None) -> Optional[str]:
        """Upload video to YouTube. Returns video ID."""
        if not self.youtube.is_available():
            print("⚠ YouTube upload not configured (missing client_secrets.json)")
            return None
        
        return self.youtube.upload_video(video_meta, schedule_time)
    
    def run_channel(self, channel_name: str, count: int = 1, upload: bool = False):
        """Run automated content creation for a channel"""
        
        channels = self.config.get("channels", {})
        if channel_name not in channels:
            print(f"❌ Channel '{channel_name}' not found in config")
            print(f"   Available: {list(channels.keys())}")
            return
        
        channel = channels[channel_name]
        output_dir = self.output_dir / channel_name
        
        print(f"📺 Channel: {channel.get('name', channel_name)}")
        print(f"   Niche: {channel.get('niche', 'general')}")
        print(f"   Videos: {count}")
        print()
        
        # Generate topics
        print("💡 Generating topics...")
        topics = self.ai.get_trending_topics(channel.get("niche", "general"), count)
        for i, topic in enumerate(topics, 1):
            print(f"   {i}. {topic}")
        print()
        
        # Create each video
        for i, topic in enumerate(topics):
            print(f"\n{'='*60}")
            print(f"📹 Video {i+1}/{count}")
            print(f"{'='*60}\n")
            
            video_meta = self.create_video(topic, output_dir)
            
            if video_meta and upload:
                # Schedule videos 24h apart
                schedule = None
                if i > 0:
                    from datetime import datetime, timedelta
                    schedule = (datetime.now() + timedelta(days=i)).isoformat()
                
                self.upload(video_meta, schedule)
            
            # Rate limiting between videos
            if i < len(topics) - 1:
                print("⏳ Waiting before next video...")
                time.sleep(30)
        
        print(f"\n✅ Channel automation complete!")
        print(f"   Videos saved to: {output_dir}")
    
    def cleanup(self):
        """Clean up temporary files"""
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            print("🧹 Cleaned up temp files")


def check_dependencies():
    """Check if required tools are installed"""
    try:
        subprocess.run([os.getenv("FFMPEG_BINARY", "ffmpeg"), "-version"], capture_output=True, check=True)
        return True
    except:
        print("❌ FFmpeg not found!")
        print("   Install: https://ffmpeg.org/download.html")
        print("   Windows: winget install ffmpeg")
        print("   Mac: brew install ffmpeg")
        print("   Linux: sudo apt install ffmpeg")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Automated YouTube Video Creator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --topic "History of the Internet"
  python main.py --channel tech_origin --count 3
  python main.py --topic "AI Revolution" --upload
  python main.py --topic "Test Video" --dry-run
        """
    )
    parser.add_argument("--topic", help="Create video on specific topic")
    parser.add_argument("--channel", help="Run automation for a channel from config")
    parser.add_argument("--type", choices=["video", "shorts"], default="video", help="Video type: video (16:9) or shorts (9:16)")
    parser.add_argument("--count", type=int, default=1, help="Number of videos (default: 1)")
    parser.add_argument("--upload", action="store_true", help="Upload to YouTube after creation")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without creating")
    parser.add_argument("--config", default="config.json", help="Config file path")
    
    args = parser.parse_args()
    
    # Dry run mode (doesn't need FFmpeg)
    if args.dry_run:
        print("🔍 DRY RUN MODE")
        print("-" * 40)
        config = load_config(args.config)
        
        if args.topic:
            print(f"Would create video: {args.topic}")
            print(f"Type: {args.type}")
        elif args.channel:
            ch = config.get("channels", {}).get(args.channel, {})
            print(f"Would run channel: {ch.get('name', args.channel)}")
            print(f"  Niche: {ch.get('niche', 'N/A')}")
            print(f"  Videos: {args.count}")
        
        print(f"Upload: {'Yes' if args.upload else 'No'}")
        return
    
    # Check dependencies (only for actual video creation)
    if not check_dependencies():
        sys.exit(1)
    
    # Initialize creator
    creator = VideoCreator(args.config)
    
    try:
        if args.topic:
            # Single video mode
            video_meta = creator.create_video(args.topic, video_type=args.type)
            if video_meta and args.upload:
                creator.upload(video_meta)
                
        elif args.channel:
            # Channel automation mode
            creator.run_channel(args.channel, args.count, args.upload)
            
        else:
            parser.print_help()
            
    except KeyboardInterrupt:
        print("\n⚠ Interrupted by user")
    finally:
        creator.cleanup()


if __name__ == "__main__":
    main()

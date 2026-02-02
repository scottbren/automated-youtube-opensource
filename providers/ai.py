"""
Unified AI Provider - Supports OpenRouter (paid) and Ollama (free)
Auto-falls back from paid to free if API key not available
"""

import os
import re
import requests
from abc import ABC, abstractmethod
from typing import Dict, List, Optional


class AIProvider(ABC):
    """Base class for AI providers"""
    
    @abstractmethod
    def generate_text(self, prompt: str, max_tokens: int = 1000) -> str:
        """Generate text from a prompt"""
        pass
    
    def get_trending_topics(self, niche: str, count: int = 5) -> List[str]:
        """Generate trending video topics for a niche"""
        prompt = f"""Generate {count} trending topics about {niche} that would make engaging YouTube videos.
These should be:
- Interesting to general audiences
- Based on real facts or stories
- Have viral potential
- Can be explained in 10-15 minutes

Return ONLY the topic titles, one per line, no numbering or extra text."""

        response = self.generate_text(prompt, max_tokens=300)
        topics = [t.strip().strip('-').strip('•').strip() for t in response.split('\n') if t.strip()]
        return topics[:count]
    
    def generate_story_concepts(self, topic: str, count: int = 5) -> List[Dict]:
        """Generate multiple distinct story concepts/angles for a topic"""
        prompt = f"""For the video topic "{topic}", generate {count} distinct story concepts.
        Each concept should have a unique angle, tone, and hook.
        
        Format exactly like this for each concept (use === separator):

        TITLE: [Engaging Title]
        HOOK: [The core question, mystery, or controversial statement]
        TONE: [e.g. Mysterious, Educational, Fast-paced, Humorous]
        STRUCTURE: [3-Act Structure, Hero's Journey, or Mystery/Investigation]
        ===
        """
        
        response = self.generate_text(prompt, max_tokens=1000)
        
        if not response:
            print("   ⚠ No response from AI for concept generation")
            return []
        
        concepts = []
        
        for block in response.split('==='):
            if not block.strip(): continue
            
            concept = {
                "topic": topic,
                "title": "",
                "hook": "No hook provided",
                "tone": "General"
            }
            
            for line in block.strip().split('\n'):
                line = line.strip()
                if line.upper().startswith("TITLE:"): 
                    concept["title"] = line[6:].strip()
                elif line.upper().startswith("HOOK:"): 
                    concept["hook"] = line[5:].strip()
                elif line.upper().startswith("TONE:"): 
                    concept["tone"] = line[5:].strip()
            
            if concept["title"]:
                concepts.append(concept)
        
        if not concepts:
            print(f"   ⚠ Could not parse concepts from response: {response[:200]}...")
                
        return concepts[:count]

    def develop_story_structure(self, concept: Dict, research_context: str = "", script_length: str = "medium") -> Dict:
        """Develop characters, setting, and outline before scripting"""
        
        # Outline detail based on script length
        outline_configs = {
            "short": {"beats": 3, "tokens": 400},
            "medium": {"beats": 5, "tokens": 600},
            "long": {"beats": 10, "tokens": 800},
            "extra_long": {"beats": 15, "tokens": 1200},
            "epic": {"beats": 25, "tokens": 2000},
        }
        config = outline_configs.get(script_length, outline_configs["medium"])
        
        # 1. Professionals Story Architecture (Blueprint)
        prompt1 = f"""Architect a professional story blueprint for a video titled "{concept.get('title')}".
        Topic: {concept.get('topic')}
        Tone: {concept.get('tone')}
        Hook: {concept.get('hook')}
        Preferred Framework: {concept.get('structure', '3-Act Structure')}
        
        {f'Research Context: {research_context[:2000]}' if research_context else ''}
        
        Using the {concept.get('structure', '3-Act Structure')}, define:
        1. ACT 1 (THE SETUP): The status quo, the inciting incident, and the stakes.
        2. ACT 2 (THE CONFRONTATION/EXPLORATION): The rising action, technical deep-dives (using research), and the "all is lost" moment or peak mystery.
        3. ACT 3 (THE RESOLUTION): The climax, the answer to the hook's question, and the final takeaway.
        
        NARRATOR PERSONA: (Define a specific voice like "The Enthusiastic Tech Expert" or "The Gritty Mystery Investigator").
        VISUAL ATMOSPHERE: (Color palette, lighting style, and general aesthetic).
        
        CRITICAL: Use specific facts from the research context above to ground the story."""
        
        elements_response = self.generate_text(prompt1, max_tokens=1000)
        
        if not elements_response:
             print("❌ Failed to generate story elements")
             return None
        
        # 2. Detailed Story Outline (Beats)
        prompt2 = f"""Based on the Story Blueprint, create a granular {config['beats']}-point story outline (Beats).
        
        STORY BLUEPRINT:
        {elements_response}
        
        Create {config['beats']} distinct story beats that move through the Acts seamlessly.
        For each beat:
        - BEAT ID: (e.g. BEAT_01)
        - TITLE: (Short descriptive title)
        - SUBSTANCE: (3-4 sentences of what specifically is discussed, citing research facts).
        - VISUAL DIRECTION: (What the viewer sees during this beat).
        
        Return ONLY the outline. Ensure clear progression from setup to climax."""
        
        outline_response = self.generate_text(prompt2, max_tokens=config['tokens'])
        
        if not outline_response:
            print("❌ Failed to generate story outline")
            return None
        
        return {
            "elements": elements_response,
            "outline": outline_response,
            "concept": concept
        }
    
    def generate_content_from_structure(self, structure: Dict, is_shorts: bool = False, script_length: str = "medium") -> Optional[Dict]:
        """Generate final script using the developed structure"""
        concept = structure["concept"]
        title = concept.get("title")
        elements = structure["elements"]
        outline = structure["outline"]
        
        # Script length configurations - tokens increased to ensure full scripts
        length_configs = {
            "short": {"duration": "3-5 minute", "words": "600", "min_words": 500, "tokens": 1500},
            "medium": {"duration": "7-10 minute", "words": "1200", "min_words": 1000, "tokens": 3000},
            "long": {"duration": "12-15 minute", "words": "2000", "min_words": 1800, "tokens": 4500},
            "extra_long": {"duration": "20-30 minute", "words": "3500", "min_words": 3000, "tokens": 6000},
            "epic": {"duration": "30+ minute", "words": "5500", "min_words": 5000, "tokens": 8000},
        }
        
        config = length_configs.get(script_length, length_configs["medium"])
        
        # Override for shorts
        if is_shorts:
            duration_prompt = "FAST-PACED YouTube Short (max 60 seconds)"
            word_count = "150-180 words"
            max_tokens = 500
        else:
            duration_prompt = f"{config['duration']} YouTube script"
            word_count = f"{config['words']} words"
            max_tokens = config['tokens']
        # For longer scripts, generate in chunks to avoid token limits
        if script_length in ["long", "extra_long", "epic"] and not is_shorts:
            script = self._generate_chunked_script(title, elements, outline, concept, config)
        else:
            script_prompt = f"""Write a {duration_prompt} titled "{title}".
            
            STORY BLUEPRINT:
            {elements}
            
            OUTLINE:
            {outline}
            
            IMPORTANT: This is a {duration_prompt}. You MUST write AT LEAST {config.get('min_words', 800)} words. 
            Do not summarize or skip details. Dive deep into the story beats provided in the outline.
            Target word count: {word_count} words MINIMUM.
            
            Format:
            HOOK: [opening paragraph]
            MAIN: [extensive detailed body paragraphs]
            CTA: [ending]"""
            
            script = self.generate_text(script_prompt, max_tokens=max_tokens)
        
        # Description and Tags
        desc_prompt = f"""Write a YouTube description for: "{title}" based on this hook: {concept.get('hook')}"""
        description = self.generate_text(desc_prompt, max_tokens=250)
        
        tags_prompt = f"""Generate 10 YouTube tags for: "{title}" """
        tags_response = self.generate_text(tags_prompt, max_tokens=100)
        tags = [t.strip() for t in tags_response.split(',') if t.strip()]
        
        segments = self._parse_script(script)
        
        return {
            "title": title[:60],
            "script": script,
            "topic": concept.get("topic"),
            "description": description,
            "tags": tags,
            "segments": segments,
            "structure": structure
        }
    
    def _generate_chunked_script(self, title: str, elements: str, outline: str, concept: Dict, config: Dict) -> str:
        """Generate script in chunks for longer videos (extra_long/epic)"""
        print(f"   📝 Generating script in chunks for {config['duration']} video...")
        
        # Parse outline into beats
        import re
        # Look for headers like BEAT_01, BEAT 1, 1., etc.
        beat_pattern = re.compile(r'(BEAT_?\s*\d+|SECTION\s*\d+|\d+\.\s+[A-Z\s]+:)', re.IGNORECASE)
        parts = beat_pattern.split(outline)
        
        # Re-assemble into list of (title, description)
        beat_sections = []
        for i in range(1, len(parts), 2):
            if i+1 < len(parts):
                beat_header = parts[i].strip()
                beat_content = parts[i+1].strip()
                beat_sections.append(f"{beat_header}\n{beat_content}")
        
        if not beat_sections:
            # Fallback for simple numbering
            beat_sections = [b.strip() for b in re.split(r'\n(?=\d+\.)', outline) if b.strip()]
        
        if not beat_sections:
            # Final fallback: split by double newlines
            beat_sections = [b.strip() for b in outline.split('\n\n') if b.strip() and len(b) > 20]
        
        # Generate intro
        intro_prompt = f"""Write an engaging HOOK/INTRO for a video titled "{title}".
        Tone: {concept.get('tone')}
        Setting: {elements[:500]}
        
        Write ONLY the opening 2-3 paragraphs (200-300 words).
        End with a hook that makes viewers want to continue watching."""
        
        script_parts = [self.generate_text(intro_prompt, max_tokens=500)]
        print(f"      ✓ Generated intro")
        
        # Generate each beat section
        words_per_beat = int(config['words'].split('-')[0]) // max(len(beat_sections), 1)
        
        # Keep track of what has been covered for better cohesion
        covered_topics = []
        
        for i, beat in enumerate(beat_sections):
            is_first = i == 0
            is_last = i == len(beat_sections) - 1
            
            beat_prompt = f"""Write the next part of the YouTube script for "{title}".
            
            STORY BLUEPRINT:
            {elements[:1000]}
            
            PREVIOUS CONTEXT (End of last section):
            "...{script_parts[-1][-800:] if script_parts else 'Starting the video now.'}"
            
            CURRENT BEAT TO EXPAND:
            {beat}
            
            Topics already covered: {', '.join(covered_topics[-3:])}
            
            Requirements:
            - Tone: {concept.get('tone')} (Narrator Persona: {concept.get('tone')})
            - Length: AT LEAST {words_per_beat} words.
            - COHESION: Start with a bridge sentence from the previous context.
            - DEPTH: Dive deep into the research facts in this beat. Do not be generic.
            - PACING: Keep sentences conversational but information-dense.
            
            CRITICAL: Stay on topic for THIS beat only. Do not leak into future beats."""
            
            section = self.generate_text(beat_prompt, max_tokens=1500)
            if section:
                script_parts.append(section)
                # Extract a tiny summary for context tracking
                covered_topics.append(beat.split('\n')[0][:50])
                print(f"      ✓ Generated section {i+1}/{len(beat_sections)}")
        
        # Generate conclusion/CTA
        outro_prompt = f"""Write a compelling CONCLUSION and CALL-TO-ACTION for "{title}".
        
        Previous content ending: {script_parts[-1][-300:] if script_parts else ''}
        Theme: {elements[:300]}
        
        Write ONLY the final 2-3 paragraphs (150-200 words).
        Include a strong call-to-action for engagement."""
        
        script_parts.append(self.generate_text(outro_prompt, max_tokens=400))
        print(f"      ✓ Generated conclusion")
        
        return "\n\n".join(filter(None, script_parts))
    
    def generate_visual_plan(self, segments: List[Dict], topic: str) -> List[Dict]:
        """
        Generate a comprehensive visual plan with high-quality SD prompts for each segment.
        Returns a list of prompts mapped to segments.
        """
        import json
        
        print(f"   🎨 Planning visuals for {len(segments)} segments...")
        
        visual_plan = []
        
        # We group segments to give AI more context per prompt generation call
        # but ask for specific prompts per segment
        chunk_size = 3
        for i in range(0, len(segments), chunk_size):
            chunk = segments[i:i + chunk_size]
            
            context_text = "\n".join([f"SEGMENT {j+i+1}: {seg['text']}" for j, seg in enumerate(chunk)])
            
            prompt = f"""VIDEO VISUAL PLANNER
Topic: {topic}

For each segment below, create a professional Stable Diffusion image prompt.
The images should tell a consistent visual story.

SEGMENTS:
{context_text}

FORMAT:
Return a JSON array of objects. Each object MUST have:
- "segment_index": (integer, starting from {i+1})
- "prompt": "A detailed SD prompt including: subject, action, environment, lighting, mood, camera angle"
- "negative_prompt": "Specific things to avoid for this image"

Requirements for each prompt:
1. High Detail: Describe textures, materials, and specific facial features.
2. Cinematic: Use lighting terms like "volumetric lighting", "rim lighting", "golden hour".
3. Consistency: Ensure characters or settings remain consistent across segments.
4. Variety: Use different camera angles (wide, close-up, Dutch angle).

RETURN ONLY THE JSON ARRAY."""

            response = self.generate_text(prompt, max_tokens=2000)
            
            try:
                # Extract JSON if there's markdown or extra text
                json_match = re.search(r'\[\s*\{.*\}\s*\]', response, re.DOTALL)
                if json_match:
                    chunk_plan = json.loads(json_match.group(0))
                else:
                    chunk_plan = json.loads(response)
                
                visual_plan.extend(chunk_plan)
                print(f"      ✓ Planned visuals for segments {i+1} to {min(i+chunk_size, len(segments))}")
                
            except Exception as e:
                print(f"      ⚠ Failed to parse visual plan for chunk {i//chunk_size + 1}: {e}")
                # Fallback: simple prompts
                for j, seg in enumerate(chunk):
                    visual_plan.append({
                        "segment_index": i + j + 1,
                        "prompt": f"Professional cinematic image for: {seg['text'][:100]}",
                        "negative_prompt": ""
                    })
        
        return visual_plan
    
    def generate_content(self, topic: str, research_context: str = "", is_shorts: bool = False) -> Optional[Dict]:
        """Generate complete video content: title, script, description, tags"""
        
        # Generate title
        title_prompt = f"""Create an engaging {'YouTube Shorts' if is_shorts else 'YouTube'} title (max 60 characters) for: "{topic}"
The title should create curiosity and be clickable but NOT clickbait.
Return ONLY the title, nothing else."""
        
        title = self.generate_text(title_prompt, max_tokens=60).strip().strip('"')
        
        # Build script prompt with research context if available
        context_block = ""
        if research_context:
            context_block = f"""
USE THE FOLLOWING REAL-WORLD RESEARCH TO WRITE THE SCRIPT:
---
{research_context}
---
"""
        
        # Generate script
        duration_prompt = "FAST-PACED YouTube Short (max 60 seconds)" if is_shorts else "10-15 minute YouTube script"
        word_count = "150-180 words" if is_shorts else "1500-2000 words"
        
        script_prompt = f"""Write a {duration_prompt} about: "{topic}"

{context_block}

Requirements:
- Hook viewers in first 15 seconds
- Include 5-8 key points with details
- Keep sentences short and conversational
- Add visual cues in brackets like [show image of X]
- End with a call-to-action

Format:
HOOK: [opening 2-3 sentences]
MAIN: [main content]
CTA: [ending]

Target: {word_count}."""

        script = self.generate_text(script_prompt, max_tokens=3000)
        
        # Generate description
        desc_prompt = f"""Write a YouTube description for: "{title}"
Include: brief summary, what viewers learn, call-to-action.
Keep it under 200 words."""

        description = self.generate_text(desc_prompt, max_tokens=250)
        
        # Generate tags
        tags_prompt = f"""Generate 10 YouTube tags for: "{title}"
Return as comma-separated list."""

        tags_response = self.generate_text(tags_prompt, max_tokens=100)
        tags = [t.strip() for t in tags_response.split(',') if t.strip()]
        
        # Parse script into segments
        segments = self._parse_script(script)
        
        return {
            "title": title[:60],
            "script": script,
            "topic": topic
        }

    def generate_shorts_from_long(self, long_content: Dict, count: int = 1) -> List[Dict]:
        """Generate short video scripts based on highlights from a long video script"""
        topic = long_content["topic"]
        full_script = long_content["script"]
        
        prompt = f"""Analyze this long YouTube script about "{topic}" and identify {count} viral/interesting standalone moments.
        
        For each moment, rewrite it as a COMPLETE YouTube Shorts script (30-60 seconds).
        
        Requirements for each Short:
        - Must have a Hook, Body, and CTA.
        - Must be standalone (make sense without the rest of the video).
        - Must be exciting and fast-paced.
        
        Format your response EXACTLY like this for each short (use --- separator):
        
        TITLE: [Clickable Title]
        SCRIPT:
        [Script content with visual cues in brackets]
        ---
        """
        
        # Only pass first 4000 chars of script to avoid token limits
        prompt += f"\n\nSOURCE SCRIPT:\n{full_script[:4000]}"
        
        response = self.generate_text(prompt, max_tokens=1500)
        
        shorts_list = []
        raw_shorts = response.split('---')
        
        for raw_short in raw_shorts:
            if not raw_short.strip():
                continue
                
            lines = raw_short.strip().split('\n')
            title = ""
            script_lines = []
            
            mode = "search" # search, script
            
            for line in lines:
                line = line.strip()
                if line.startswith("TITLE:"):
                    title = line.replace("TITLE:", "").strip()
                elif line.startswith("SCRIPT:"):
                    mode = "script"
                elif mode == "script" and line:
                    script_lines.append(line)
            
            if title and script_lines:
                full_short_script = "\n".join(script_lines)
                segments = self._parse_script(full_short_script)
                
                shorts_list.append({
                    "title": title,
                    "script": full_short_script,
                    "segments": segments,
                    "description": f"Highlight from: {topic} #shorts",
                    "tags": ["shorts", "highlight", topic.lower().replace(" ", "")],
                    "topic": topic
                })
        
        return shorts_list[:count]
    
    def _parse_script(self, script: str) -> List[Dict]:
        """Parse script into timed segments with visual hints"""
        segments = []
        
        for line in script.split('\n'):
            line = line.strip()
            if not line or line.startswith(('HOOK:', 'MAIN:', 'CTA:')):
                continue
            
            # Extract visual hints - prefer [VISUAL: ...] format, fall back to [...]
            visual_hint = None
            
            # Look for [VISUAL: detailed description] first
            visual_match = re.search(r'\[VISUAL:\s*([^\]]+)\]', line, re.IGNORECASE)
            if visual_match:
                visual_hint = visual_match.group(1).strip()
                line = re.sub(r'\[VISUAL:[^\]]+\]', '', line, flags=re.IGNORECASE).strip()
            else:
                # Fall back to any [bracketed content]
                match = re.search(r'\[([^\]]+)\]', line)
                if match:
                    hint = match.group(1)
                    # Skip if it's a stage direction, extract if it's visual
                    if not re.match(r'^(show|image|display|cut to|fade|sound|music)', hint.lower()):
                        visual_hint = hint
                    else:
                        # Clean up old-style hints
                        visual_hint = re.sub(r'^(show|image of|display|cut to|scene of)\s*', '', hint, flags=re.IGNORECASE)
                    line = re.sub(r'\[[^\]]+\]', '', line).strip()
            
            if not line:
                continue
                
            # Estimate duration (~135 words/min for more natural AI pacing)
            word_count = len(line.split())
            duration = (word_count / 135) * 60
            
            # Add a safety buffer (0.5s) to ensure the visual doesn't cut off before audio ends
            duration += 0.5
            
            segments.append({
                "text": line,
                "duration": min(duration, 20),  # Cap at 20 seconds
                "visual_hint": visual_hint
            })
        
        return segments


class OpenRouterProvider(AIProvider):
    """OpenRouter API provider (supports GPT-4, Claude, etc.)"""
    
    def __init__(self, api_key: str, model: str = "openai/gpt-4o-mini"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
    
    def generate_text(self, prompt: str, max_tokens: int = 1000) -> str:
        try:
            response = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens,
                    "temperature": 0.7
                },
                timeout=60
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"OpenRouter error: {e}")
            return ""


class OllamaProvider(AIProvider):
    """Local Ollama provider (free)"""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2.5:latest"):
        self.base_url = base_url
        self.model = model
    
    def is_available(self) -> bool:
        """Check if Ollama is running"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=2)
            return response.status_code == 200
        except:
            return False
    
    def generate_text(self, prompt: str, max_tokens: int = 1000) -> str:
        import time
        import re
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                print(f"   🧠 Ollama: Sending request to {self.model} (max_tokens={max_tokens})...")
                response = requests.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {"num_predict": max_tokens}
                    },
                    timeout=600  # 10 minutes for longer scripts
                )
                response.raise_for_status()
                json_response = response.json()
                text = json_response.get("response", "")
                
                # Fallback for models that put output in 'thinking' or other fields
                if not text and "thinking" in json_response:
                    text = json_response["thinking"]
                
                # Strip thinking blocks from models like qwen3 that output <think>...</think>
                text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
                text = text.strip()
                    
                if not text:
                    print(f"   ⚠ Ollama returned empty response (attempt {attempt + 1}/{max_retries})")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)  # Exponential backoff: 1s, 2s, 4s
                        continue
                return text
                
            except requests.exceptions.Timeout:
                print(f"   ⚠ Ollama timeout (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    print(f"   ↻ Retrying in {2 ** attempt}s...")
                    time.sleep(2 ** attempt)
                    continue
                print("   ❌ All retries failed")
                return ""
                
            except Exception as e:
                print(f"   ⚠ Ollama error: {e} (attempt {attempt + 1}/{max_retries})")
                if hasattr(e, 'response') and e.response is not None:
                    print(f"   Server response: {e.response.text}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return ""
        
        return ""


def get_ai_provider(config: Dict) -> AIProvider:
    """
    Factory function to get the appropriate AI provider.
    Tries OpenRouter first, falls back to Ollama.
    """
    provider_choice = config.get("providers", {}).get("ai", "auto")
    
    # Check for OpenRouter API key
    openrouter_key = os.getenv("OPENROUTER_API_KEY") or config.get("openrouter", {}).get("api_key", "")
    openrouter_model = config.get("openrouter", {}).get("model", "openai/gpt-4o-mini")
    
    # Check for Ollama settings
    ollama_url = os.getenv("OLLAMA_BASE_URL") or config.get("ollama", {}).get("base_url", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL") or config.get("ollama", {}).get("model", "qwen2.5:latest")
    
    if provider_choice == "openrouter" or (provider_choice == "auto" and openrouter_key):
        if openrouter_key and openrouter_key != "YOUR_API_KEY":
            print("✓ Using OpenRouter for AI")
            return OpenRouterProvider(openrouter_key, openrouter_model)
    
    if provider_choice in ("ollama", "auto"):
        ollama = OllamaProvider(ollama_url, ollama_model)
        if ollama.is_available():
            print("✓ Using Ollama for AI (local)")
            return ollama
        elif provider_choice == "ollama":
            print("⚠ Ollama requested but not available")
    
    # Last resort: try OpenRouter anyway
    if openrouter_key and openrouter_key != "YOUR_API_KEY":
        print("✓ Falling back to OpenRouter for AI")
        return OpenRouterProvider(openrouter_key, openrouter_model)
    
    raise RuntimeError("No AI provider available. Set OPENROUTER_API_KEY or run Ollama locally.")

"""
YouTube Uploader - Handles OAuth authentication and video uploads
"""

import os
import json
from pathlib import Path
from typing import Dict, Optional

# Google API imports are optional
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    GOOGLE_APIS_AVAILABLE = True
except ImportError:
    GOOGLE_APIS_AVAILABLE = False


class YouTubeUploader:
    """YouTube video uploader with OAuth2 authentication"""
    
    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
    
    def __init__(self, config: Dict):
        self.config = config
        self.youtube = None
        self._authenticated = False
    
    def is_available(self) -> bool:
        """Check if YouTube upload is possible"""
        if not GOOGLE_APIS_AVAILABLE:
            return False
        return Path("client_secrets.json").exists()
    
    def authenticate(self) -> bool:
        """Authenticate with YouTube API"""
        if self._authenticated and self.youtube:
            return True
        
        if not self.is_available():
            print("⚠ client_secrets.json not found - YouTube upload disabled")
            print("  Download from: Google Cloud Console > APIs > OAuth 2.0")
            return False
        
        try:
            creds = None
            
            # Load existing token
            if Path("token.json").exists():
                creds = Credentials.from_authorized_user_file("token.json", self.SCOPES)
            
            # Refresh or create new credentials
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        "client_secrets.json", self.SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                
                # Save credentials
                with open("token.json", 'w') as f:
                    f.write(creds.to_json())
            
            self.youtube = build("youtube", "v3", credentials=creds)
            self._authenticated = True
            print("✓ Authenticated with YouTube")
            return True
            
        except Exception as e:
            print(f"YouTube authentication failed: {e}")
            return False
    
    def upload_video(self, video_meta: Dict, schedule_time: Optional[str] = None) -> Optional[str]:
        """
        Upload video to YouTube.
        Returns video ID on success, None on failure.
        """
        if not self.authenticate():
            return None
        
        video_path = video_meta.get("video_path")
        if not video_path or not Path(video_path).exists():
            print(f"Video file not found: {video_path}")
            return None
        
        try:
            privacy = self.config.get("youtube", {}).get("privacy_status", "private")
            
            body = {
                "snippet": {
                    "title": video_meta["title"][:100],
                    "description": video_meta.get("description", "")[:5000],
                    "tags": video_meta.get("tags", [])[:500],
                    "categoryId": "22"  # People & Blogs
                },
                "status": {
                    "privacyStatus": privacy,
                    "selfDeclaredMadeForKids": False
                }
            }
            
            # Add scheduled publish time if provided
            if schedule_time and privacy == "private":
                body["status"]["privacyStatus"] = "private"
                body["status"]["publishAt"] = schedule_time
            
            media = MediaFileUpload(
                video_path,
                mimetype="video/mp4",
                resumable=True,
                chunksize=1024*1024
            )
            
            print(f"⏳ Uploading: {video_meta['title'][:50]}...")
            
            request = self.youtube.videos().insert(
                part=",".join(body.keys()),
                body=body,
                media_body=media
            )
            
            # Execute with progress
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    percent = int(status.progress() * 100)
                    print(f"   Uploaded {percent}%")
            
            video_id = response["id"]
            print(f"✓ Uploaded! Video ID: {video_id}")
            print(f"  URL: https://youtube.com/watch?v={video_id}")
            
            # Upload thumbnail
            thumbnail = video_meta.get("thumbnail_path")
            if thumbnail and Path(thumbnail).exists():
                self._upload_thumbnail(video_id, thumbnail)
            
            return video_id
            
        except Exception as e:
            print(f"Upload failed: {e}")
            return None
    
    def _upload_thumbnail(self, video_id: str, thumbnail_path: str):
        """Upload custom thumbnail for video"""
        try:
            self.youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumbnail_path)
            ).execute()
            print("✓ Thumbnail uploaded")
        except Exception as e:
            print(f"Thumbnail upload failed: {e}")
    
    def list_channels(self) -> list:
        """List authenticated user's YouTube channels"""
        if not self.authenticate():
            return []
        
        try:
            response = self.youtube.channels().list(
                part="snippet",
                mine=True
            ).execute()
            
            return [
                {"id": ch["id"], "title": ch["snippet"]["title"]}
                for ch in response.get("items", [])
            ]
        except:
            return []

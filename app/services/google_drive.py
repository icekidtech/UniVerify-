from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build # type: ignore
from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload # type: ignore
import os
import io
import json
import base64
from typing import Optional

class GoogleDriveService:
    def __init__(self):
        """Initialize Google Drive service with service account credentials"""
        try:
            # Try environment variable first (Render production)
            creds_json_b64 = os.getenv("GOOGLE_DRIVE_CREDENTIALS_JSON")
            
            if creds_json_b64:
                # Decode base64
                creds_json = base64.b64decode(creds_json_b64).decode('utf-8')
                creds_dict = json.loads(creds_json)
                self.credentials = Credentials.from_service_account_info( # type: ignore
                    creds_dict,
                    scopes=['https://www.googleapis.com/auth/drive.file']
                )
                print("✅ Using credentials from environment variable")
            else:
                # Fall back to file (local development)
                creds_file = os.getenv("GOOGLE_DRIVE_CREDENTIALS_PATH", "univerify-478905-c391e8e11a9f.json")
                self.credentials = Credentials.from_service_account_file( # type: ignore
                    creds_file,
                    scopes=['https://www.googleapis.com/auth/drive.file']
                )
                print(f"✅ Using credentials from file: {creds_file}")
            
            self.service = build('drive', 'v3', credentials=self.credentials) # type: ignore
            self.root_folder_id = os.getenv("GOOGLE_DRIVE_FOLDER_ID")
            print(f"✅ Google Drive service initialized")
        except Exception as e:
            print(f"❌ Google Drive init failed: {str(e)}")
            self.service = None
    
    def create_folder(self, folder_name: str, parent_folder_id: Optional[str] = None) -> Optional[str]:
        """Create a folder in Google Drive"""
        if not self.service: # type: ignore
            return None
        
        try:
            parent = parent_folder_id or self.root_folder_id
            
            file_metadata = { # type: ignore
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent]
            }
            
            folder = self.service.files().create(body=file_metadata, fields='id').execute() # type: ignore
            print(f"✅ Created folder: {folder_name} ({folder.get('id')})") # type: ignore
            return folder.get('id') # type: ignore
        except Exception as e:
            print(f"❌ Error creating folder: {str(e)}")
            return None
    
    def upload_file(
        self, 
        file_path: str, 
        file_name: str,
        parent_folder_id: Optional[str] = None
    ) -> Optional[str]:
        """Upload file to Google Drive and return shareable link"""
        if not self.service: # type: ignore
            return None
        
        try:
            parent = parent_folder_id or self.root_folder_id
            
            file_metadata = { # type: ignore
                'name': file_name,
                'parents': [parent]
            }
            
            media = MediaFileUpload(file_path, mimetype='image/jpeg')
            file = self.service.files().create( # type: ignore
                body=file_metadata,
                media_body=media,
                fields='id, webViewLink'
            ).execute()
            
            file_id = file.get('id') # type: ignore
            
            # Make file publicly viewable
            self.service.permissions().create( # type: ignore
                fileId=file_id,
                body={'role': 'reader', 'type': 'anyone'}
            ).execute()
            
            # Return Google Drive link
            drive_link = f"https://drive.google.com/file/d/{file_id}/view"
            print(f"✅ Uploaded: {file_name} → {drive_link}")
            return drive_link
        except Exception as e:
            print(f"❌ Error uploading file: {str(e)}")
            return None
    
    def upload_file_bytes(
        self,
        file_bytes: bytes,
        file_name: str,
        parent_folder_id: Optional[str] = None
    ) -> Optional[str]:
        """Upload file from bytes to Google Drive"""
        if not self.service: # type: ignore
            return None
        
        try:
            parent = parent_folder_id or self.root_folder_id
            
            file_metadata = { # type: ignore
                'name': file_name,
                'parents': [parent]
            }
            
            # USE MediaIoBaseUpload INSTEAD OF MediaFileUpload FOR BYTES
            file_stream = io.BytesIO(file_bytes)
            media = MediaIoBaseUpload(
                file_stream,
                mimetype='image/jpeg',
                resumable=True
            )
            
            file = self.service.files().create( # type: ignore
                body=file_metadata,
                media_body=media,
                fields='id, webViewLink'
            ).execute()
            
            file_id = file.get('id') # type: ignore
            
            # Make file publicly viewable
            self.service.permissions().create( # type: ignore
                fileId=file_id,
                body={'role': 'reader', 'type': 'anyone'}
            ).execute()
            
            drive_link = f"https://drive.google.com/file/d/{file_id}/view"
            print(f"Uploaded: {file_name} → {drive_link}")
            return drive_link
        except Exception as e:
            print(f"❌ Error uploading file bytes: {str(e)}")
            return None

# Global instance
drive_service = GoogleDriveService()
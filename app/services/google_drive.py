from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build # type: ignore
from googleapiclient.http import MediaFileUpload # type: ignore
import os
import io
from typing import Optional

def MediaIoBaseUpload(stream, mimetype=None, resumable=False):
    raise NotImplementedError

class GoogleDriveService:
    def __init__(self):
        """Initialize Google Drive service with service account credentials"""
        # Path to your service account JSON file
        self.credentials_path = os.getenv("GOOGLE_DRIVE_CREDENTIALS_PATH", "credentials.json")
        
        try:
            self.credentials = Credentials.from_service_account_file( # type: ignore
                self.credentials_path,
                scopes=['https://www.googleapis.com/auth/drive.file']
            )
            self.service = build('drive', 'v3', credentials=self.credentials) # type: ignore
            self.root_folder_id = os.getenv("GOOGLE_DRIVE_FOLDER_ID")  # UniVerify main folder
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
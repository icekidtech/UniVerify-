import cloudinary
import cloudinary.uploader
import os
from typing import Optional
import logging
import io

logger = logging.getLogger(__name__)

class CloudinaryStorageService:
    def __init__(self):
        """Initialize Cloudinary service"""
        try:
            cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
            api_key = os.getenv("CLOUDINARY_API_KEY")
            api_secret = os.getenv("CLOUDINARY_API_SECRET")
            
            if not cloud_name or not api_key or not api_secret:
                print("❌ Missing Cloudinary credentials in environment")
                print(f"   CLOUDINARY_CLOUD_NAME: {cloud_name}")
                print(f"   CLOUDINARY_API_KEY: {'set' if api_key else 'not set'}")
                print(f"   CLOUDINARY_API_SECRET: {'set' if api_secret else 'not set'}")
                self.configured = False
                return
            
            # Configure Cloudinary
            cloudinary.config( # type: ignore
                cloud_name=cloud_name,
                api_key=api_key,
                api_secret=api_secret
            )
            
            self.configured = True
            print("✅ Cloudinary Storage service initialized successfully")
            print(f"   Cloud Name: {cloud_name}")
            
        except Exception as e:
            print(f"❌ Cloudinary initialization error: {type(e).__name__}: {str(e)}")
            logger.error(f"Cloudinary init failed: {str(e)}", exc_info=True)
            self.configured = False
    
    def upload_photo(
        self,
        file_bytes: bytes,
        file_name: str,
        reg_number: str
    ) -> Optional[str]:
        """Upload photo to Cloudinary and return public URL"""
        if not self.configured:
            print("❌ Cloudinary not configured - cannot upload")
            return None
        
        try:
            sanitized_reg = reg_number.replace('/', '_').replace('\\', '_')
            public_id = f"univerify/students/{sanitized_reg}/{file_name.split('.')[0]}"
            
            print(f"📤 Uploading to Cloudinary...")
            print(f"   File: {file_name}")
            print(f"   Size: {len(file_bytes)} bytes")
            print(f"   Public ID: {public_id}")
            
            # Convert bytes to file-like object
            file_stream = io.BytesIO(file_bytes)
            
            # Upload to Cloudinary
            response = cloudinary.uploader.upload( # type: ignore
                file_stream,
                public_id=public_id,
                resource_type="image",
                folder="univerify/students",
                overwrite=False,
                quality="auto",  # Auto optimize quality
                fetch_format="auto"  # Auto format conversion
            )
            
            url = response['secure_url'] # type: ignore
            print(f"✅ Upload successful!")
            print(f"   URL: {url}")
            
            return url # type: ignore
            
        except Exception as e:
            print(f"❌ Upload failed: {type(e).__name__}: {str(e)}")
            logger.error(f"Upload error: {str(e)}", exc_info=True)
            return None

# Global instance
cloudinary_storage = CloudinaryStorageService()
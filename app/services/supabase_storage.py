from supabase import create_client, Client
import os
from typing import Optional

class SupabaseStorageService:
    def __init__(self):
        """Initialize Supabase Storage service"""
        try:
            supabase_url = os.getenv("SUPABASE_URL")
            supabase_key = os.getenv("SUPABASE_ANON_KEY")
            
            if not supabase_url or not supabase_key:
                print("❌ Missing Supabase credentials")
                self.client: Optional[Client] = None
                return
            
            # ✅ Use only required parameters
            self.client = create_client(supabase_url, supabase_key)
            self.bucket_name = "student-photos"
            print("✅ Supabase Storage service initialized")
        except TypeError as e:
            if "proxy" in str(e):
                print("⚠️ Supabase version incompatibility - upgrade with: pip install --upgrade supabase")
                self.client = None
            else:
                print(f"❌ Supabase init failed: {str(e)}")
                self.client = None
        except Exception as e:
            print(f"❌ Supabase init failed: {str(e)}")
            self.client = None
    
    def upload_photo(
        self,
        file_bytes: bytes,
        file_name: str,
        reg_number: str
    ) -> Optional[str]:
        """Upload photo to Supabase Storage and return public URL"""
        if not self.client:
            print("❌ Supabase client not initialized")
            return None
        
        try:
            # Create path: student-photos/24_SC_CO_347/photo.jpg
            sanitized_reg = reg_number.replace('/', '_').replace('\\', '_')
            file_path = f"{sanitized_reg}/{file_name}"
            
            # Upload to Supabase
            response = self.client.storage.from_(self.bucket_name).upload( # type: ignore
                file_path,
                file_bytes,
                {"contentType": "image/jpeg"} # type: ignore
            )
            
            # Get public URL
            public_url = self.client.storage.from_(self.bucket_name).get_public_url(file_path)
            
            print(f"✅ Photo uploaded to Supabase: {file_path}")
            print(f"   URL: {public_url}")
            
            return public_url
        except Exception as e:
            print(f"❌ Error uploading to Supabase: {str(e)}")
            return None

# Global instance
supabase_storage = SupabaseStorageService()
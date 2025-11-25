"""File Upload and Processing Service"""

from fastapi import UploadFile
from google.cloud import vision
from PIL import Image
import os
import uuid
import aiofiles
import logging
from typing import Dict, Any, Optional
import PyPDF2
from io import BytesIO

logger = logging.getLogger(__name__)

class FileService:
    def __init__(self):
        self.upload_dir = os.getenv("UPLOAD_DIR", "/app/backend/uploads")
        os.makedirs(self.upload_dir, exist_ok=True)
        
        # Initialize Google Cloud Vision client
        credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        if credentials_path and os.path.exists(credentials_path):
            self.vision_client = vision.ImageAnnotatorClient()
            self.vision_enabled = True
            logger.info("Google Cloud Vision initialized")
        else:
            self.vision_client = None
            self.vision_enabled = False
            logger.warning("Google Cloud Vision not configured")
    
    async def save_file(self, file: UploadFile, user_id: str) -> Dict[str, str]:
        """Save uploaded file and return file info"""
        try:
            # Generate unique filename
            file_ext = os.path.splitext(file.filename)[1]
            unique_filename = f"{user_id}_{uuid.uuid4()}{file_ext}"
            file_path = os.path.join(self.upload_dir, unique_filename)
            
            # Save file
            async with aiofiles.open(file_path, 'wb') as out_file:
                content = await file.read()
                await out_file.write(content)
            
            # Generate URL (in production, use CDN)
            file_url = f"/uploads/{unique_filename}"
            
            return {
                "filename": unique_filename,
                "original_filename": file.filename,
                "file_path": file_path,
                "file_url": file_url,
                "content_type": file.content_type,
                "size": len(content)
            }
        
        except Exception as e:
            logger.error(f"File save failed: {e}")
            raise Exception(f"Failed to save file: {str(e)}")
    
    async def process_image(self, file_path: str) -> Dict[str, Any]:
        """Process image with Google Cloud Vision or fallback"""
        try:
            if self.vision_enabled:
                return await self._process_with_vision(file_path)
            else:
                return await self._process_basic_image(file_path)
        
        except Exception as e:
            logger.error(f"Image processing failed: {e}")
            raise Exception(f"Failed to process image: {str(e)}")
    
    async def _process_with_vision(self, file_path: str) -> Dict[str, Any]:
        """Process image with Google Cloud Vision API"""
        with open(file_path, 'rb') as image_file:
            content = image_file.read()
        
        image = vision.Image(content=content)
        
        # Detect labels
        labels_response = self.vision_client.label_detection(image=image)
        labels = [label.description for label in labels_response.label_annotations[:10]]
        
        # Detect text (OCR)
        text_response = self.vision_client.text_detection(image=image)
        text = text_response.text_annotations[0].description if text_response.text_annotations else ""
        
        # Detect objects
        objects_response = self.vision_client.object_localization(image=image)
        objects = [obj.name for obj in objects_response.localized_object_annotations]
        
        # Detect colors
        properties_response = self.vision_client.image_properties(image=image)
        dominant_colors = []
        if properties_response.image_properties_annotation.dominant_colors.colors:
            for color in properties_response.image_properties_annotation.dominant_colors.colors[:3]:
                rgb = color.color
                dominant_colors.append({
                    "r": int(rgb.red),
                    "g": int(rgb.green),
                    "b": int(rgb.blue)
                })
        
        return {
            "labels": labels,
            "text": text,
            "objects": objects,
            "colors": dominant_colors,
            "description": f"Image contains: {', '.join(labels[:5])}. Objects detected: {', '.join(objects[:3])}"
        }
    
    async def _process_basic_image(self, file_path: str) -> Dict[str, Any]:
        """Basic image processing without Vision API"""
        try:
            with Image.open(file_path) as img:
                width, height = img.size
                format_name = img.format
                
                return {
                    "width": width,
                    "height": height,
                    "format": format_name,
                    "description": f"Image file ({width}x{height})"
                }
        except Exception as e:
            return {"description": "Image file uploaded"}
    
    async def process_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extract text from PDF"""
        try:
            text_content = []
            
            with open(file_path, 'rb') as pdf_file:
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                num_pages = len(pdf_reader.pages)
                
                for page_num in range(min(num_pages, 50)):  # Limit to 50 pages
                    page = pdf_reader.pages[page_num]
                    text_content.append(page.extract_text())
            
            full_text = "\n".join(text_content)
            
            return {
                "num_pages": num_pages,
                "text": full_text[:10000],  # Limit text size
                "word_count": len(full_text.split())
            }
        
        except Exception as e:
            logger.error(f"PDF processing failed: {e}")
            raise Exception(f"Failed to process PDF: {str(e)}")
    
    async def delete_file(self, file_path: str) -> bool:
        """Delete a file"""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
            return False
        except Exception as e:
            logger.error(f"File deletion failed: {e}")
            return False
    
    def validate_file_type(self, content_type: str, allowed_types: list) -> bool:
        """Validate file type"""
        return any(content_type.startswith(allowed) for allowed in allowed_types)
    
    def validate_file_size(self, size: int, max_size_mb: int = 10) -> bool:
        """Validate file size"""
        max_size = max_size_mb * 1024 * 1024  # Convert to bytes
        return size <= max_size

# Global instance
file_service = FileService()

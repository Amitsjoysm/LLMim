"""Product Service - Handles all product-related operations"""

from motor.motor_asyncio import AsyncIOMotorDatabase
from models import Product, ProductCreate
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import uuid
from ai_engine import ai_engine
import logging

logger = logging.getLogger(__name__)

class ProductService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    async def create_product(self, user_id: str, product_data: ProductCreate) -> Product:
        """Create product based on input mode"""
        
        # Process based on input mode
        if product_data.input_mode == "manual":
            processed_data = await self._process_manual(product_data.data)
        elif product_data.input_mode == "idea":
            processed_data = await self._process_idea(product_data.data)
        elif product_data.input_mode == "url":
            processed_data = await self._process_url(product_data.data)
        elif product_data.input_mode == "image":
            processed_data = await self._process_image(product_data.data)
        elif product_data.input_mode == "pdf":
            processed_data = await self._process_pdf(product_data.data)
        elif product_data.input_mode == "social":
            processed_data = await self._process_social(product_data.data)
        else:
            raise ValueError(f"Unknown input mode: {product_data.input_mode}")
        
        # Create product object
        product = Product(
            user_id=user_id,
            input_mode=product_data.input_mode,
            **processed_data
        )
        
        # Save to database
        doc = product.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        doc['updated_at'] = doc['updated_at'].isoformat()
        
        await self.db.products.insert_one(doc)
        
        # Update user product count
        await self.db.users.update_one(
            {"id": user_id},
            {"$inc": {"product_count": 1}}
        )
        
        return product
    
    async def _process_manual(self, data: Dict) -> Dict:
        """Process manual entry"""
        return {
            "title": data.get("title", "Untitled Product"),
            "description": data.get("description", ""),
            "short_description": data.get("short_description", ""),
            "price": float(data.get("price", 0)),
            "currency": data.get("currency", "USD"),
            "type": data.get("type", "physical"),
            "images": data.get("images", []),
            "status": "draft",
            "ai_optimized": False
        }
    
    async def _process_idea(self, data: Dict) -> Dict:
        """Process idea and generate product using AI"""
        idea = data.get("idea", "")
        if not idea:
            raise ValueError("Idea text is required")
        
        # Generate product using AI
        ai_response = await ai_engine.idea_to_product(idea)
        
        if not ai_response.success:
            raise Exception(f"AI generation failed: {ai_response.error}")
        
        ai_data = ai_response.data
        
        return {
            "title": ai_data.get("title", "AI Generated Product"),
            "description": ai_data.get("description", ""),
            "short_description": ai_data.get("short_description", ""),
            "price": float(ai_data.get("suggested_price_usd", 0)),
            "currency": "USD",
            "type": ai_data.get("type", "physical"),
            "images": [],
            "status": "draft",
            "ai_optimized": True,
            "metadata": {
                "keywords": ai_data.get("keywords", [])
            }
        }
    
    async def _process_url(self, data: Dict) -> Dict:
        """Process URL and scrape product data"""
        from bs4 import BeautifulSoup
        import aiohttp
        
        url = data.get("url", "")
        if not url:
            raise ValueError("URL is required")
        
        try:
            # Simple scraping (in production, use more robust solution)
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    html = await response.text()
            
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract basic info
            title = soup.find('title')
            title_text = title.text.strip() if title else "Imported Product"
            
            description = soup.find('meta', attrs={'name': 'description'})
            description_text = description['content'] if description else ""
            
            # Use AI to enhance
            ai_response = await ai_engine.generate_product_from_description(
                f"Title: {title_text}\nDescription: {description_text}\nURL: {url}"
            )
            
            if ai_response.success:
                ai_data = ai_response.data
                return {
                    "title": ai_data.get("title", title_text),
                    "description": ai_data.get("description", description_text),
                    "short_description": ai_data.get("short_description", ""),
                    "price": float(ai_data.get("suggested_price_usd", 0)),
                    "currency": "USD",
                    "type": ai_data.get("type", "physical"),
                    "images": [],
                    "status": "draft",
                    "ai_optimized": True
                }
            else:
                # Fallback
                return {
                    "title": title_text,
                    "description": description_text,
                    "short_description": "",
                    "price": 0,
                    "currency": "USD",
                    "type": "physical",
                    "images": [],
                    "status": "draft",
                    "ai_optimized": False
                }
        
        except Exception as e:
            logger.error(f"URL processing failed: {e}")
            raise Exception(f"Failed to process URL: {str(e)}")
    
    async def _process_image(self, data: Dict) -> Dict:
        """Process image and extract product info"""
        # Simplified: In production, use Google Cloud Vision
        image_url = data.get("image_url", "")
        image_description = data.get("description", "A product image")
        
        if not image_url and not image_description:
            raise ValueError("Image URL or description required")
        
        # Use AI to analyze
        ai_response = await ai_engine.analyze_image_description(image_description)
        
        if not ai_response.success:
            raise Exception(f"Image analysis failed: {ai_response.error}")
        
        ai_data = ai_response.data
        
        return {
            "title": ai_data.get("title", "Image Product"),
            "description": f"Product identified from image. Features: {', '.join(ai_data.get('features', []))}",
            "short_description": ai_data.get("title", ""),
            "price": float(ai_data.get("suggested_price_usd", 0)),
            "currency": "USD",
            "type": "physical",
            "images": [image_url] if image_url else [],
            "status": "draft",
            "ai_optimized": True
        }
    
    async def _process_pdf(self, data: Dict) -> Dict:
        """Process PDF catalog"""
        # Simplified: Extract text and process
        pdf_text = data.get("text", "")
        
        if not pdf_text:
            raise ValueError("PDF text content required")
        
        # Use AI to structure
        ai_response = await ai_engine.generate_product_from_description(pdf_text)
        
        if not ai_response.success:
            raise Exception(f"PDF processing failed: {ai_response.error}")
        
        ai_data = ai_response.data
        
        return {
            "title": ai_data.get("title", "PDF Product"),
            "description": ai_data.get("description", ""),
            "short_description": ai_data.get("short_description", ""),
            "price": float(ai_data.get("suggested_price_usd", 0)),
            "currency": "USD",
            "type": ai_data.get("type", "physical"),
            "images": [],
            "status": "draft",
            "ai_optimized": True
        }
    
    async def _process_social(self, data: Dict) -> Dict:
        """Process social media link"""
        link = data.get("link", "")
        description = data.get("description", "")
        
        if not link and not description:
            raise ValueError("Social link or description required")
        
        # Use AI to extract
        ai_response = await ai_engine.generate_product_from_description(
            f"Social media post: {link}\n{description}"
        )
        
        if not ai_response.success:
            raise Exception(f"Social processing failed: {ai_response.error}")
        
        ai_data = ai_response.data
        
        return {
            "title": ai_data.get("title", "Social Product"),
            "description": ai_data.get("description", ""),
            "short_description": ai_data.get("short_description", ""),
            "price": float(ai_data.get("suggested_price_usd", 0)),
            "currency": "USD",
            "type": ai_data.get("type", "physical"),
            "images": [],
            "status": "draft",
            "ai_optimized": True
        }
    
    async def get_user_products(self, user_id: str, skip: int = 0, limit: int = 50) -> List[Product]:
        """Get all products for a user"""
        products = await self.db.products.find(
            {"user_id": user_id},
            {"_id": 0}
        ).skip(skip).limit(limit).to_list(limit)
        
        # Convert datetime strings back
        for p in products:
            if isinstance(p.get('created_at'), str):
                p['created_at'] = datetime.fromisoformat(p['created_at'])
            if isinstance(p.get('updated_at'), str):
                p['updated_at'] = datetime.fromisoformat(p['updated_at'])
        
        return [Product(**p) for p in products]
    
    async def get_product(self, product_id: str, user_id: Optional[str] = None) -> Optional[Product]:
        """Get a single product"""
        query = {"id": product_id}
        if user_id:
            query["user_id"] = user_id
        
        product_doc = await self.db.products.find_one(query, {"_id": 0})
        if not product_doc:
            return None
        
        if isinstance(product_doc.get('created_at'), str):
            product_doc['created_at'] = datetime.fromisoformat(product_doc['created_at'])
        if isinstance(product_doc.get('updated_at'), str):
            product_doc['updated_at'] = datetime.fromisoformat(product_doc['updated_at'])
        
        return Product(**product_doc)
    
    async def update_product(self, product_id: str, user_id: str, updates: Dict) -> bool:
        """Update product"""
        updates['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        result = await self.db.products.update_one(
            {"id": product_id, "user_id": user_id},
            {"$set": updates}
        )
        
        return result.modified_count > 0
    
    async def delete_product(self, product_id: str, user_id: str) -> bool:
        """Delete product"""
        result = await self.db.products.delete_one(
            {"id": product_id, "user_id": user_id}
        )
        
        if result.deleted_count > 0:
            await self.db.users.update_one(
                {"id": user_id},
                {"$inc": {"product_count": -1}}
            )
        
        return result.deleted_count > 0
    
    async def optimize_product(self, product_id: str, user_id: str) -> Product:
        """AI optimize existing product"""
        product = await self.get_product(product_id, user_id)
        if not product:
            raise ValueError("Product not found")
        
        # Generate SEO metadata
        seo_response = await ai_engine.generate_seo_metadata(product.title, product.description)
        
        # Generate schema markup
        schema_response = await ai_engine.generate_schema_markup(product.model_dump())
        
        # Calculate readiness score
        readiness_score = self._calculate_readiness_score(product, seo_response.success, schema_response.success)
        
        # Update product
        updates = {
            "ai_optimized": True,
            "ai_readiness_score": readiness_score
        }
        
        if seo_response.success:
            updates["metadata.seo_title"] = seo_response.data.get("seo_title")
            updates["metadata.seo_description"] = seo_response.data.get("seo_description")
            updates["metadata.keywords"] = seo_response.data.get("keywords", [])
        
        if schema_response.success:
            updates["metadata.schema_markup"] = schema_response.data
        
        await self.update_product(product_id, user_id, updates)
        
        # Return updated product
        return await self.get_product(product_id, user_id)
    
    def _calculate_readiness_score(self, product: Product, has_seo: bool, has_schema: bool) -> int:
        """Calculate AI readiness score (0-100)"""
        score = 0
        
        # Basic info (40 points)
        if product.title and len(product.title) > 10:
            score += 15
        if product.description and len(product.description) > 100:
            score += 15
        if product.price > 0:
            score += 10
        
        # Images (20 points)
        if product.images and len(product.images) > 0:
            score += 20
        
        # SEO (20 points)
        if has_seo:
            score += 20
        
        # Schema (20 points)
        if has_schema:
            score += 20
        
        return min(score, 100)

"""Micro Store Service"""

from motor.motor_asyncio import AsyncIOMotorDatabase
from models import MicroStore, MicroStoreCreate
from typing import List, Optional
from datetime import datetime, timezone
import re
import secrets

class StoreService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    def _generate_slug(self, text: str) -> str:
        """Generate URL-safe slug"""
        slug = re.sub(r'[^a-z0-9]+', '-', text.lower())
        slug = slug.strip('-')
        # Add random suffix for uniqueness
        return f"{slug}-{secrets.token_hex(4)}"
    
    async def create_store(self, user_id: str, store_data: MicroStoreCreate) -> MicroStore:
        """Create micro store"""
        # Get product to generate slug
        product = await self.db.products.find_one(
            {"id": store_data.product_id, "user_id": user_id},
            {"_id": 0}
        )
        
        if not product:
            raise ValueError("Product not found")
        
        # Generate slug
        if store_data.custom_slug:
            slug = self._generate_slug(store_data.custom_slug)
        else:
            slug = self._generate_slug(product['title'])
        
        # Check if slug exists
        existing = await self.db.micro_stores.find_one({"slug": slug})
        if existing:
            slug = f"{slug}-{secrets.token_hex(2)}"
        
        # Create store
        store = MicroStore(
            user_id=user_id,
            product_id=store_data.product_id,
            slug=slug,
            payment_links={}  # Will be populated when payment is configured
        )
        
        doc = store.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        
        await self.db.micro_stores.insert_one(doc)
        
        # Update user store count
        await self.db.users.update_one(
            {"id": user_id},
            {"$inc": {"micro_store_count": 1}}
        )
        
        return store
    
    async def get_user_stores(self, user_id: str) -> List[MicroStore]:
        """Get all stores for user"""
        stores = await self.db.micro_stores.find(
            {"user_id": user_id},
            {"_id": 0}
        ).to_list(100)
        
        for s in stores:
            if isinstance(s.get('created_at'), str):
                s['created_at'] = datetime.fromisoformat(s['created_at'])
        
        return [MicroStore(**s) for s in stores]
    
    async def get_store_by_slug(self, slug: str) -> Optional[MicroStore]:
        """Get store by slug (public)"""
        store_doc = await self.db.micro_stores.find_one({"slug": slug}, {"_id": 0})
        
        if not store_doc:
            return None
        
        if isinstance(store_doc.get('created_at'), str):
            store_doc['created_at'] = datetime.fromisoformat(store_doc['created_at'])
        
        # Increment view count
        await self.db.micro_stores.update_one(
            {"slug": slug},
            {"$inc": {"views": 1}}
        )
        
        return MicroStore(**store_doc)
    
    async def update_store(self, store_id: str, user_id: str, updates: dict) -> bool:
        """Update store"""
        result = await self.db.micro_stores.update_one(
            {"id": store_id, "user_id": user_id},
            {"$set": updates}
        )
        return result.modified_count > 0
    
    async def delete_store(self, store_id: str, user_id: str) -> bool:
        """Delete store"""
        result = await self.db.micro_stores.delete_one(
            {"id": store_id, "user_id": user_id}
        )
        
        if result.deleted_count > 0:
            await self.db.users.update_one(
                {"id": user_id},
                {"$inc": {"micro_store_count": -1}}
            )
        
        return result.deleted_count > 0

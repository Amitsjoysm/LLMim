from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, File, UploadFile, Form, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path
import os
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
import json

# Load environment
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Import models and services
from models import (
    User, UserCreate, UserLogin, TokenResponse,
    Product, ProductCreate,
    MicroStore, MicroStoreCreate,
    SubscriptionPlan, SubscriptionPlanCreate,
    PaymentSettings, PaymentSettingsUpdate,
    UsageStats, ChatGPTFeed, ChatGPTProduct
)
from auth import (
    hash_password, verify_password, create_access_token, create_refresh_token,
    get_current_user, get_current_admin, get_current_superadmin, verify_api_key,
    generate_api_key
)
from ai_engine import ai_engine
from services.product_service import ProductService
from services.store_service import StoreService
from services.file_service import file_service
from services.payment_service import PaymentService
from middleware.error_handler import setup_error_handlers
from middleware.rate_limiter import rate_limiter
from middleware.production import (
    RequestIDMiddleware, 
    StructuredLoggingMiddleware, 
    SecurityHeadersMiddleware,
    MetricsMiddleware
)
from monitoring import monitoring_router
from audit_logger import AuditLogger

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create FastAPI app
app = FastAPI(
    title="AI Commerce SaaS Platform", 
    version="1.0.0",
    description="Production-ready AI Commerce Optimization & Micro-Store Builder SaaS",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)
api_router = APIRouter(prefix="/api")

# Setup error handlers
setup_error_handlers(app)

# Add production middleware
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(MetricsMiddleware)
app.add_middleware(StructuredLoggingMiddleware)
app.add_middleware(RequestIDMiddleware)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize audit logger
audit_logger = AuditLogger(db)

# Dependency to get database
async def get_db():
    return db

# Helper to wrap auth dependencies
def get_user_dep():
    async def wrapper(credentials=Depends(HTTPBearer())):
        return await get_current_user(credentials, db)
    return wrapper

def get_admin_dep():
    async def wrapper(credentials=Depends(HTTPBearer())):
        user = await get_current_user(credentials, db)
        return await get_current_admin(user)
    return wrapper

def get_superadmin_dep():
    async def wrapper(credentials=Depends(HTTPBearer())):
        user = await get_current_user(credentials, db)
        return await get_current_superadmin(user)
    return wrapper

from fastapi.security import HTTPBearer
bearer_scheme = HTTPBearer()

# ============================================================================
# AUTHENTICATION ROUTES
# ============================================================================

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate, database: Any = Depends(get_db)):
    """Register new user"""
    from services.email_service import email_service
    
    # Check if user exists
    existing = await database.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = User(
        email=user_data.email,
        role=user_data.role,
        api_key=generate_api_key()
    )
    
    # Hash password
    password_hash = hash_password(user_data.password)
    
    # Save to database
    doc = user.model_dump()
    doc['password_hash'] = password_hash
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    
    await database.users.insert_one(doc)
    
    # Send welcome email (async, don't wait)
    try:
        await email_service.send_welcome_email(user.email, user.email.split('@')[0])
    except Exception as e:
        logger.warning(f"Welcome email failed: {e}")
    
    # Create tokens
    access_token = create_access_token({"sub": user.id, "email": user.email})
    refresh_token = create_refresh_token({"sub": user.id})
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=user
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin, database: Any = Depends(get_db)):
    """Login user"""
    # Find user
    user_doc = await database.users.find_one({"email": credentials.email})
    if not user_doc:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Verify password
    if not verify_password(credentials.password, user_doc['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Remove sensitive data
    user_doc.pop('password_hash')
    user_doc.pop('_id')
    
    if isinstance(user_doc.get('created_at'), str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    if isinstance(user_doc.get('updated_at'), str):
        user_doc['updated_at'] = datetime.fromisoformat(user_doc['updated_at'])
    
    user = User(**user_doc)
    
    # Create tokens
    access_token = create_access_token({"sub": user.id, "email": user.email})
    refresh_token = create_refresh_token({"sub": user.id})
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=user
    )

@api_router.get("/auth/me", response_model=User)
async def get_me(credentials=Depends(bearer_scheme)):
    """Get current user"""
    user = await get_current_user(credentials, db)
    return user

# ============================================================================
# PRODUCT ROUTES
# ============================================================================

@api_router.post("/products/create", response_model=Product)
async def create_product(
    product_data: ProductCreate,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Create product with AI processing"""
    current_user = await get_current_user(credentials, db)
    
    # Check product limit
    if current_user.product_count >= current_user.product_limit:
        raise HTTPException(status_code=403, detail=f"Product limit reached ({current_user.product_limit})")
    
    service = ProductService(database)
    
    try:
        product = await service.create_product(current_user.id, product_data)
        
        # Track AI usage
        await database.users.update_one(
            {"id": current_user.id},
            {"$inc": {"ai_credits_used": 1}}
        )
        
        return product
    except Exception as e:
        logger.error(f"Product creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/products/list", response_model=List[Product])
async def list_products(
    skip: int = 0,
    limit: int = 50,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """List user products"""
    current_user = await get_current_user(credentials, db)
    service = ProductService(database)
    return await service.get_user_products(current_user.id, skip, limit)

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(
    product_id: str,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Get product by ID"""
    current_user = await get_current_user(credentials, db)
    service = ProductService(database)
    product = await service.get_product(product_id, current_user.id)
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return product

@api_router.put("/products/{product_id}", response_model=dict)
async def update_product(
    product_id: str,
    updates: Dict[str, Any],
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Update product"""
    current_user = await get_current_user(credentials, db)
    service = ProductService(database)
    success = await service.update_product(product_id, current_user.id, updates)
    
    if not success:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return {"message": "Product updated successfully"}

@api_router.delete("/products/{product_id}", response_model=dict)
async def delete_product(
    product_id: str,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Delete product"""
    current_user = await get_current_user(credentials, db)
    service = ProductService(database)
    success = await service.delete_product(product_id, current_user.id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return {"message": "Product deleted successfully"}

@api_router.post("/products/{product_id}/optimize", response_model=Product)
async def optimize_product(
    product_id: str,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """AI optimize product"""
    current_user = await get_current_user(credentials, db)
    service = ProductService(database)
    
    try:
        product = await service.optimize_product(product_id, current_user.id)
        
        # Track AI usage
        await database.users.update_one(
            {"id": current_user.id},
            {"$inc": {"ai_credits_used": 2}}
        )
        
        return product
    except Exception as e:
        logger.error(f"Optimization failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# MICRO STORE ROUTES
# ============================================================================

@api_router.post("/stores/create", response_model=MicroStore)
async def create_store(
    store_data: MicroStoreCreate,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Create micro store"""
    current_user = await get_current_user(credentials, db)
    service = StoreService(database)
    
    try:
        store = await service.create_store(current_user.id, store_data)
        return store
    except Exception as e:
        logger.error(f"Store creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/stores/list", response_model=List[MicroStore])
async def list_stores(
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """List user stores"""
    current_user = await get_current_user(credentials, db)
    service = StoreService(database)
    return await service.get_user_stores(current_user.id)

@api_router.get("/stores/{slug}", response_model=dict)
async def get_store_public(slug: str, database: Any = Depends(get_db)):
    """Get store by slug (public)"""
    service = StoreService(database)
    store = await service.get_store_by_slug(slug)
    
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    
    # Get product
    product_service = ProductService(database)
    product = await product_service.get_product(store.product_id)
    
    return {
        "store": store,
        "product": product
    }

@api_router.delete("/stores/{store_id}", response_model=dict)
async def delete_store(
    store_id: str,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Delete store"""
    current_user = await get_current_user(credentials, db)
    service = StoreService(database)
    success = await service.delete_store(store_id, current_user.id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Store not found")
    
    return {"message": "Store deleted successfully"}

# ============================================================================
# AI GENERATION ROUTES
# ============================================================================

@api_router.post("/ai/generate-chatgpt-feed")
async def generate_chatgpt_feed(
    product_id: str,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Generate ChatGPT commerce feed for product"""
    current_user = await get_current_user(credentials, db)
    service = ProductService(database)
    product = await service.get_product(product_id, current_user.id)
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    ai_response = await ai_engine.generate_chatgpt_feed(product.model_dump())
    
    if not ai_response.success:
        raise HTTPException(status_code=500, detail=ai_response.error)
    
    return ai_response.data

@api_router.post("/ai/translate")
async def translate_product(
    product_id: str,
    target_language: str,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Translate product to target language"""
    current_user = await get_current_user(credentials, db)
    service = ProductService(database)
    product = await service.get_product(product_id, current_user.id)
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    ai_response = await ai_engine.translate_product(
        product.title,
        product.description,
        target_language
    )
    
    if not ai_response.success:
        raise HTTPException(status_code=500, detail=ai_response.error)
    
    # Update product with translation
    lang_code = target_language[:2].lower()
    await service.update_product(
        product_id,
        current_user.id,
        {f"multi_language.{lang_code}": ai_response.data}
    )
    
    return ai_response.data

# ============================================================================
# SUBSCRIPTION ROUTES
# ============================================================================

@api_router.get("/subscriptions/plans", response_model=List[SubscriptionPlan])
async def list_plans(database: Any = Depends(get_db)):
    """List all active subscription plans"""
    plans = await database.subscription_plans.find(
        {"active": True},
        {"_id": 0}
    ).to_list(100)
    
    for p in plans:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
    
    return [SubscriptionPlan(**p) for p in plans]

@api_router.get("/subscriptions/usage", response_model=UsageStats)
async def get_usage(credentials=Depends(bearer_scheme)):
    """Get current usage stats"""
    current_user = await get_current_user(credentials, db)
    return UsageStats(
        ai_credits_used=current_user.ai_credits_used,
        ai_credits_limit=current_user.ai_credits_limit,
        product_count=current_user.product_count,
        product_limit=current_user.product_limit,
        micro_store_count=current_user.micro_store_count,
        api_calls_today=0
    )

# ============================================================================
# ADMIN ROUTES
# ============================================================================

@api_router.get("/admin/users", response_model=List[User])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """List all users (admin only)"""
    current_user = await get_current_user(credentials, db)
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    users = await database.users.find(
        {},
        {"_id": 0, "password_hash": 0}
    ).skip(skip).limit(limit).to_list(limit)
    
    for u in users:
        if isinstance(u.get('created_at'), str):
            u['created_at'] = datetime.fromisoformat(u['created_at'])
        if isinstance(u.get('updated_at'), str):
            u['updated_at'] = datetime.fromisoformat(u['updated_at'])
    
    return [User(**u) for u in users]

@api_router.post("/admin/users/{user_id}/credits")
async def grant_credits(
    user_id: str,
    credits: int,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Grant AI credits to user"""
    current_user = await get_current_user(credentials, db)
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await database.users.update_one(
        {"id": user_id},
        {"$inc": {"ai_credits_limit": credits}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"Granted {credits} credits to user"}

@api_router.post("/admin/plans", response_model=SubscriptionPlan)
async def create_plan(
    plan_data: SubscriptionPlanCreate,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Create subscription plan"""
    current_user = await get_current_user(credentials, db)
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    plan = SubscriptionPlan(**plan_data.model_dump())
    
    doc = plan.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await database.subscription_plans.insert_one(doc)
    
    return plan

@api_router.put("/admin/plans/{plan_id}")
async def update_plan(
    plan_id: str,
    updates: Dict[str, Any],
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Update subscription plan"""
    current_user = await get_current_user(credentials, db)
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await database.subscription_plans.update_one(
        {"id": plan_id},
        {"$set": updates}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    return {"message": "Plan updated successfully"}

@api_router.put("/admin/payment-settings")
async def update_payment_settings(
    settings: PaymentSettingsUpdate,
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Update payment settings (superadmin only)"""
    current_user = await get_current_user(credentials, db)
    if current_user.role != "superadmin":
        raise HTTPException(status_code=403, detail="Superadmin access required")
    
    settings_doc = settings.model_dump(exclude_none=True)
    settings_doc['updated_by'] = current_user.id
    settings_doc['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    await database.payment_settings.update_one(
        {},
        {"$set": settings_doc},
        upsert=True
    )
    
    return {"message": "Payment settings updated successfully"}

@api_router.get("/admin/analytics")
async def get_analytics(
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Get platform analytics"""
    current_user = await get_current_user(credentials, db)
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    total_users = await database.users.count_documents({})
    total_products = await database.products.count_documents({})
    total_stores = await database.micro_stores.count_documents({})
    total_orders = await database.orders.count_documents({})
    
    # AI usage
    pipeline = [
        {"$group": {
            "_id": None,
            "total_ai_credits_used": {"$sum": "$ai_credits_used"}
        }}
    ]
    ai_usage = await database.users.aggregate(pipeline).to_list(1)
    total_ai_usage = ai_usage[0]['total_ai_credits_used'] if ai_usage else 0
    
    return {
        "total_users": total_users,
        "total_products": total_products,
        "total_stores": total_stores,
        "total_orders": total_orders,
        "total_ai_credits_used": total_ai_usage
    }

# ============================================================================
# FILE UPLOAD ROUTES
# ============================================================================

@api_router.post("/upload/image")
async def upload_image(
    file: UploadFile = File(...),
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Upload image file"""
    current_user = await get_current_user(credentials, db)
    
    # Validate file type
    if not file_service.validate_file_type(file.content_type, ["image/"]):
        raise HTTPException(status_code=400, detail="Invalid file type. Only images allowed.")
    
    # Read file to validate size
    content = await file.read()
    if not file_service.validate_file_size(len(content), max_size_mb=10):
        raise HTTPException(status_code=400, detail="File too large. Max size: 10MB")
    
    # Reset file pointer
    await file.seek(0)
    
    try:
        # Save file
        file_info = await file_service.save_file(file, current_user.id)
        
        # Process image with Vision API
        image_data = await file_service.process_image(file_info['file_path'])
        
        return {
            **file_info,
            "analysis": image_data
        }
    
    except Exception as e:
        logger.error(f"Image upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/upload/pdf")
async def upload_pdf(
    file: UploadFile = File(...),
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Upload PDF file"""
    current_user = await get_current_user(credentials, db)
    
    # Validate file type
    if not file_service.validate_file_type(file.content_type, ["application/pdf"]):
        raise HTTPException(status_code=400, detail="Invalid file type. Only PDF allowed.")
    
    # Validate file size
    content = await file.read()
    if not file_service.validate_file_size(len(content), max_size_mb=20):
        raise HTTPException(status_code=400, detail="File too large. Max size: 20MB")
    
    await file.seek(0)
    
    try:
        # Save file
        file_info = await file_service.save_file(file, current_user.id)
        
        # Extract text from PDF
        pdf_data = await file_service.process_pdf(file_info['file_path'])
        
        return {
            **file_info,
            "extracted": pdf_data
        }
    
    except Exception as e:
        logger.error(f"PDF upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# PAYMENT ROUTES
# ============================================================================

@api_router.post("/payments/create-checkout")
async def create_checkout(
    provider: str = Form(...),
    product_id: str = Form(...),
    success_url: str = Form(...),
    cancel_url: str = Form(""),
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Create payment checkout session"""
    current_user = await get_current_user(credentials, db)
    payment_service = PaymentService(database)
    
    # Get product
    product_service = ProductService(database)
    product = await product_service.get_product(product_id, current_user.id)
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    metadata = {
        "product_name": product.title,
        "product_description": product.short_description or product.description[:100],
        "product_image": product.images[0] if product.images else None
    }
    
    try:
        if provider.lower() == "stripe":
            result = await payment_service.create_stripe_checkout(
                user_id=current_user.id,
                product_id=product_id,
                amount=product.price,
                currency=product.currency,
                success_url=success_url,
                cancel_url=cancel_url or success_url,
                metadata=metadata
            )
        elif provider.lower() == "razorpay":
            result = await payment_service.create_razorpay_order(
                user_id=current_user.id,
                product_id=product_id,
                amount=product.price,
                currency=product.currency,
                metadata=metadata
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid payment provider")
        
        return result
    
    except Exception as e:
        logger.error(f"Payment checkout creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/payments/webhook/stripe")
async def stripe_webhook(
    request: Request,
    database: Any = Depends(get_db)
):
    """Handle Stripe webhooks"""
    payload = await request.body()
    signature = request.headers.get("stripe-signature", "")
    
    payment_service = PaymentService(database)
    
    try:
        result = await payment_service.handle_stripe_webhook(payload, signature)
        return result
    except Exception as e:
        logger.error(f"Stripe webhook failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/payments/webhook/razorpay")
async def razorpay_webhook(
    request: Request,
    database: Any = Depends(get_db)
):
    """Handle Razorpay webhooks"""
    payload = await request.json()
    signature = request.headers.get("x-razorpay-signature", "")
    
    payment_service = PaymentService(database)
    
    try:
        result = await payment_service.handle_razorpay_webhook(payload, signature)
        return result
    except Exception as e:
        logger.error(f"Razorpay webhook failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/subscriptions/subscribe")
async def subscribe_to_plan(
    plan_id: str,
    success_url: str,
    cancel_url: str = "",
    credentials=Depends(bearer_scheme),
    database: Any = Depends(get_db)
):
    """Subscribe to a plan"""
    current_user = await get_current_user(credentials, db)
    
    # Get plan
    plan = await database.subscription_plans.find_one({"id": plan_id}, {"_id": 0})
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    payment_service = PaymentService(database)
    
    try:
        # For now, use Stripe for subscriptions
        # In production, allow choice
        price_id = plan.get("stripe_price_id")
        if not price_id:
            raise HTTPException(status_code=400, detail="Plan not configured for Stripe")
        
        result = await payment_service.create_stripe_subscription(
            user_id=current_user.id,
            customer_email=current_user.email,
            price_id=price_id,
            success_url=success_url,
            cancel_url=cancel_url or success_url
        )
        
        return result
    
    except Exception as e:
        logger.error(f"Subscription creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/rate-limit-info")
async def get_rate_limit_info(credentials=Depends(bearer_scheme)):
    """Get rate limit information for current user"""
    current_user = await get_current_user(credentials, db)
    info = await rate_limiter.get_rate_limit_info(current_user.id, current_user.subscription_tier)
    return info

# ============================================================================
# PUBLIC API
# ============================================================================

@api_router.get("/v1/feeds/{user_id}/chatgpt", response_model=ChatGPTFeed)
async def get_chatgpt_feed(user_id: str, database: Any = Depends(get_db)):
    """Get ChatGPT commerce feed for user (public)"""
    products = await database.products.find(
        {"user_id": user_id, "status": "published"},
        {"_id": 0}
    ).to_list(100)
    
    chatgpt_products = []
    
    for p in products:
        store = await database.micro_stores.find_one(
            {"product_id": p['id']},
            {"_id": 0}
        )
        
        purchase_url = f"https://yourapp.com/p/{store['slug']}" if store else ""
        
        chatgpt_products.append(ChatGPTProduct(
            id=p['id'],
            name=p['title'],
            description=p.get('short_description', p['description'])[:200],
            price=p['price'],
            currency=p['currency'],
            image_url=p['images'][0] if p['images'] else None,
            purchase_url=purchase_url
        ))
    
    return ChatGPTFeed(
        products=chatgpt_products,
        metadata={"user_id": user_id, "generated_at": datetime.now(timezone.utc).isoformat()}
    )

# ============================================================================
# ORDERS
# ============================================================================

@api_router.get("/orders", response_model=dict)
async def get_orders(
    user: User = Depends(get_user_dep()),
    database: Any = Depends(get_db)
):
    """Get user's orders"""
    query = {"user_id": user.id}
    
    # If admin, show all orders
    if user.role in ["admin", "superadmin"]:
        query = {}
    
    orders = await database.orders.find(query).sort("created_at", -1).to_list(1000)
    return {"orders": orders}

# ============================================================================
# API KEY MANAGEMENT
# ============================================================================

@api_router.post("/auth/regenerate-api-key")
async def regenerate_api_key(
    user: User = Depends(get_user_dep()),
    database: Any = Depends(get_db)
):
    """Regenerate user's API key"""
    new_api_key = generate_api_key()
    
    await database.users.update_one(
        {"id": user.id},
        {"$set": {"api_key": new_api_key, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    updated_user = await database.users.find_one({"id": user.id})
    return {"user": updated_user, "api_key": new_api_key}

# ============================================================================
# STORE VIEW TRACKING
# ============================================================================

@api_router.post("/stores/{slug}/view")
async def track_store_view(slug: str, database: Any = Depends(get_db)):
    """Track store view (public endpoint)"""
    await database.micro_stores.update_one(
        {"slug": slug},
        {"$inc": {"views": 1}}
    )
    return {"status": "tracked"}

# ============================================================================
# ADMIN PLANS LIST
# ============================================================================

@api_router.get("/admin/plans", response_model=List[SubscriptionPlan])
async def get_admin_plans(
    user: User = Depends(get_admin_dep()),
    database: Any = Depends(get_db)
):
    """Get all subscription plans (admin only)"""
    plans = await database.subscription_plans.find({}).to_list(100)
    return {"plans": plans}

# ============================================================================
# SUBSCRIPTION MANAGEMENT (CANCEL, UPGRADE)
# ============================================================================

@api_router.post("/subscriptions/cancel")
async def cancel_subscription(
    user: User = Depends(get_user_dep()),
    database: Any = Depends(get_db)
):
    """Cancel current subscription"""
    if not user.subscription_id:
        raise HTTPException(status_code=400, detail="No active subscription")
    
    payment_service = PaymentService(database)
    
    try:
        # Cancel on Stripe (most subscriptions will be on Stripe)
        subscription = stripe.Subscription.delete(user.subscription_id)
        
        # Update user
        await database.users.update_one(
            {"id": user.id},
            {
                "$set": {
                    "subscription_status": "cancelled",
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        
        return {"message": "Subscription cancelled successfully", "subscription": subscription}
    
    except Exception as e:
        logger.error(f"Subscription cancellation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/subscriptions/upgrade")
async def upgrade_subscription(
    new_plan_id: str,
    success_url: str,
    cancel_url: str = "",
    user: User = Depends(get_user_dep()),
    database: Any = Depends(get_db)
):
    """Upgrade/change subscription plan"""
    # Get new plan
    new_plan = await database.subscription_plans.find_one({"id": new_plan_id})
    if not new_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    payment_service = PaymentService(database)
    
    try:
        if user.subscription_id:
            # Modify existing subscription
            subscription = stripe.Subscription.modify(
                user.subscription_id,
                items=[{
                    'id': user.subscription_id,
                    'price': new_plan.get('stripe_price_id'),
                }],
                proration_behavior='create_prorations'
            )
            
            # Update user tier
            await database.users.update_one(
                {"id": user.id},
                {
                    "$set": {
                        "subscription_tier": new_plan_id,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            
            return {"message": "Subscription upgraded", "subscription": subscription}
        else:
            # Create new subscription
            result = await payment_service.create_stripe_subscription(
                user_id=user.id,
                customer_email=user.email,
                price_id=new_plan.get('stripe_price_id'),
                success_url=success_url,
                cancel_url=cancel_url or success_url
            )
            return result
    
    except Exception as e:
        logger.error(f"Subscription upgrade failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# BULK PRODUCT IMPORT
# ============================================================================

@api_router.post("/products/bulk-import")
async def bulk_import_products(
    file: UploadFile = File(...),
    user: User = Depends(get_user_dep()),
    database: Any = Depends(get_db)
):
    """Bulk import products from CSV/Excel"""
    import pandas as pd
    from io import BytesIO
    
    # Check file type
    if not file.filename.endswith(('.csv', '.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="File must be CSV or Excel")
    
    try:
        content = await file.read()
        
        # Read file
        if file.filename.endswith('.csv'):
            df = pd.read_csv(BytesIO(content))
        else:
            df = pd.read_excel(BytesIO(content))
        
        # Validate required columns
        required_columns = ['title', 'price']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )
        
        product_service = ProductService(database, ai_engine)
        imported_products = []
        errors = []
        
        for idx, row in df.iterrows():
            try:
                product_data = {
                    "title": str(row.get('title', '')),
                    "description": str(row.get('description', '')),
                    "price": float(row.get('price', 0)),
                    "currency": str(row.get('currency', 'USD')),
                    "type": str(row.get('type', 'physical')),
                    "images": [str(row.get('image_url', ''))] if pd.notna(row.get('image_url')) else [],
                    "status": "draft"
                }
                
                # Create product
                product = await product_service.create_product_manual(user.id, product_data)
                imported_products.append(product)
                
            except Exception as e:
                errors.append({"row": idx + 2, "error": str(e)})
        
        return {
            "imported": len(imported_products),
            "errors": len(errors),
            "products": imported_products,
            "error_details": errors[:10]  # Return first 10 errors
        }
    
    except Exception as e:
        logger.error(f"Bulk import failed: {e}")
        raise HTTPException(status_code=500, detail=f"Import failed: {str(e)}")

# ============================================================================
# DIGITAL PRODUCT DELIVERY
# ============================================================================

@api_router.get("/orders/{order_id}/download")
async def download_digital_product(
    order_id: str,
    database: Any = Depends(get_db)
):
    """Download digital product after purchase"""
    from fastapi.responses import FileResponse
    
    # Get order
    order = await database.orders.find_one({"id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Verify payment completed
    if order.get('status') != 'completed':
        raise HTTPException(status_code=403, detail="Order not completed")
    
    # Get product
    product = await database.products.find_one({"id": order.get('product_id')})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Check if digital product
    if product.get('type') != 'digital':
        raise HTTPException(status_code=400, detail="Not a digital product")
    
    # Get file path
    file_path = product.get('digital_file_path')
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Digital file not found")
    
    # Track download
    await database.orders.update_one(
        {"id": order_id},
        {"$inc": {"download_count": 1}}
    )
    
    return FileResponse(
        path=file_path,
        filename=os.path.basename(file_path),
        media_type='application/octet-stream'
    )

# ============================================================================
# COD WORKFLOW
# ============================================================================

@api_router.post("/orders/cod")
async def create_cod_order(
    product_id: str,
    customer_email: str,
    customer_name: str,
    customer_phone: str,
    shipping_address: dict,
    database: Any = Depends(get_db)
):
    """Create Cash on Delivery order"""
    import uuid
    
    # Get product
    product = await database.products.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Create COD order
    order_id = str(uuid.uuid4())
    order_doc = {
        "id": order_id,
        "user_id": product.get('user_id'),
        "product_id": product_id,
        "customer_email": customer_email,
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "shipping_address": shipping_address,
        "amount": product.get('price', 0),
        "currency": product.get('currency', 'USD'),
        "status": "pending_cod",
        "payment_provider": "cod",
        "payment_method": "cash_on_delivery",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await database.orders.insert_one(order_doc)
    
    # TODO: Send email notification to seller and customer
    from services.email_service import email_service
    await email_service.send_email(
        to_email=customer_email,
        subject=f"Order Confirmation - COD #{order_id[:8]}",
        html_content=f"""
        <h2>Order Confirmed (Cash on Delivery)</h2>
        <p>Thank you for your order!</p>
        <p><strong>Order ID:</strong> {order_id}</p>
        <p><strong>Product:</strong> {product.get('title')}</p>
        <p><strong>Amount to pay on delivery:</strong> {product.get('currency')} {product.get('price')}</p>
        <p>You will receive the product at your address and pay in cash upon delivery.</p>
        """
    )
    
    return {
        "order_id": order_id,
        "status": "pending_cod",
        "message": "COD order created successfully. You will pay when the product is delivered."
    }

@api_router.put("/orders/{order_id}/cod-status")
async def update_cod_status(
    order_id: str,
    status: str,
    user: User = Depends(get_user_dep()),
    database: Any = Depends(get_db)
):
    """Update COD order status (seller only)"""
    # Get order
    order = await database.orders.find_one({"id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Verify seller
    if order.get('user_id') != user.id and user.role not in ["admin", "superadmin"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Valid COD statuses
    valid_statuses = ["pending_cod", "shipped", "delivered", "completed", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    await database.orders.update_one(
        {"id": order_id},
        {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": f"Order status updated to {status}"}

# ============================================================================
# MULTI-CURRENCY CONVERSION
# ============================================================================

@api_router.get("/currency/convert")
async def convert_currency(
    amount: float,
    from_currency: str = "USD",
    to_currency: str = "EUR"
):
    """Convert currency amount"""
    # Simple conversion rates (in production, use live API like exchangerate-api.com)
    conversion_rates = {
        "USD": {"EUR": 0.92, "GBP": 0.79, "INR": 83.12, "AUD": 1.52, "CAD": 1.36},
        "EUR": {"USD": 1.09, "GBP": 0.86, "INR": 90.45, "AUD": 1.65, "CAD": 1.48},
        "GBP": {"USD": 1.27, "EUR": 1.16, "INR": 105.43, "AUD": 1.93, "CAD": 1.72},
        "INR": {"USD": 0.012, "EUR": 0.011, "GBP": 0.0095, "AUD": 0.018, "CAD": 0.016},
    }
    
    from_currency = from_currency.upper()
    to_currency = to_currency.upper()
    
    if from_currency == to_currency:
        return {"amount": amount, "from": from_currency, "to": to_currency, "converted": amount}
    
    if from_currency not in conversion_rates or to_currency not in conversion_rates.get(from_currency, {}):
        # Default to approximate rate
        rate = 1.0
    else:
        rate = conversion_rates[from_currency][to_currency]
    
    converted_amount = round(amount * rate, 2)
    
    return {
        "amount": amount,
        "from": from_currency,
        "to": to_currency,
        "rate": rate,
        "converted": converted_amount
    }

# ============================================================================
# EMBED WIDGET GENERATOR
# ============================================================================

@api_router.get("/embed/widget/{product_id}")
async def get_embed_widget(
    product_id: str,
    theme: str = "light",
    database: Any = Depends(get_db)
):
    """Generate embed code for product widget"""
    # Get product
    product = await database.products.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Get micro store if exists
    store = await database.micro_stores.find_one({"product_id": product_id})
    
    widget_html = f"""
    <div id="ai-commerce-widget-{product_id}" class="ai-commerce-widget" data-theme="{theme}">
        <div class="widget-content">
            <img src="{product.get('images', [''])[0]}" alt="{product.get('title')}" />
            <h3>{product.get('title')}</h3>
            <p>{product.get('short_description', '')[:100]}</p>
            <div class="price">{product.get('currency')} {product.get('price')}</div>
            <a href="{f'/p/{store["slug"]}' if store else '#'}" class="buy-button">Buy Now</a>
        </div>
    </div>
    <style>
        .ai-commerce-widget {{
            font-family: Arial, sans-serif;
            max-width: 300px;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 16px;
            background: {('#fff' if theme == 'light' else '#1f2937')};
            color: {('#000' if theme == 'light' else '#fff')};
        }}
        .ai-commerce-widget img {{
            width: 100%;
            border-radius: 4px;
            margin-bottom: 12px;
        }}
        .ai-commerce-widget h3 {{
            margin: 0 0 8px 0;
            font-size: 18px;
        }}
        .ai-commerce-widget .price {{
            font-size: 24px;
            font-weight: bold;
            margin: 12px 0;
        }}
        .ai-commerce-widget .buy-button {{
            display: block;
            text-align: center;
            background: #667eea;
            color: white;
            padding: 12px;
            border-radius: 4px;
            text-decoration: none;
            font-weight: bold;
        }}
    </style>
    """
    
    embed_code = f'<iframe src="/api/embed/render/{product_id}?theme={theme}" width="320" height="500" frameborder="0"></iframe>'
    
    script_code = f"""
    <script>
        (function() {{
            var script = document.createElement('script');
            script.src = 'https://yourapp.com/widget.js';
            script.setAttribute('data-product-id', '{product_id}');
            script.setAttribute('data-theme', '{theme}');
            document.body.appendChild(script);
        }})();
    </script>
    """
    
    return {
        "widget_html": widget_html,
        "embed_code": embed_code,
        "script_code": script_code,
        "product_id": product_id
    }

# ============================================================================
# PUBLIC API WITH API KEY AUTH
# ============================================================================

@api_router.get("/v1/products")
async def api_list_products(
    api_key: str = Header(..., alias="X-API-Key"),
    limit: int = 100,
    database: Any = Depends(get_db)
):
    """List products via API key authentication"""
    # Verify API key
    user = await verify_api_key(api_key, database)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    # Get products
    products = await database.products.find(
        {"user_id": user['id']},
        {"_id": 0}
    ).limit(limit).to_list(limit)
    
    return {"products": products, "count": len(products)}

@api_router.post("/v1/products")
async def api_create_product(
    product_data: ProductCreate,
    api_key: str = Header(..., alias="X-API-Key"),
    database: Any = Depends(get_db)
):
    """Create product via API key authentication"""
    # Verify API key
    user = await verify_api_key(api_key, database)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    # Create product
    product_service = ProductService(database, ai_engine)
    
    if product_data.input_mode == "manual":
        product = await product_service.create_product_manual(user['id'], product_data.dict())
    elif product_data.input_mode == "url":
        product = await product_service.create_product_from_url(user['id'], product_data.url)
    elif product_data.input_mode == "idea":
        product = await product_service.create_product_from_idea(user['id'], product_data.idea)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported input mode: {product_data.input_mode}")
    
    return product

# ============================================================================
# HEALTH CHECK
# ============================================================================

@api_router.get("/health")
async def health_check():
    """Basic health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# Include routers
app.include_router(api_router)
app.include_router(monitoring_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize database with default data"""
    logger.info("Starting AI Commerce SaaS Platform...")
    
    # Create indexes
    await db.users.create_index("email", unique=True)
    await db.users.create_index("api_key")
    await db.products.create_index([("user_id", 1), ("status", 1)])
    await db.micro_stores.create_index("slug", unique=True)
    await db.micro_stores.create_index("product_id")
    
    # Create default subscription plans
    existing_plans = await db.subscription_plans.count_documents({})
    if existing_plans == 0:
        default_plans = [
            {
                "id": "free",
                "name": "Free",
                "price": 0,
                "currency": "USD",
                "interval": "month",
                "features": {
                    "ai_credits": 100,
                    "products": 10,
                    "micro_stores": 2,
                    "api_calls": 1000,
                    "team_members": 1
                },
                "active": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": "starter",
                "name": "Starter",
                "price": 29,
                "currency": "USD",
                "interval": "month",
                "features": {
                    "ai_credits": 1000,
                    "products": 50,
                    "micro_stores": 10,
                    "api_calls": 10000,
                    "team_members": 2
                },
                "active": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        ]
        await db.subscription_plans.insert_many(default_plans)
        logger.info("Created default subscription plans")
    
    logger.info("AI Commerce SaaS Platform ready!")

@app.on_event("shutdown")
async def shutdown_event():
    client.close()

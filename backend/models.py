from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_validator
from typing import List, Optional, Dict, Any, Literal
from datetime import datetime
import uuid

# User Models
class UserBase(BaseModel):
    email: EmailStr
    role: Literal["user", "admin", "superadmin"] = "user"

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(UserBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    subscription_tier: str = "free"
    subscription_status: str = "active"
    subscription_id: Optional[str] = None
    ai_credits_used: int = 0
    ai_credits_limit: int = 100
    product_count: int = 0
    product_limit: int = 10
    micro_store_count: int = 0
    api_key: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: User

# Product Models
class ProductVariant(BaseModel):
    name: str
    value: str
    price_modifier: float = 0.0

class ProductMetadata(BaseModel):
    seo_title: Optional[str] = None
    seo_description: Optional[str] = None
    keywords: List[str] = []
    schema_markup: Dict[str, Any] = {}

class ProductCreate(BaseModel):
    input_mode: Literal["url", "image", "pdf", "manual", "idea", "social"]
    data: Dict[str, Any]  # Flexible input data based on mode

class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    description: str
    short_description: Optional[str] = None
    price: float
    currency: str = "USD"
    type: Literal["physical", "digital", "service"] = "physical"
    images: List[str] = []
    variants: List[ProductVariant] = []
    status: Literal["draft", "published"] = "draft"
    ai_optimized: bool = False
    ai_readiness_score: int = 0
    input_mode: str
    metadata: ProductMetadata = Field(default_factory=ProductMetadata)
    multi_language: Dict[str, Dict[str, str]] = {}
    multi_currency: Dict[str, float] = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# Micro Store Models
class MicroStoreCreate(BaseModel):
    product_id: str
    custom_slug: Optional[str] = None

class MicroStore(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    product_id: str
    slug: str
    custom_domain: Optional[str] = None
    payment_links: Dict[str, str] = {}
    views: int = 0
    conversions: int = 0
    enabled: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Order Models
class OrderCreate(BaseModel):
    product_id: str
    micro_store_id: Optional[str] = None
    customer_email: EmailStr
    amount: float
    currency: str
    payment_provider: Literal["stripe", "razorpay"]

class Order(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    product_id: str
    micro_store_id: Optional[str] = None
    customer_email: str
    amount: float
    currency: str
    status: Literal["pending", "completed", "failed", "refunded"] = "pending"
    payment_provider: str
    payment_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Subscription Plan Models
class SubscriptionPlanFeatures(BaseModel):
    ai_credits: int
    products: int
    micro_stores: int
    api_calls: int
    team_members: int

class SubscriptionPlanCreate(BaseModel):
    name: str
    price: float
    currency: str = "USD"
    interval: Literal["month", "year"] = "month"
    features: SubscriptionPlanFeatures
    stripe_price_id: Optional[str] = None
    razorpay_plan_id: Optional[str] = None

class SubscriptionPlan(SubscriptionPlanCreate):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

# AI Generation Models
class AIGenerationCreate(BaseModel):
    product_id: Optional[str] = None
    generation_type: Literal["description", "seo", "schema", "chatgpt_feed", "translation"]
    input_data: Dict[str, Any]

class AIGeneration(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    product_id: Optional[str] = None
    generation_type: str
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    model_used: str
    tokens_used: int = 0
    cost: float = 0.0
    success: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Payment Settings (Admin)
class PaymentSettings(BaseModel):
    model_config = ConfigDict(extra="ignore")
    stripe_publishable_key: Optional[str] = None
    stripe_secret_key: Optional[str] = None
    razorpay_key_id: Optional[str] = None
    razorpay_key_secret: Optional[str] = None
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class PaymentSettingsUpdate(BaseModel):
    stripe_publishable_key: Optional[str] = None
    stripe_secret_key: Optional[str] = None
    razorpay_key_id: Optional[str] = None
    razorpay_key_secret: Optional[str] = None

# Analytics Models
class UsageStats(BaseModel):
    ai_credits_used: int
    ai_credits_limit: int
    product_count: int
    product_limit: int
    micro_store_count: int
    api_calls_today: int

# ChatGPT Feed Models
class ChatGPTProduct(BaseModel):
    id: str
    name: str
    description: str
    price: float
    currency: str
    image_url: Optional[str] = None
    purchase_url: str

class ChatGPTFeed(BaseModel):
    products: List[ChatGPTProduct]
    metadata: Dict[str, Any] = {}

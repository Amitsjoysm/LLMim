# AI Commerce SaaS Platform - Architecture

## System Overview
Production-grade SaaS platform for AI-powered commerce optimization, micro-store creation, and multi-channel selling.

## Tech Stack
- **Backend**: FastAPI (Python 3.11+)
- **Frontend**: React 19 + Tailwind CSS + Shadcn UI
- **Database**: MongoDB (multi-tenant)
- **AI**: Groq API with Parlant.io-inspired architecture
- **Payments**: Stripe + Razorpay
- **Storage**: Local (S3-ready architecture)
- **Image Processing**: Google Cloud Vision

## Core Architecture Principles

### 1. SOLID Principles Implementation
- **Single Responsibility**: Each module handles one concern
- **Open/Closed**: Extensible without modification
- **Liskov Substitution**: Interface-based design
- **Interface Segregation**: Focused interfaces
- **Dependency Inversion**: Depend on abstractions

### 2. Multi-Tenant Design
- User data isolation at DB level
- Tenant-specific rate limiting
- Per-tenant resource quotas
- Subscription-based feature access

### 3. Parlant.io-Inspired AI Layer
```
AI Reliability Layer:
├── Structured Prompts (templates)
├── Output Validation (Pydantic schemas)
├── Retry Logic (exponential backoff)
├── Fallback Strategies
├── Response Caching
└── Error Recovery
```

### 4. Scalability for 10K+ Users
- Async operations (FastAPI + Motor)
- Background task processing
- Database indexing strategy
- Connection pooling
- Caching layer (Redis-ready)
- Rate limiting per plan tier

## Database Schema Design

### Collections

#### 1. users
```json
{
  "_id": ObjectId,
  "id": "uuid",
  "email": "string",
  "password_hash": "string",
  "role": "user|admin|superadmin",
  "subscription_tier": "free|starter|growth|pro|enterprise",
  "subscription_status": "active|cancelled|expired",
  "subscription_id": "string",
  "ai_credits_used": 0,
  "ai_credits_limit": 100,
  "product_count": 0,
  "product_limit": 10,
  "micro_store_count": 0,
  "api_key": "string",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

#### 2. products
```json
{
  "_id": ObjectId,
  "id": "uuid",
  "user_id": "uuid",
  "title": "string",
  "description": "string",
  "short_description": "string",
  "price": 0.0,
  "currency": "USD",
  "type": "physical|digital|service",
  "images": ["url1", "url2"],
  "variants": [],
  "status": "draft|published",
  "ai_optimized": true,
  "ai_readiness_score": 85,
  "input_mode": "url|image|pdf|manual|idea|social",
  "metadata": {
    "seo_title": "string",
    "seo_description": "string",
    "keywords": [],
    "schema_markup": {}
  },
  "multi_language": {
    "es": { "title": "", "description": "" }
  },
  "multi_currency": {
    "EUR": 0.0, "INR": 0.0
  },
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

#### 3. micro_stores
```json
{
  "_id": ObjectId,
  "id": "uuid",
  "user_id": "uuid",
  "product_id": "uuid",
  "slug": "unique-slug",
  "custom_domain": null,
  "payment_links": {
    "stripe": "url",
    "razorpay": "url"
  },
  "views": 0,
  "conversions": 0,
  "enabled": true,
  "created_at": "ISODate"
}
```

#### 4. orders
```json
{
  "_id": ObjectId,
  "id": "uuid",
  "user_id": "uuid",
  "product_id": "uuid",
  "micro_store_id": "uuid",
  "customer_email": "string",
  "amount": 0.0,
  "currency": "USD",
  "status": "pending|completed|failed|refunded",
  "payment_provider": "stripe|razorpay",
  "payment_id": "string",
  "created_at": "ISODate"
}
```

#### 5. ai_generations
```json
{
  "_id": ObjectId,
  "id": "uuid",
  "user_id": "uuid",
  "product_id": "uuid",
  "generation_type": "description|seo|schema|chatgpt_feed",
  "input_data": {},
  "output_data": {},
  "model_used": "llama3-70b",
  "tokens_used": 0,
  "cost": 0.0,
  "success": true,
  "created_at": "ISODate"
}
```

#### 6. subscription_plans
```json
{
  "_id": ObjectId,
  "id": "uuid",
  "name": "Starter",
  "price": 29.0,
  "currency": "USD",
  "interval": "month|year",
  "features": {
    "ai_credits": 1000,
    "products": 50,
    "micro_stores": 10,
    "api_calls": 5000,
    "team_members": 1
  },
  "stripe_price_id": "string",
  "razorpay_plan_id": "string",
  "active": true
}
```

#### 7. payment_settings
```json
{
  "_id": ObjectId,
  "stripe_publishable_key": "string",
  "stripe_secret_key": "encrypted",
  "razorpay_key_id": "string",
  "razorpay_key_secret": "encrypted",
  "updated_by": "admin_id",
  "updated_at": "ISODate"
}
```

## Implementation Status

### ✅ Completed Features
- JWT Authentication with role-based access
- User registration & login
- MongoDB models with UUID (not ObjectID)
- AI Reliability Layer (Parlant.io-inspired)
- Product CRUD with 6 input modes
- Micro Store system
- Admin endpoints
- ChatGPT feed generation
- Google Cloud Vision integration
- File upload (images, PDFs)
- Payment integration (Stripe + Razorpay)
- Webhook handling
- Rate limiting per tier
- Error handling middleware
- Database indexing

### 🚧 In Progress
- Frontend UI implementation
- Subscription billing UI
- Admin panel UI
- Public micro store templates
- API documentation (Swagger)

### 📋 Planned
- Redis caching layer
- Background job processing
- Email notifications
- Analytics dashboard
- Load testing

## API Endpoints Structure

### Authentication (`/api/auth`)
- ✅ POST `/register` - User registration
- ✅ POST `/login` - JWT token generation
- ⏳ POST `/refresh` - Refresh token
- ✅ GET `/me` - Get current user

### Products (`/api/products`)
- POST `/create` - Create product (6 input modes)
- GET `/list` - List user products
- GET `/{id}` - Get product details
- PUT `/{id}` - Update product
- DELETE `/{id}` - Delete product
- POST `/{id}/optimize` - AI optimize product

### AI Generation (`/api/ai`)
- POST `/analyze-url` - Scrape website
- POST `/analyze-image` - OCR + AI product extraction
- POST `/analyze-pdf` - PDF catalog extraction
- POST `/generate-description` - AI description
- POST `/generate-seo` - SEO metadata
- POST `/generate-schema` - Schema.org markup
- POST `/generate-chatgpt-feed` - ChatGPT commerce JSON
- POST `/readiness-score` - Calculate AI readiness

### Micro Stores (`/api/stores`)
- POST `/create` - Create micro store
- GET `/list` - List user stores
- GET `/{slug}` - Get store (public)
- PUT `/{id}` - Update store
- DELETE `/{id}` - Delete store

### Payments (`/api/payments`)
- POST `/create-checkout` - Create payment session
- POST `/webhook/stripe` - Stripe webhooks
- POST `/webhook/razorpay` - Razorpay webhooks

### Subscriptions (`/api/subscriptions`)
- GET `/plans` - List available plans
- POST `/subscribe` - Create subscription
- POST `/cancel` - Cancel subscription
- POST `/upgrade` - Upgrade plan
- GET `/usage` - Get current usage

### Admin (`/api/admin`)
- GET `/users` - List all users
- PUT `/users/{id}` - Manage user
- POST `/users/{id}/credits` - Grant credits
- GET `/plans` - Manage plans
- POST `/plans` - Create plan
- PUT `/plans/{id}` - Update plan
- GET `/analytics` - Platform analytics
- PUT `/payment-settings` - Update payment keys

### Public API (`/api/v1`)
- GET `/products` - List products (API key auth)
- POST `/products` - Create product (API key)
- GET `/feeds/{user_id}/chatgpt` - ChatGPT feed

## Security Implementation
- JWT with refresh tokens
- Password hashing (bcrypt)
- API key authentication
- Rate limiting per tier
- Input validation (Pydantic)
- SQL injection prevention (ODM)
- XSS protection
- CORS configuration
- Webhook signature verification

## Performance Optimizations
- Database indexes on frequently queried fields
- Async database operations
- Response caching
- Image optimization
- Lazy loading
- Connection pooling
- Background job processing

"""Parlant.io-inspired AI Reliability Layer

This module implements a structured, predictable, and reliable AI processing layer.
Key features:
- Structured prompt templates
- Output validation with Pydantic schemas
- Retry logic with exponential backoff
- Response caching
- Fallback strategies
"""

from groq import Groq
import os
import json
from typing import Dict, Any, Optional, List, Callable
from pydantic import BaseModel, ValidationError
import asyncio
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class AIConfig:
    """AI Engine Configuration"""
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    DEFAULT_MODEL = "llama3-70b-8192"  # Groq's most capable model
    MAX_RETRIES = 3
    RETRY_DELAY = 1  # seconds
    TEMPERATURE = 0.1  # Low temperature for consistency
    MAX_TOKENS = 4096

class AIPromptTemplate:
    """Structured prompt templates for consistent outputs"""
    
    PRODUCT_DESCRIPTION = """
You are an expert product copywriter. Generate a compelling, SEO-optimized product description.

Product Information:
{product_info}

Requirements:
1. Create an engaging title (5-10 words)
2. Write a detailed description (150-250 words)
3. Create a short description (30-50 words)
4. List 5-10 relevant keywords
5. Suggest product type: physical, digital, or service
6. Suggest price range if not provided

Respond ONLY with valid JSON in this exact format:
{{
    "title": "...",
    "description": "...",
    "short_description": "...",
    "keywords": ["..."],
    "type": "physical|digital|service",
    "suggested_price_usd": 0.0
}}
"""

    SEO_METADATA = """
You are an SEO expert. Generate search-optimized metadata for this product.

Product:
Title: {title}
Description: {description}

Generate:
1. SEO-optimized meta title (50-60 characters)
2. Meta description (150-160 characters)
3. 10 relevant keywords
4. Open Graph title and description

Respond ONLY with valid JSON:
{{
    "seo_title": "...",
    "seo_description": "...",
    "keywords": ["..."],
    "og_title": "...",
    "og_description": "..."
}}
"""

    SCHEMA_MARKUP = """
You are a structured data expert. Generate Schema.org Product markup.

Product:
{product_json}

Generate valid Schema.org Product JSON-LD markup.
Respond ONLY with valid JSON following Schema.org Product specification.
"""

    CHATGPT_FEED = """
You are a ChatGPT Commerce feed generator. Convert this product into ChatGPT-optimized format.

Product:
{product_json}

Generate a concise, purchase-optimized description suitable for ChatGPT commerce.
Respond ONLY with valid JSON:
{{
    "name": "...",
    "description": "...",
    "price": 0.0,
    "currency": "USD"
}}
"""

    IMAGE_ANALYSIS = """
Analyze this product image and extract information.

Image Description:
{image_description}

Extract:
1. Product name/title
2. Product category
3. Visible features
4. Color, size, material (if visible)
5. Suggested price range

Respond ONLY with valid JSON:
{{
    "title": "...",
    "category": "...",
    "features": ["..."],
    "attributes": {{"color": "...", "material": "..."}},
    "suggested_price_usd": 0.0
}}
"""

    IDEA_TO_PRODUCT = """
You are a product development expert. Convert this business idea into a structured product.

Idea:
{idea}

Create a complete product specification including:
1. Product title
2. Detailed description
3. Product type (physical/digital/service)
4. Suggested features
5. Target audience
6. Suggested pricing
7. Keywords

Respond ONLY with valid JSON:
{{
    "title": "...",
    "description": "...",
    "short_description": "...",
    "type": "physical|digital|service",
    "features": ["..."],
    "target_audience": "...",
    "suggested_price_usd": 0.0,
    "keywords": ["..."]
}}
"""

    TRANSLATION = """
Translate this product information to {target_language}.
Maintain the same tone and marketing appeal.

Original:
Title: {title}
Description: {description}

Respond ONLY with valid JSON:
{{
    "title": "...",
    "description": "...",
    "short_description": "..."
}}
"""

class AIResponse(BaseModel):
    """Validated AI response"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    model_used: str
    tokens_used: int = 0
    retries: int = 0

class AIEngine:
    """Main AI processing engine with reliability features"""
    
    def __init__(self):
        self.client = Groq(api_key=AIConfig.GROQ_API_KEY)
        self.cache: Dict[str, tuple[Dict, datetime]] = {}
        self.cache_ttl = timedelta(hours=1)
    
    def _get_cache_key(self, prompt: str, model: str) -> str:
        """Generate cache key"""
        import hashlib
        return hashlib.md5(f"{prompt}:{model}".encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[Dict]:
        """Get cached response if valid"""
        if cache_key in self.cache:
            data, timestamp = self.cache[cache_key]
            if datetime.now() - timestamp < self.cache_ttl:
                logger.info(f"Cache hit for key: {cache_key[:8]}...")
                return data
            else:
                del self.cache[cache_key]
        return None
    
    def _set_cache(self, cache_key: str, data: Dict):
        """Set cache"""
        self.cache[cache_key] = (data, datetime.now())
    
    async def _call_groq_with_retry(self, prompt: str, model: str = AIConfig.DEFAULT_MODEL) -> tuple[str, int]:
        """Call Groq API with retry logic"""
        retries = 0
        last_error = None
        
        while retries < AIConfig.MAX_RETRIES:
            try:
                response = self.client.chat.completions.create(
                    messages=[{"role": "user", "content": prompt}],
                    model=model,
                    temperature=AIConfig.TEMPERATURE,
                    max_tokens=AIConfig.MAX_TOKENS,
                )
                
                content = response.choices[0].message.content
                tokens = response.usage.total_tokens if response.usage else 0
                
                return content, tokens
            
            except Exception as e:
                last_error = str(e)
                retries += 1
                if retries < AIConfig.MAX_RETRIES:
                    delay = AIConfig.RETRY_DELAY * (2 ** (retries - 1))  # Exponential backoff
                    logger.warning(f"Groq API call failed (attempt {retries}), retrying in {delay}s: {e}")
                    await asyncio.sleep(delay)
        
        raise Exception(f"Groq API failed after {AIConfig.MAX_RETRIES} retries: {last_error}")
    
    def _extract_json(self, text: str) -> Dict:
        """Extract JSON from response, handling markdown code blocks"""
        # Remove markdown code blocks if present
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        
        text = text.strip()
        
        # Try to parse JSON
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            # Fallback: try to find JSON object in text
            start = text.find('{')
            end = text.rfind('}') + 1
            if start != -1 and end > start:
                try:
                    return json.loads(text[start:end])
                except:
                    pass
            raise ValueError(f"Could not parse JSON from response: {e}")
    
    async def generate(self, template: str, variables: Dict[str, Any], 
                      model: str = AIConfig.DEFAULT_MODEL, 
                      use_cache: bool = True) -> AIResponse:
        """Generate AI response with full reliability pipeline"""
        
        # Format prompt
        prompt = template.format(**variables)
        
        # Check cache
        cache_key = self._get_cache_key(prompt, model)
        if use_cache:
            cached = self._get_from_cache(cache_key)
            if cached:
                return AIResponse(
                    success=True,
                    data=cached,
                    model_used=model,
                    tokens_used=0  # Cached, no tokens used
                )
        
        try:
            # Call API with retry
            response_text, tokens = await self._call_groq_with_retry(prompt, model)
            
            # Extract and validate JSON
            data = self._extract_json(response_text)
            
            # Cache result
            if use_cache:
                self._set_cache(cache_key, data)
            
            return AIResponse(
                success=True,
                data=data,
                model_used=model,
                tokens_used=tokens
            )
        
        except Exception as e:
            logger.error(f"AI generation failed: {e}")
            return AIResponse(
                success=False,
                error=str(e),
                model_used=model
            )
    
    # High-level generation methods
    
    async def generate_product_from_description(self, product_info: str) -> AIResponse:
        """Generate product from text description"""
        return await self.generate(
            AIPromptTemplate.PRODUCT_DESCRIPTION,
            {"product_info": product_info}
        )
    
    async def generate_seo_metadata(self, title: str, description: str) -> AIResponse:
        """Generate SEO metadata"""
        return await self.generate(
            AIPromptTemplate.SEO_METADATA,
            {"title": title, "description": description}
        )
    
    async def generate_schema_markup(self, product_dict: Dict) -> AIResponse:
        """Generate Schema.org markup"""
        return await self.generate(
            AIPromptTemplate.SCHEMA_MARKUP,
            {"product_json": json.dumps(product_dict, indent=2)}
        )
    
    async def generate_chatgpt_feed(self, product_dict: Dict) -> AIResponse:
        """Generate ChatGPT commerce feed item"""
        return await self.generate(
            AIPromptTemplate.CHATGPT_FEED,
            {"product_json": json.dumps(product_dict, indent=2)}
        )
    
    async def analyze_image_description(self, image_description: str) -> AIResponse:
        """Analyze image and extract product info"""
        return await self.generate(
            AIPromptTemplate.IMAGE_ANALYSIS,
            {"image_description": image_description}
        )
    
    async def idea_to_product(self, idea: str) -> AIResponse:
        """Convert idea to full product"""
        return await self.generate(
            AIPromptTemplate.IDEA_TO_PRODUCT,
            {"idea": idea}
        )
    
    async def translate_product(self, title: str, description: str, target_language: str) -> AIResponse:
        """Translate product to target language"""
        return await self.generate(
            AIPromptTemplate.TRANSLATION,
            {"title": title, "description": description, "target_language": target_language}
        )

# Global AI engine instance
ai_engine = AIEngine()

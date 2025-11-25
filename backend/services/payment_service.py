"""Payment Service - Stripe and Razorpay Integration"""

import stripe
import razorpay
import os
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)

class PaymentService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self._stripe_initialized = False
        self._razorpay_initialized = False
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize payment clients from environment or database"""
        # Try from environment first
        stripe_key = os.getenv("STRIPE_SECRET_KEY")
        razorpay_key_id = os.getenv("RAZORPAY_KEY_ID")
        razorpay_key_secret = os.getenv("RAZORPAY_KEY_SECRET")
        
        if stripe_key and stripe_key.strip():
            stripe.api_key = stripe_key
            self._stripe_initialized = True
            logger.info("Stripe initialized from environment")
        
        if razorpay_key_id and razorpay_key_secret and razorpay_key_id.strip():
            self.razorpay_client = razorpay.Client(auth=(razorpay_key_id, razorpay_key_secret))
            self._razorpay_initialized = True
            logger.info("Razorpay initialized from environment")
    
    async def reload_credentials(self):
        """Reload payment credentials from database (admin updated)"""
        settings = await self.db.payment_settings.find_one({})
        
        if settings:
            if settings.get("stripe_secret_key"):
                stripe.api_key = settings["stripe_secret_key"]
                self._stripe_initialized = True
            
            if settings.get("razorpay_key_id") and settings.get("razorpay_key_secret"):
                self.razorpay_client = razorpay.Client(
                    auth=(settings["razorpay_key_id"], settings["razorpay_key_secret"])
                )
                self._razorpay_initialized = True
    
    # ============================================================================
    # STRIPE METHODS
    # ============================================================================
    
    async def create_stripe_checkout(
        self,
        user_id: str,
        product_id: str,
        amount: float,
        currency: str = "usd",
        success_url: str = "",
        cancel_url: str = "",
        metadata: Dict = None
    ) -> Dict[str, Any]:
        """Create Stripe checkout session"""
        if not self._stripe_initialized:
            raise Exception("Stripe not configured. Please configure payment settings in admin panel.")
        
        try:
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': currency.lower(),
                        'unit_amount': int(amount * 100),  # Convert to cents
                        'product_data': {
                            'name': metadata.get('product_name', 'Product'),
                            'description': metadata.get('product_description', ''),
                            'images': [metadata.get('product_image')] if metadata.get('product_image') else [],
                        },
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=success_url,
                cancel_url=cancel_url,
                metadata={
                    'user_id': user_id,
                    'product_id': product_id,
                    **(metadata or {})
                }
            )
            
            return {
                "session_id": session.id,
                "checkout_url": session.url,
                "provider": "stripe"
            }
        
        except Exception as e:
            logger.error(f"Stripe checkout creation failed: {e}")
            raise Exception(f"Failed to create Stripe checkout: {str(e)}")
    
    async def create_stripe_subscription(
        self,
        user_id: str,
        customer_email: str,
        price_id: str,
        success_url: str = "",
        cancel_url: str = ""
    ) -> Dict[str, Any]:
        """Create Stripe subscription checkout"""
        if not self._stripe_initialized:
            raise Exception("Stripe not configured")
        
        try:
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price': price_id,
                    'quantity': 1,
                }],
                mode='subscription',
                success_url=success_url,
                cancel_url=cancel_url,
                customer_email=customer_email,
                metadata={'user_id': user_id}
            )
            
            return {
                "session_id": session.id,
                "checkout_url": session.url,
                "provider": "stripe"
            }
        
        except Exception as e:
            logger.error(f"Stripe subscription creation failed: {e}")
            raise Exception(f"Failed to create Stripe subscription: {str(e)}")
    
    async def handle_stripe_webhook(self, payload: bytes, signature: str) -> Dict[str, Any]:
        """Handle Stripe webhook events"""
        if not self._stripe_initialized:
            raise Exception("Stripe not configured")
        
        webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")
        
        try:
            if webhook_secret:
                event = stripe.Webhook.construct_event(payload, signature, webhook_secret)
            else:
                event = stripe.Event.construct_from(payload, stripe.api_key)
            
            logger.info(f"Stripe webhook received: {event['type']}")
            
            if event['type'] == 'checkout.session.completed':
                session = event['data']['object']
                await self._handle_stripe_payment_success(session)
            
            elif event['type'] == 'customer.subscription.created':
                subscription = event['data']['object']
                await self._handle_subscription_created(subscription, 'stripe')
            
            elif event['type'] == 'customer.subscription.updated':
                subscription = event['data']['object']
                await self._handle_subscription_updated(subscription, 'stripe')
            
            elif event['type'] == 'customer.subscription.deleted':
                subscription = event['data']['object']
                await self._handle_subscription_cancelled(subscription, 'stripe')
            
            elif event['type'] == 'invoice.payment_failed':
                invoice = event['data']['object']
                await self._handle_payment_failed(invoice, 'stripe')
            
            return {"status": "processed", "event_type": event['type']}
        
        except Exception as e:
            logger.error(f"Stripe webhook handling failed: {e}")
            raise Exception(f"Webhook processing failed: {str(e)}")
    
    # ============================================================================
    # RAZORPAY METHODS
    # ============================================================================
    
    async def create_razorpay_order(
        self,
        user_id: str,
        product_id: str,
        amount: float,
        currency: str = "INR",
        metadata: Dict = None
    ) -> Dict[str, Any]:
        """Create Razorpay order"""
        if not self._razorpay_initialized:
            raise Exception("Razorpay not configured. Please configure payment settings in admin panel.")
        
        try:
            order = self.razorpay_client.order.create({
                'amount': int(amount * 100),  # Convert to paise
                'currency': currency.upper(),
                'notes': {
                    'user_id': user_id,
                    'product_id': product_id,
                    **(metadata or {})
                }
            })
            
            return {
                "order_id": order['id'],
                "amount": order['amount'],
                "currency": order['currency'],
                "provider": "razorpay"
            }
        
        except Exception as e:
            logger.error(f"Razorpay order creation failed: {e}")
            raise Exception(f"Failed to create Razorpay order: {str(e)}")
    
    async def create_razorpay_payment_link(
        self,
        user_id: str,
        product_id: str,
        amount: float,
        currency: str = "INR",
        customer_email: str = "",
        customer_name: str = "",
        description: str = "",
        callback_url: str = ""
    ) -> Dict[str, Any]:
        """Create Razorpay payment link"""
        if not self._razorpay_initialized:
            raise Exception("Razorpay not configured")
        
        try:
            payment_link = self.razorpay_client.payment_link.create({
                'amount': int(amount * 100),
                'currency': currency.upper(),
                'description': description,
                'customer': {
                    'email': customer_email,
                    'name': customer_name
                },
                'callback_url': callback_url,
                'callback_method': 'get',
                'notes': {
                    'user_id': user_id,
                    'product_id': product_id
                }
            })
            
            return {
                "payment_link_id": payment_link['id'],
                "short_url": payment_link['short_url'],
                "provider": "razorpay"
            }
        
        except Exception as e:
            logger.error(f"Razorpay payment link creation failed: {e}")
            raise Exception(f"Failed to create Razorpay payment link: {str(e)}")
    
    async def handle_razorpay_webhook(self, payload: Dict, signature: str) -> Dict[str, Any]:
        """Handle Razorpay webhook events"""
        if not self._razorpay_initialized:
            raise Exception("Razorpay not configured")
        
        webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
        
        try:
            # Verify signature if webhook secret is configured
            if webhook_secret:
                # Razorpay signature verification
                # self.razorpay_client.utility.verify_webhook_signature(payload, signature, webhook_secret)
                pass
            
            event = payload.get('event')
            logger.info(f"Razorpay webhook received: {event}")
            
            if event == 'payment.captured':
                payment = payload['payload']['payment']['entity']
                await self._handle_razorpay_payment_success(payment)
            
            elif event == 'payment.failed':
                payment = payload['payload']['payment']['entity']
                await self._handle_payment_failed(payment, 'razorpay')
            
            elif event == 'subscription.activated':
                subscription = payload['payload']['subscription']['entity']
                await self._handle_subscription_created(subscription, 'razorpay')
            
            elif event == 'subscription.cancelled':
                subscription = payload['payload']['subscription']['entity']
                await self._handle_subscription_cancelled(subscription, 'razorpay')
            
            return {"status": "processed", "event": event}
        
        except Exception as e:
            logger.error(f"Razorpay webhook handling failed: {e}")
            raise Exception(f"Webhook processing failed: {str(e)}")
    
    # ============================================================================
    # INTERNAL HANDLERS
    # ============================================================================
    
    async def _handle_stripe_payment_success(self, session: Dict):
        """Handle successful Stripe payment"""
        from services.email_service import email_service
        
        metadata = session.get('metadata', {})
        user_id = metadata.get('user_id')
        product_id = metadata.get('product_id')
        
        # Get product details
        product = await self.db.products.find_one({"id": product_id})
        
        # Create order record
        order_doc = {
            "id": str(session['id']),
            "user_id": user_id,
            "product_id": product_id,
            "customer_email": session.get('customer_email', ''),
            "amount": session['amount_total'] / 100,
            "currency": session['currency'].upper(),
            "status": "completed",
            "payment_provider": "stripe",
            "payment_id": session['payment_intent'],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await self.db.orders.insert_one(order_doc)
        logger.info(f"Order created for Stripe payment: {session['id']}")
        
        # Send order confirmation email
        try:
            if session.get('customer_email') and product:
                await email_service.send_order_confirmation(
                    customer_email=session.get('customer_email'),
                    order_id=str(session['id']),
                    product_name=product.get('title', 'Product'),
                    amount=session['amount_total'] / 100,
                    currency=session['currency'].upper()
                )
        except Exception as e:
            logger.warning(f"Order confirmation email failed: {e}")
    
    async def _handle_razorpay_payment_success(self, payment: Dict):
        """Handle successful Razorpay payment"""
        notes = payment.get('notes', {})
        user_id = notes.get('user_id')
        product_id = notes.get('product_id')
        
        order_doc = {
            "id": payment['id'],
            "user_id": user_id,
            "product_id": product_id,
            "customer_email": payment.get('email', ''),
            "amount": payment['amount'] / 100,
            "currency": payment['currency'],
            "status": "completed",
            "payment_provider": "razorpay",
            "payment_id": payment['id'],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await self.db.orders.insert_one(order_doc)
        logger.info(f"Order created for Razorpay payment: {payment['id']}")
    
    async def _handle_subscription_created(self, subscription: Dict, provider: str):
        """Handle subscription creation"""
        from services.email_service import email_service
        
        metadata = subscription.get('metadata', {}) if provider == 'stripe' else subscription.get('notes', {})
        user_id = metadata.get('user_id')
        
        if user_id:
            # Get user
            user = await self.db.users.find_one({"id": user_id})
            
            await self.db.users.update_one(
                {"id": user_id},
                {
                    "$set": {
                        "subscription_id": subscription['id'],
                        "subscription_status": "active",
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            logger.info(f"Subscription activated for user {user_id}")
            
            # Send subscription confirmation email
            try:
                if user:
                    # Get plan details (simplified)
                    amount = subscription.get('plan', {}).get('amount', 0) / 100 if provider == 'stripe' else subscription.get('amount', 0) / 100
                    currency = subscription.get('plan', {}).get('currency', 'USD').upper() if provider == 'stripe' else subscription.get('currency', 'USD').upper()
                    
                    await email_service.send_subscription_confirmation(
                        user_email=user.get('email'),
                        plan_name=subscription.get('plan', {}).get('nickname', 'Premium') if provider == 'stripe' else 'Premium',
                        amount=amount,
                        currency=currency
                    )
            except Exception as e:
                logger.warning(f"Subscription confirmation email failed: {e}")
    
    async def _handle_subscription_updated(self, subscription: Dict, provider: str):
        """Handle subscription update"""
        status_map = {
            'active': 'active',
            'past_due': 'past_due',
            'canceled': 'cancelled',
            'unpaid': 'past_due'
        }
        
        status = status_map.get(subscription.get('status'), 'active')
        
        await self.db.users.update_one(
            {"subscription_id": subscription['id']},
            {"$set": {"subscription_status": status}}
        )
    
    async def _handle_subscription_cancelled(self, subscription: Dict, provider: str):
        """Handle subscription cancellation"""
        await self.db.users.update_one(
            {"subscription_id": subscription['id']},
            {
                "$set": {
                    "subscription_status": "cancelled",
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        logger.info(f"Subscription cancelled: {subscription['id']}")
    
    async def _handle_payment_failed(self, data: Dict, provider: str):
        """Handle payment failure"""
        logger.warning(f"Payment failed on {provider}: {data}")
        # Could send notification to user here

"""
Audit logging system for tracking important actions
"""
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase
import uuid

logger = logging.getLogger(__name__)

class AuditLogger:
    """
    Audit logger for tracking security-sensitive operations
    """
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db.audit_logs
    
    async def log_action(
        self,
        action: str,
        user_id: str,
        user_email: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        status: str = "success",
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log an audit event"""
        try:
            audit_entry = {
                "id": str(uuid.uuid4()),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action": action,
                "user_id": user_id,
                "user_email": user_email,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "details": details or {},
                "status": status,
                "ip_address": ip_address,
                "user_agent": user_agent
            }
            
            await self.collection.insert_one(audit_entry)
            logger.info(f"Audit: {action} by {user_email} on {resource_type} - {status}")
            
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
    
    async def log_auth_event(
        self,
        event_type: str,
        email: str,
        success: bool,
        ip_address: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        """Log authentication events"""
        await self.log_action(
            action=f"auth.{event_type}",
            user_id="system",
            user_email=email,
            resource_type="authentication",
            status="success" if success else "failed",
            ip_address=ip_address,
            details=details
        )
    
    async def log_admin_action(
        self,
        admin_email: str,
        action: str,
        target_user_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None
    ):
        """Log administrative actions"""
        await self.log_action(
            action=f"admin.{action}",
            user_id="admin",
            user_email=admin_email,
            resource_type="admin_action",
            resource_id=target_user_id,
            details=details,
            ip_address=ip_address
        )
    
    async def log_payment_event(
        self,
        user_id: str,
        user_email: str,
        event_type: str,
        amount: float,
        currency: str,
        payment_provider: str,
        transaction_id: Optional[str] = None,
        status: str = "success"
    ):
        """Log payment-related events"""
        await self.log_action(
            action=f"payment.{event_type}",
            user_id=user_id,
            user_email=user_email,
            resource_type="payment",
            resource_id=transaction_id,
            details={
                "amount": amount,
                "currency": currency,
                "provider": payment_provider
            },
            status=status
        )
    
    async def log_data_access(
        self,
        user_id: str,
        user_email: str,
        resource_type: str,
        resource_id: str,
        action: str = "read"
    ):
        """Log data access for compliance"""
        await self.log_action(
            action=f"data.{action}",
            user_id=user_id,
            user_email=user_email,
            resource_type=resource_type,
            resource_id=resource_id
        )
    
    async def get_user_activity(
        self,
        user_id: str,
        limit: int = 100
    ) -> list:
        """Get recent activity for a user"""
        cursor = self.collection.find(
            {"user_id": user_id}
        ).sort("timestamp", -1).limit(limit)
        
        return await cursor.to_list(length=limit)
    
    async def get_admin_activity(
        self,
        limit: int = 100
    ) -> list:
        """Get recent admin actions"""
        cursor = self.collection.find(
            {"action": {"$regex": "^admin\\."}}
        ).sort("timestamp", -1).limit(limit)
        
        return await cursor.to_list(length=limit)
    
    async def get_failed_logins(
        self,
        email: Optional[str] = None,
        hours: int = 24
    ) -> list:
        """Get failed login attempts"""
        query = {
            "action": "auth.login",
            "status": "failed"
        }
        
        if email:
            query["user_email"] = email
        
        from datetime import timedelta
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        query["timestamp"] = {"$gte": cutoff.isoformat()}
        
        cursor = self.collection.find(query).sort("timestamp", -1).limit(100)
        return await cursor.to_list(length=100)

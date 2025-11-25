"""
Production-ready middleware for monitoring, logging, and security
"""
import time
import uuid
import logging
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable
import json
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Add unique request ID to each request for tracing
    """
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get('X-Request-ID', str(uuid.uuid4()))
        request.state.request_id = request_id
        
        response = await call_next(request)
        response.headers['X-Request-ID'] = request_id
        
        return response

class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    """
    Log all requests with structured data
    """
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        request_id = getattr(request.state, 'request_id', str(uuid.uuid4()))
        
        # Log request
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "query": str(request.query_params),
            "client_ip": request.client.host if request.client else None,
            "user_agent": request.headers.get('user-agent'),
        }
        
        try:
            response = await call_next(request)
            duration = time.time() - start_time
            
            log_data.update({
                "status_code": response.status_code,
                "duration_ms": round(duration * 1000, 2),
                "success": response.status_code < 400
            })
            
            # Log based on status
            if response.status_code >= 500:
                logger.error(f"Request failed: {json.dumps(log_data)}")
            elif response.status_code >= 400:
                logger.warning(f"Client error: {json.dumps(log_data)}")
            else:
                logger.info(f"Request completed: {json.dumps(log_data)}")
            
            # Add performance headers
            response.headers['X-Response-Time'] = str(duration)
            
            return response
            
        except Exception as e:
            duration = time.time() - start_time
            log_data.update({
                "status_code": 500,
                "duration_ms": round(duration * 1000, 2),
                "success": False,
                "error": str(e)
            })
            logger.error(f"Request exception: {json.dumps(log_data)}")
            raise

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Add security headers to all responses
    """
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Security headers
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Content-Security-Policy'] = "default-src 'self'"
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        return response

class MetricsCollector:
    """
    Collect application metrics for monitoring
    """
    def __init__(self):
        self.request_count = {}
        self.error_count = {}
        self.response_times = []
        self.active_requests = 0
        
    def record_request(self, method: str, path: str, status: int, duration: float):
        """Record request metrics"""
        key = f"{method}:{path}"
        
        if key not in self.request_count:
            self.request_count[key] = 0
        self.request_count[key] += 1
        
        if status >= 400:
            if key not in self.error_count:
                self.error_count[key] = 0
            self.error_count[key] += 1
        
        self.response_times.append(duration)
        # Keep only last 1000 response times
        if len(self.response_times) > 1000:
            self.response_times = self.response_times[-1000:]
    
    def get_metrics(self) -> dict:
        """Get current metrics"""
        avg_response_time = sum(self.response_times) / len(self.response_times) if self.response_times else 0
        
        return {
            "total_requests": sum(self.request_count.values()),
            "total_errors": sum(self.error_count.values()),
            "active_requests": self.active_requests,
            "avg_response_time_ms": round(avg_response_time * 1000, 2),
            "request_count_by_endpoint": self.request_count,
            "error_count_by_endpoint": self.error_count
        }

# Global metrics collector
metrics_collector = MetricsCollector()

class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Collect metrics for monitoring
    """
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        metrics_collector.active_requests += 1
        start_time = time.time()
        
        try:
            response = await call_next(request)
            duration = time.time() - start_time
            
            # Record metrics
            metrics_collector.record_request(
                request.method,
                request.url.path,
                response.status_code,
                duration
            )
            
            return response
            
        finally:
            metrics_collector.active_requests -= 1

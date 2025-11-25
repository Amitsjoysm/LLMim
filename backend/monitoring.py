"""
Monitoring and observability utilities
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
import psutil
import os
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient

monitoring_router = APIRouter(prefix="/api/monitoring", tags=["Monitoring"])

async def get_db():
    """Get database connection"""
    from server import db
    return db

@monitoring_router.get("/health")
async def health_check_detailed(database=Depends(get_db)):
    """
    Comprehensive health check with dependency status
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
        "checks": {}
    }
    
    # Check database
    try:
        await database.command('ping')
        health_status["checks"]["database"] = {
            "status": "up",
            "message": "MongoDB connection successful"
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["checks"]["database"] = {
            "status": "down",
            "message": str(e)
        }
    
    # Check environment variables
    required_env = ['MONGO_URL', 'DB_NAME', 'JWT_SECRET_KEY']
    missing_env = [var for var in required_env if not os.environ.get(var)]
    
    if missing_env:
        health_status["status"] = "unhealthy"
        health_status["checks"]["environment"] = {
            "status": "down",
            "message": f"Missing environment variables: {', '.join(missing_env)}"
        }
    else:
        health_status["checks"]["environment"] = {
            "status": "up",
            "message": "All required environment variables present"
        }
    
    # Check AI service (optional)
    groq_key = os.environ.get('GROQ_API_KEY')
    health_status["checks"]["ai_service"] = {
        "status": "up" if groq_key else "not_configured",
        "message": "Groq API key configured" if groq_key else "Groq API key not configured (optional)"
    }
    
    # Check payment services (optional)
    stripe_key = os.environ.get('STRIPE_SECRET_KEY')
    razorpay_key = os.environ.get('RAZORPAY_KEY_SECRET')
    
    health_status["checks"]["payment_stripe"] = {
        "status": "up" if stripe_key else "not_configured",
        "message": "Stripe configured" if stripe_key else "Stripe not configured (optional)"
    }
    
    health_status["checks"]["payment_razorpay"] = {
        "status": "up" if razorpay_key else "not_configured",
        "message": "Razorpay configured" if razorpay_key else "Razorpay not configured (optional)"
    }
    
    return health_status

@monitoring_router.get("/health/ready")
async def readiness_check(database=Depends(get_db)):
    """
    Kubernetes readiness probe
    """
    try:
        # Check if database is accessible
        await database.command('ping')
        return {"status": "ready"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service not ready: {str(e)}")

@monitoring_router.get("/health/live")
async def liveness_check():
    """
    Kubernetes liveness probe
    """
    return {"status": "alive"}

@monitoring_router.get("/metrics")
async def get_metrics():
    """
    Application metrics endpoint
    """
    from middleware.production import metrics_collector
    
    # System metrics
    cpu_percent = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    # Application metrics
    app_metrics = metrics_collector.get_metrics()
    
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system": {
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_available_mb": memory.available / (1024 * 1024),
            "disk_percent": disk.percent,
            "disk_free_gb": disk.free / (1024 ** 3)
        },
        "application": app_metrics
    }

@monitoring_router.get("/metrics/prometheus")
async def prometheus_metrics():
    """
    Prometheus-compatible metrics format
    """
    from middleware.production import metrics_collector
    
    app_metrics = metrics_collector.get_metrics()
    
    # Generate Prometheus format
    lines = []
    
    # Total requests
    lines.append(f"# HELP http_requests_total Total HTTP requests")
    lines.append(f"# TYPE http_requests_total counter")
    lines.append(f"http_requests_total {app_metrics['total_requests']}")
    
    # Total errors
    lines.append(f"# HELP http_errors_total Total HTTP errors")
    lines.append(f"# TYPE http_errors_total counter")
    lines.append(f"http_errors_total {app_metrics['total_errors']}")
    
    # Active requests
    lines.append(f"# HELP http_requests_active Currently active requests")
    lines.append(f"# TYPE http_requests_active gauge")
    lines.append(f"http_requests_active {app_metrics['active_requests']}")
    
    # Average response time
    lines.append(f"# HELP http_response_time_ms Average response time in milliseconds")
    lines.append(f"# TYPE http_response_time_ms gauge")
    lines.append(f"http_response_time_ms {app_metrics['avg_response_time_ms']}")
    
    # System metrics
    lines.append(f"# HELP system_cpu_percent CPU usage percentage")
    lines.append(f"# TYPE system_cpu_percent gauge")
    lines.append(f"system_cpu_percent {psutil.cpu_percent(interval=0.1)}")
    
    lines.append(f"# HELP system_memory_percent Memory usage percentage")
    lines.append(f"# TYPE system_memory_percent gauge")
    lines.append(f"system_memory_percent {psutil.virtual_memory().percent}")
    
    return "\n".join(lines)

@monitoring_router.get("/version")
async def get_version():
    """
    Get application version information
    """
    return {
        "version": "1.0.0",
        "build_date": "2025-01-01",
        "environment": os.environ.get('ENVIRONMENT', 'development'),
        "python_version": os.sys.version,
        "features": {
            "ai_processing": bool(os.environ.get('GROQ_API_KEY')),
            "stripe_payments": bool(os.environ.get('STRIPE_SECRET_KEY')),
            "razorpay_payments": bool(os.environ.get('RAZORPAY_KEY_SECRET')),
            "email_service": bool(os.environ.get('SENDGRID_API_KEY') or os.environ.get('AWS_SES_REGION')),
            "google_vision": bool(os.environ.get('GOOGLE_APPLICATION_CREDENTIALS'))
        }
    }

"""Global Error Handler"""

from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class ErrorResponse:
    """Standardized error response"""
    
    @staticmethod
    def format_error(
        status_code: int,
        message: str,
        details: any = None,
        error_code: str = None
    ) -> dict:
        """Format error response"""
        response = {
            "error": True,
            "status_code": status_code,
            "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        if error_code:
            response["error_code"] = error_code
        
        if details:
            response["details"] = details
        
        return response


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(x) for x in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    logger.warning(f"Validation error on {request.url.path}: {errors}")
    
    return JSONResponse(
        status_code=422,
        content=ErrorResponse.format_error(
            status_code=422,
            message="Validation error",
            details=errors,
            error_code="VALIDATION_ERROR"
        )
    )


async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    logger.warning(f"HTTP {exc.status_code} on {request.url.path}: {exc.detail}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse.format_error(
            status_code=exc.status_code,
            message=exc.detail,
            error_code=f"HTTP_{exc.status_code}"
        ),
        headers=getattr(exc, "headers", None)
    )


async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception on {request.url.path}: {exc}", exc_info=True)
    
    # Don't expose internal error details in production
    return JSONResponse(
        status_code=500,
        content=ErrorResponse.format_error(
            status_code=500,
            message="Internal server error. Please try again later.",
            error_code="INTERNAL_ERROR"
        )
    )


def setup_error_handlers(app):
    """Setup all error handlers"""
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)

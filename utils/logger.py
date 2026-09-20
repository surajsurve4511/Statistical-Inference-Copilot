import logging
import sys
from pathlib import Path
from loguru import logger
import json

def setup_logging():
    """Setup comprehensive logging for the application"""
    
    # Create logs directory if it doesn't exist
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Remove default handler
    logger.remove()
    
    # Add console handler with color
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO",
        colorize=True
    )
    
    # Add file handler for all logs
    logger.add(
        log_dir / "app.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG",
        rotation="10 MB",
        retention="7 days",
        compression="zip"
    )
    
    # Add file handler for errors only
    logger.add(
        log_dir / "errors.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="ERROR",
        rotation="5 MB",
        retention="30 days",
        compression="zip"
    )
    
    # Intercept standard logging
    class InterceptHandler(logging.Handler):
        def emit(self, record):
            try:
                level = logger.level(record.levelname).name
            except ValueError:
                level = record.levelno
            
            frame, depth = logging.currentframe(), 2
            while frame.f_code.co_filename == logging.__file__:
                frame = frame.f_back
                depth += 1
            
            logger.opt(depth=depth, exception=record.exc_info).log(
                level, record.getMessage()
            )
    
    # Replace standard logging handlers
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
    
    # Set specific loggers
    for name in logging.root.manager.loggerDict.keys():
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True
    
    logger.info("Logging system initialized")

def get_logger(name: str):
    """Get a logger instance for a specific module"""
    return logger.bind(name=name)

def log_function_call(func_name: str, args: dict = None, kwargs: dict = None):
    """Decorator to log function calls with parameters"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            logger.debug(f"Calling {func_name} with args={args}, kwargs={kwargs}")
            try:
                result = func(*args, **kwargs)
                logger.debug(f"{func_name} completed successfully")
                return result
            except Exception as e:
                logger.error(f"{func_name} failed with error: {str(e)}")
                raise
        return wrapper
    return decorator

def log_analysis_step(step_name: str, job_id: str = None, details: dict = None):
    """Log analysis workflow steps"""
    log_data = {
        "step": step_name,
        "timestamp": logger._core.now().isoformat(),
        "details": details or {}
    }
    
    if job_id:
        log_data["job_id"] = job_id
    
    logger.info(f"Analysis step: {step_name}", extra=log_data)

def log_statistical_result(test_name: str, result: dict, job_id: str = None):
    """Log statistical test results"""
    log_data = {
        "test_name": test_name,
        "result": result,
        "timestamp": logger._core.now().isoformat()
    }
    
    if job_id:
        log_data["job_id"] = job_id
    
    logger.info(f"Statistical test completed: {test_name}", extra=log_data)

def log_error(error: Exception, context: dict = None, job_id: str = None):
    """Log errors with context"""
    log_data = {
        "error_type": type(error).__name__,
        "error_message": str(error),
        "context": context or {},
        "timestamp": logger._core.now().isoformat()
    }
    
    if job_id:
        log_data["job_id"] = job_id
    
    logger.error(f"Error occurred: {type(error).__name__}: {str(error)}", extra=log_data)

import os
from pathlib import Path
from typing import Dict, Any, Optional
import json
from pydantic import BaseSettings

class Config(BaseSettings):
    """Configuration management for the Statistical Inference Copilot"""
    
    # Application settings
    APP_NAME: str = "Statistical Inference Copilot"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Server settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # R service settings
    R_SERVICE_URL: str = "http://localhost:8001"
    R_SERVICE_TIMEOUT: int = 30
    
    # Ollama settings
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b-instruct"
    OLLAMA_TIMEOUT: int = 60
    
    # File upload settings
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB
    ALLOWED_EXTENSIONS: list = [".csv", ".xlsx", ".xls", ".parquet", ".json", ".txt"]
    UPLOAD_DIR: str = "uploads"
    
    # Analysis settings
    MAX_ANALYSIS_TIME: int = 300  # 5 minutes
    ENABLE_BACKGROUND_TASKS: bool = True
    MAX_CONCURRENT_JOBS: int = 5
    
    # Logging settings
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"
    LOG_RETENTION_DAYS: int = 7
    
    # Report settings
    REPORT_OUTPUT_DIR: str = "reports"
    REPORT_FORMATS: list = ["pptx", "pdf"]
    ENABLE_CHARTS: bool = True
    
    # Training settings
    TRAINING_DATA_DIR: str = "training_data"
    MODEL_OUTPUT_DIR: str = "trained_models"
    ENABLE_MODEL_TRAINING: bool = False
    
    # Security settings
    ENABLE_CORS: bool = True
    ALLOWED_ORIGINS: list = ["*"]
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._ensure_directories()
    
    def _ensure_directories(self):
        """Ensure required directories exist"""
        directories = [
            self.UPLOAD_DIR,
            self.LOG_DIR,
            self.REPORT_OUTPUT_DIR,
            self.TRAINING_DATA_DIR,
            self.MODEL_OUTPUT_DIR
        ]
        
        for directory in directories:
            Path(directory).mkdir(exist_ok=True)
    
    def get_r_service_config(self) -> Dict[str, Any]:
        """Get R service configuration"""
        return {
            "url": self.R_SERVICE_URL,
            "timeout": self.R_SERVICE_TIMEOUT,
            "endpoints": {
                "health": f"{self.R_SERVICE_URL}/health",
                "describe": f"{self.R_SERVICE_URL}/describe",
                "test": f"{self.R_SERVICE_URL}/test",
                "regress": f"{self.R_SERVICE_URL}/regress",
                "plot": f"{self.R_SERVICE_URL}/plot"
            }
        }
    
    def get_ollama_config(self) -> Dict[str, Any]:
        """Get Ollama configuration"""
        return {
            "url": self.OLLAMA_URL,
            "model": self.OLLAMA_MODEL,
            "timeout": self.OLLAMA_TIMEOUT,
            "endpoints": {
                "chat": f"{self.OLLAMA_URL}/api/chat",
                "generate": f"{self.OLLAMA_URL}/api/generate"
            }
        }
    
    def get_analysis_config(self) -> Dict[str, Any]:
        """Get analysis configuration"""
        return {
            "max_time": self.MAX_ANALYSIS_TIME,
            "background_tasks": self.ENABLE_BACKGROUND_TASKS,
            "max_concurrent": self.MAX_CONCURRENT_JOBS,
            "timeouts": {
                "ingestion": 60,
                "planning": 30,
                "execution": 180,
                "reporting": 60
            }
        }
    
    def get_file_handling_config(self) -> Dict[str, Any]:
        """Get file handling configuration"""
        return {
            "max_size": self.MAX_FILE_SIZE,
            "allowed_extensions": self.ALLOWED_EXTENSIONS,
            "upload_dir": self.UPLOAD_DIR,
            "temp_dir": "temp"
        }
    
    def validate_config(self) -> bool:
        """Validate configuration settings"""
        errors = []
        
        # Check if R service is accessible
        try:
            import requests
            response = requests.get(f"{self.R_SERVICE_URL}/health", timeout=5)
            if response.status_code != 200:
                errors.append(f"R service not accessible at {self.R_SERVICE_URL}")
        except Exception as e:
            errors.append(f"R service connection failed: {e}")
        
        # Check if Ollama is accessible
        try:
            import requests
            response = requests.get(f"{self.OLLAMA_URL}/api/tags", timeout=5)
            if response.status_code != 200:
                errors.append(f"Ollama service not accessible at {self.OLLAMA_URL}")
        except Exception as e:
            errors.append(f"Ollama service connection failed: {e}")
        
        # Check directory permissions
        for directory in [self.UPLOAD_DIR, self.LOG_DIR, self.REPORT_OUTPUT_DIR]:
            if not os.access(directory, os.W_OK):
                errors.append(f"No write permission for directory: {directory}")
        
        if errors:
            print("Configuration validation errors:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            "app": {
                "name": self.APP_NAME,
                "version": self.APP_VERSION,
                "debug": self.DEBUG
            },
            "server": {
                "host": self.HOST,
                "port": self.PORT
            },
            "r_service": self.get_r_service_config(),
            "ollama": self.get_ollama_config(),
            "analysis": self.get_analysis_config(),
            "file_handling": self.get_file_handling_config(),
            "logging": {
                "level": self.LOG_LEVEL,
                "directory": self.LOG_DIR,
                "retention_days": self.LOG_RETENTION_DAYS
            },
            "reporting": {
                "output_dir": self.REPORT_OUTPUT_DIR,
                "formats": self.REPORT_FORMATS,
                "enable_charts": self.ENABLE_CHARTS
            }
        }
    
    def save_to_file(self, filepath: str = "config.json"):
        """Save configuration to file"""
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load_from_file(cls, filepath: str = "config.json") -> 'Config':
        """Load configuration from file"""
        if Path(filepath).exists():
            with open(filepath, 'r') as f:
                config_data = json.load(f)
            
            # Flatten nested config
            flat_config = {}
            for section, values in config_data.items():
                if isinstance(values, dict):
                    for key, value in values.items():
                        flat_config[f"{section.upper()}_{key.upper()}"] = value
                else:
                    flat_config[section.upper()] = values
            
            return cls(**flat_config)
        
        return cls()

# Global configuration instance
config = Config()

if __name__ == "__main__":
    # Test configuration
    print("Configuration validation:")
    if config.validate_config():
        print("✓ Configuration is valid")
    else:
        print("✗ Configuration has errors")
    
    print("\nConfiguration summary:")
    config_dict = config.to_dict()
    for section, values in config_dict.items():
        print(f"\n{section.upper()}:")
        for key, value in values.items():
            print(f"  {key}: {value}")

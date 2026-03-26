import os
from typing import Optional
from pydantic import BaseSettings, Field

class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # AWS Configuration
    aws_region: str = Field(default='us-east-1', env='AWS_REGION')
    project_name: str = Field(default='medical-doc-processor', env='PROJECT_NAME')
    environment: str = Field(default='dev', env='ENVIRONMENT')
    
    # S3 Configuration
    s3_raw_bucket: Optional[str] = Field(default=None, env='S3_RAW_BUCKET')
    s3_processed_bucket: Optional[str] = Field(default=None, env='S3_PROCESSED_BUCKET')
    
    # DynamoDB Configuration
    dynamodb_table: Optional[str] = Field(default=None, env='DYNAMODB_TABLE')
    
    # KMS Configuration
    kms_key_id: Optional[str] = Field(default=None, env='KMS_KEY_ID')
    
    # Step Functions Configuration
    step_functions_arn: Optional[str] = Field(default=None, env='STEP_FUNCTIONS_ARN')
    
    # Processing Configuration
    max_file_size_mb: int = Field(default=10, env='MAX_FILE_SIZE_MB')
    supported_formats: list = Field(default=['pdf', 'png', 'jpg', 'jpeg', 'tiff'])
    
    # Security Configuration
    enable_phi_detection: bool = Field(default=True, env='ENABLE_PHI_DETECTION')
    enable_content_moderation: bool = Field(default=True, env='ENABLE_CONTENT_MODERATION')
    
    # Logging Configuration
    log_level: str = Field(default='INFO', env='LOG_LEVEL')
    cloudwatch_log_group: Optional[str] = Field(default=None, env='CLOUDWATCH_LOG_GROUP')
    
    class Config:
        env_file = '.env'
        case_sensitive = False

# Global settings instance
settings = Settings()
"""
Application configuration management using pydantic-settings
"""
from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Application
    app_name: str = Field(default="Medical Docs Processor", alias="APP_NAME")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    debug: bool = Field(default=True, alias="DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    # Server
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    
    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/medical_docs",
        alias="DATABASE_URL"
    )
    db_pool_size: int = Field(default=20, alias="DB_POOL_SIZE")
    db_max_overflow: int = Field(default=10, alias="DB_MAX_OVERFLOW")
    db_echo: bool = Field(default=False, alias="DB_ECHO")
    
    # AWS Bedrock
    aws_region: str = Field(default="us-east-1", alias="AWS_REGION")
    aws_profile: str | None = Field(default=None, alias="AWS_PROFILE")
    aws_access_key_id: str | None = Field(default=None, alias="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: str | None = Field(default=None, alias="AWS_SECRET_ACCESS_KEY")
    bedrock_model_sonnet: str = Field(
        default="anthropic.claude-3-sonnet-20240229-v1:0",
        alias="BEDROCK_MODEL_SONNET"
    )
    bedrock_model_opus: str = Field(
        default="anthropic.claude-3-opus-20240229-v1:0",
        alias="BEDROCK_MODEL_OPUS"
    )
    
    # AWS Titan Embeddings
    titan_embedding_model: str = Field(
        default="amazon.titan-embed-text-v2:0",
        alias="TITAN_EMBEDDING_MODEL"
    )
    
    # LLM Provider Selection
    llm_provider: str = Field(
        default="bedrock",
        alias="LLM_PROVIDER"
    )  # "bedrock" or "openai"
    
    # OpenAI Configuration
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(
        default="gpt-4-turbo-preview",
        alias="OPENAI_MODEL"
    )
    openai_embedding_model: str = Field(
        default="text-embedding-3-small",
        alias="OPENAI_EMBEDDING_MODEL"
    )
    openai_embedding_dimensions: int = Field(
        default=1536,
        alias="OPENAI_EMBEDDING_DIMENSIONS"
    )
    
    # NIH APIs
    nih_rxnorm_api_url: str = Field(
        default="https://rxnav.nlm.nih.gov/REST",
        alias="NIH_RXNORM_API_URL"
    )
    nih_icd10_api_url: str = Field(
        default="https://clinicaltables.nlm.nih.gov/api/icd10cm/v3/search",
        alias="NIH_ICD10_API_URL"
    )
    
    # LLM Configuration
    llm_max_tokens: int = Field(default=4096, alias="LLM_MAX_TOKENS")
    llm_temperature: float = Field(default=0.0, alias="LLM_TEMPERATURE")
    llm_timeout: int = Field(default=60, alias="LLM_TIMEOUT")
    
    # Vector Search
    vector_dimensions: int = Field(default=1024, alias="VECTOR_DIMENSIONS")
    vector_top_k: int = Field(default=5, alias="VECTOR_TOP_K")
    chunk_size: int = Field(default=500, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=50, alias="CHUNK_OVERLAP")
    
    # FHIR Configuration
    fhir_base_url: str = Field(default="http://localhost:8080/fhir", alias="FHIR_BASE_URL")
    fhir_version: str = Field(default="R4", alias="FHIR_VERSION")
    
    # Rate Limiting
    rate_limit_per_minute: int = Field(default=60, alias="RATE_LIMIT_PER_MINUTE")
    
    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        alias="CORS_ORIGINS"
    )
    cors_allow_credentials: bool = Field(default=True, alias="CORS_ALLOW_CREDENTIALS")
    cors_allow_methods: List[str] = Field(default=["*"], alias="CORS_ALLOW_METHODS")
    cors_allow_headers: List[str] = Field(default=["*"], alias="CORS_ALLOW_HEADERS")
    
    # Caching
    enable_cache: bool = Field(default=True, alias="ENABLE_CACHE")
    cache_ttl: int = Field(default=3600, alias="CACHE_TTL")
    
    # Monitoring
    enable_metrics: bool = Field(default=True, alias="ENABLE_METRICS")
    metrics_port: int = Field(default=9090, alias="METRICS_PORT")
    
    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list"""
        if isinstance(v, str):
            import json
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return [origin.strip() for origin in v.split(",")]
        return v
    
    @property
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.environment.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development"""
        return self.environment.lower() == "development"


# Create global settings instance
settings = Settings()

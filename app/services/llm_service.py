"""
Unified LLM Service

Provides a consistent interface for LLM operations regardless of provider (Bedrock or OpenAI).
"""
import logging
from typing import Optional, List

from app.core.config import settings
from app.services.bedrock_service import BedrockService
from app.services.openai_service import OpenAIService

logger = logging.getLogger(__name__)


class LLMService:
    """Unified LLM service that wraps provider-specific implementations"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.provider = settings.llm_provider.lower()
        
        # Initialize the appropriate service
        if self.provider == "openai":
            self.logger.info("Using OpenAI as LLM provider")
            self._llm = OpenAIService()
            self._embedding_service = OpenAIService()
        elif self.provider == "bedrock":
            self.logger.info("Using AWS Bedrock as LLM provider")
            self._llm = BedrockService()
            # Note: For Bedrock, embeddings use Titan which is separate
            self._embedding_service = None
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")
    
    async def generate_text(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 4000,
        temperature: float = 0.7,
        system_message: Optional[str] = None
    ) -> str:
        """
        Generate text using the configured LLM provider
        
        Args:
            prompt: User prompt
            model: Model name (provider-specific)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            system_message: Optional system message
            
        Returns:
            Generated text
        """
        if self.provider == "openai":
            return await self._llm.generate_text(
                prompt=prompt,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system_message=system_message
            )
        else:  # bedrock
            return await self._llm.generate_text(
                prompt=prompt,
                model=model or settings.bedrock_model_sonnet,
                max_tokens=max_tokens,
                temperature=temperature,
                system_message=system_message
            )
    
    async def generate_embeddings(
        self,
        texts: List[str],
        model: Optional[str] = None
    ) -> List[List[float]]:
        """
        Generate embeddings using the configured provider
        
        Args:
            texts: List of texts to embed
            model: Embedding model (provider-specific)
            
        Returns:
            List of embedding vectors
        """
        if self.provider == "openai":
            return await self._embedding_service.generate_embeddings(texts, model)
        else:
            # For Bedrock, we need to use the separate EmbeddingService
            # This is imported here to avoid circular dependencies
            from app.services.embedding_service import EmbeddingService
            embedding_service = EmbeddingService()
            embeddings = []
            for text in texts:
                embedding = await embedding_service.generate_embedding(text)
                embeddings.append(embedding)
            return embeddings
    
    async def generate_embedding(self, text: str, model: Optional[str] = None) -> List[float]:
        """Generate embedding for a single text"""
        embeddings = await self.generate_embeddings([text], model)
        return embeddings[0]
    
    @property
    def embedding_dimensions(self) -> int:
        """Get the embedding dimensions for the current provider"""
        if self.provider == "openai":
            return settings.openai_embedding_dimensions
        else:
            return settings.vector_dimensions  # Titan v2 uses 1024

"""
OpenAI Service for LLM operations

Provides OpenAI-based implementations for text generation and embeddings.
"""
import logging
from typing import Optional, List
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings

logger = logging.getLogger(__name__)


class OpenAIService:
    """Service for OpenAI API operations"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.default_model = settings.openai_model or "gpt-4-turbo-preview"
        self.embedding_model = settings.openai_embedding_model or "text-embedding-3-small"
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    async def generate_text(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 4000,
        temperature: float = 0.7,
        system_message: Optional[str] = None
    ) -> dict:
        """
        Generate text using OpenAI API
        
        Args:
            prompt: User prompt
            model: Model name (defaults to gpt-4o-mini)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            system_message: Optional system message
            
        Returns:
            Dict with content, model, and usage information
        """
        import time
        start_time = time.time()
        
        model = model or self.default_model
        
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})
        
        self.logger.info(f"Generating text with {model}")
        
        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            text = response.choices[0].message.content
            duration = time.time() - start_time
            
            # Log token usage
            if response.usage:
                self.logger.info(
                    f"OpenAI usage - Input: {response.usage.prompt_tokens}, "
                    f"Output: {response.usage.completion_tokens}, "
                    f"Total: {response.usage.total_tokens}"
                )
            
            # Return structured response matching Bedrock format
            return {
                "content": text,
                "model": model,
                "usage": {
                    "input_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "output_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0,
                },
                "duration": duration,
            }
            
        except Exception as e:
            self.logger.error(f"OpenAI API error: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    async def generate_embeddings(
        self,
        texts: List[str],
        model: Optional[str] = None
    ) -> List[List[float]]:
        """
        Generate embeddings using OpenAI API
        
        Args:
            texts: List of texts to embed
            model: Embedding model (defaults to text-embedding-3-small)
            
        Returns:
            List of embedding vectors
        """
        model = model or self.embedding_model
        
        self.logger.info(f"Generating embeddings for {len(texts)} texts with {model}")
        
        try:
            response = await self.client.embeddings.create(
                model=model,
                input=texts
            )
            
            embeddings = [item.embedding for item in response.data]
            
            self.logger.info(f"Generated {len(embeddings)} embeddings")
            return embeddings
            
        except Exception as e:
            self.logger.error(f"OpenAI embedding error: {e}")
            raise
    
    async def generate_embedding(self, text: str, model: Optional[str] = None) -> List[float]:
        """Generate embedding for a single text"""
        embeddings = await self.generate_embeddings([text], model)
        return embeddings[0]

"""
Embedding service for generating text embeddings using Amazon Titan
"""
import time
from typing import List, Optional
import boto3
import json
from botocore.exceptions import ClientError
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.logging import get_logger
from app.core.exceptions import ExternalAPIException

logger = get_logger(__name__)


class EmbeddingService:
    """Service for generating text embeddings using Amazon Titan Embeddings V2"""
    
    def __init__(self):
        """Initialize Bedrock client for embeddings"""
        # Use profile if specified, otherwise use access keys or default credentials
        session_kwargs = {"region_name": settings.aws_region}
        
        if settings.aws_profile:
            session_kwargs["profile_name"] = settings.aws_profile
        
        session = boto3.Session(**session_kwargs)
        
        client_kwargs = {"region_name": settings.aws_region}
        if settings.aws_access_key_id and settings.aws_secret_access_key:
            client_kwargs["aws_access_key_id"] = settings.aws_access_key_id
            client_kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
        
        self.client = session.client("bedrock-runtime", **client_kwargs)
        self.model_id = "amazon.titan-embed-text-v2:0"
        self.dimensions = settings.vector_dimensions
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_embedding(
        self,
        text: str,
        normalize: bool = True
    ) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Text to embed
            normalize: Whether to normalize the embedding vector
            
        Returns:
            List of floats representing the embedding vector
            
        Raises:
            ExternalAPIException: If embedding generation fails
        """
        start_time = time.time()
        
        try:
            # Prepare request body
            request_body = {
                "inputText": text,
                "dimensions": self.dimensions,
                "normalize": normalize
            }
            
            logger.info(
                "embedding_generation_started",
                text_length=len(text),
                dimensions=self.dimensions,
            )
            
            # Invoke Titan Embeddings
            response = self.client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(request_body),
                contentType="application/json",
                accept="application/json",
            )
            
            # Parse response
            response_body = json.loads(response["body"].read())
            embedding = response_body.get("embedding")
            
            if not embedding:
                raise ExternalAPIException(
                    "Titan Embeddings",
                    "No embedding returned in response"
                )
            
            duration = time.time() - start_time
            
            logger.info(
                "embedding_generated",
                text_length=len(text),
                embedding_length=len(embedding),
                duration=f"{duration:.3f}s",
            )
            
            return embedding
            
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            error_message = e.response.get("Error", {}).get("Message", str(e))
            
            logger.error(
                "embedding_generation_failed",
                error_code=error_code,
                error_message=error_message,
            )
            
            raise ExternalAPIException(
                "Titan Embeddings",
                f"Failed to generate embedding ({error_code}): {error_message}"
            )
        
        except Exception as e:
            logger.error(
                "embedding_generation_error",
                error=str(e),
            )
            raise ExternalAPIException(
                "Titan Embeddings",
                f"Unexpected error: {str(e)}"
            )
    
    async def generate_embeddings_batch(
        self,
        texts: List[str],
        batch_size: int = 25,
        normalize: bool = True
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches
        
        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process per batch
            normalize: Whether to normalize embeddings
            
        Returns:
            List of embedding vectors
        """
        embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = []
            
            for text in batch:
                embedding = await self.generate_embedding(text, normalize)
                batch_embeddings.append(embedding)
            
            embeddings.extend(batch_embeddings)
            
            logger.info(
                "batch_processed",
                batch_num=i // batch_size + 1,
                texts_processed=len(batch_embeddings),
                total_texts=len(texts),
            )
        
        return embeddings


# Singleton instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """Get or create embedding service singleton"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service

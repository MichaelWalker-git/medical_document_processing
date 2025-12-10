"""
AWS Bedrock service for LLM operations using Claude models
"""
import json
import time
from typing import Any, Dict, Optional
import boto3
from botocore.exceptions import ClientError
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.logging import get_logger
from app.core.exceptions import LLMException

logger = get_logger(__name__)


class BedrockService:
    """Service for AWS Bedrock Claude model operations"""
    
    def __init__(self):
        """Initialize Bedrock client"""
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
        self.sonnet_model = settings.bedrock_model_sonnet
        self.opus_model = settings.bedrock_model_opus
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def invoke_claude_sonnet(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        system: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Invoke Claude Sonnet model (faster, cost-effective)
        
        Args:
            prompt: User prompt/message
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-1)
            system: System prompt
            
        Returns:
            Response dict with content, tokens, and metadata
            
        Raises:
            LLMException: If invocation fails
        """
        return await self._invoke_claude(
            model_id=self.sonnet_model,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system,
        )
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def invoke_claude_opus(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        system: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Invoke Claude Opus model (more powerful, slower)
        
        Args:
            prompt: User prompt/message
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-1)
            system: System prompt
            
        Returns:
            Response dict with content, tokens, and metadata
            
        Raises:
            LLMException: If invocation fails
        """
        return await self._invoke_claude(
            model_id=self.opus_model,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system,
        )
    
    async def _invoke_claude(
        self,
        model_id: str,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        system: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Internal method to invoke Claude models
        
        Args:
            model_id: Bedrock model ID
            prompt: User prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            system: System prompt
            
        Returns:
            Response dict with content, tokens, and metadata
            
        Raises:
            LLMException: If invocation fails
        """
        start_time = time.time()
        
        # Set defaults
        max_tokens = max_tokens or settings.llm_max_tokens
        temperature = temperature if temperature is not None else settings.llm_temperature
        
        # Build request body
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        }
        
        # Add system prompt if provided
        if system:
            request_body["system"] = system
        
        try:
            logger.info(
                "bedrock_invocation_started",
                model_id=model_id,
                prompt_length=len(prompt),
                max_tokens=max_tokens,
            )
            
            # Invoke model
            response = self.client.invoke_model(
                modelId=model_id,
                body=json.dumps(request_body),
                contentType="application/json",
                accept="application/json",
            )
            
            # Parse response
            response_body = json.loads(response["body"].read())
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Extract content
            content = response_body.get("content", [{}])[0].get("text", "")
            
            # Extract usage
            usage = response_body.get("usage", {})
            input_tokens = usage.get("input_tokens", 0)
            output_tokens = usage.get("output_tokens", 0)
            total_tokens = input_tokens + output_tokens
            
            logger.info(
                "bedrock_invocation_completed",
                model_id=model_id,
                duration=f"{duration:.2f}s",
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
            )
            
            return {
                "content": content,
                "model": model_id,
                "usage": {
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": total_tokens,
                },
                "duration": duration,
                "stop_reason": response_body.get("stop_reason"),
            }
            
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            error_message = e.response.get("Error", {}).get("Message", str(e))
            
            logger.error(
                "bedrock_invocation_failed",
                model_id=model_id,
                error_code=error_code,
                error_message=error_message,
            )
            
            raise LLMException(
                f"Bedrock invocation failed ({error_code}): {error_message}"
            )
        
        except Exception as e:
            logger.error(
                "bedrock_invocation_error",
                model_id=model_id,
                error=str(e),
            )
            raise LLMException(f"Unexpected error during Bedrock invocation: {str(e)}")


# Singleton instance
_bedrock_service: Optional[BedrockService] = None


def get_bedrock_service() -> BedrockService:
    """Get or create Bedrock service singleton"""
    global _bedrock_service
    if _bedrock_service is None:
        _bedrock_service = BedrockService()
    return _bedrock_service

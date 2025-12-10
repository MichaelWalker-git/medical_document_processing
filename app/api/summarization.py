"""
Summarization API endpoints
"""
from fastapi import APIRouter, status

from app.schemas.summarization import SummarizeRequest, SummarizeResponse
from app.services.llm_service import LLMService
from app.utils.prompts import get_summarization_prompt
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)
router = APIRouter()


@router.post(
    "/summarize_note",
    response_model=SummarizeResponse,
    status_code=status.HTTP_200_OK,
    tags=["Summarization"],
    summary="Summarize a medical note",
    description="Generate a summary of a medical note using Claude Sonnet via AWS Bedrock",
)
async def summarize_note(
    request: SummarizeRequest,
) -> SummarizeResponse:
    """
    Summarize a medical note
    
    Creates different types of summaries:
    - **brief**: 2-3 sentence concise summary
    - **detailed**: Comprehensive summary with sections
    - **patient_friendly**: Simple language for patients
    
    Args:
        request: Summarization request with note text and summary type
        
    Returns:
        Generated summary with metadata
    """
    # Get LLM service (provider-agnostic)
    llm_service = LLMService()
    
    # Get appropriate prompt
    system_prompt, user_prompt = get_summarization_prompt(
        note_text=request.note_text,
        summary_type=request.summary_type.value,
    )
    
    logger.info(
        "summarization_requested",
        summary_type=request.summary_type,
        note_length=len(request.note_text),
        provider=settings.llm_provider,
    )
    
    # Start timing
    import time
    start_time = time.time()
    
    # Generate summary using configured provider
    if settings.llm_provider.lower() == "openai":
        # Use OpenAI service
        from app.services.openai_service import OpenAIService
        openai_service = OpenAIService()
        result = await openai_service.generate_text(
            prompt=user_prompt,
            system_message=system_prompt,
            max_tokens=1000,
            temperature=0.3,
        )
        
        # OpenAI returns a dict with structured response
        summary_text = result["content"]
        model_used = result["model"]
        input_tokens = result["usage"]["input_tokens"]
        output_tokens = result["usage"]["output_tokens"]
        total_tokens = result["usage"]["total_tokens"]
    else:
        # Use Bedrock service
        from app.services.bedrock_service import get_bedrock_service
        bedrock = get_bedrock_service()
        result = await bedrock.invoke_claude_sonnet(
            prompt=user_prompt,
            system=system_prompt,
            max_tokens=1000,
            temperature=0.3,
        )
        
        summary_text = result["content"]
        model_used = result["model"]
        input_tokens = result["usage"]["input_tokens"]
        output_tokens = result["usage"]["output_tokens"]
        total_tokens = result["usage"]["total_tokens"]
    
    duration = time.time() - start_time
    
    logger.info(
        "summarization_completed",
        summary_type=request.summary_type,
        provider=settings.llm_provider,
        model=model_used,
        tokens_used=total_tokens,
    )
    
    # Build response
    return SummarizeResponse(
        summary=summary_text,
        summary_type=request.summary_type.value,
        model=model_used,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        processing_time=duration,
    )

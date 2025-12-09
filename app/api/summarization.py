"""
Summarization API endpoints
"""
from fastapi import APIRouter, status

from app.schemas.summarization import SummarizeRequest, SummarizeResponse
from app.services.bedrock_service import get_bedrock_service
from app.utils.prompts import get_summarization_prompt
from app.core.logging import get_logger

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
    # Get Bedrock service
    bedrock = get_bedrock_service()
    
    # Get appropriate prompt
    system_prompt, user_prompt = get_summarization_prompt(
        note_text=request.note_text,
        summary_type=request.summary_type.value,
    )
    
    logger.info(
        "summarization_requested",
        summary_type=request.summary_type,
        note_length=len(request.note_text),
    )
    
    # Invoke Claude Sonnet (fast and cost-effective for summarization)
    result = await bedrock.invoke_claude_sonnet(
        prompt=user_prompt,
        system=system_prompt,
        max_tokens=1000,  # Summaries shouldn't be too long
        temperature=0.3,  # Lower temperature for more consistent summaries
    )
    
    logger.info(
        "summarization_completed",
        summary_type=request.summary_type,
        tokens_used=result["usage"]["total_tokens"],
    )
    
    # Build response
    return SummarizeResponse(
        summary=result["content"],
        summary_type=request.summary_type.value,
        model=result["model"],
        input_tokens=result["usage"]["input_tokens"],
        output_tokens=result["usage"]["output_tokens"],
        total_tokens=result["usage"]["total_tokens"],
        processing_time=result["duration"],
    )

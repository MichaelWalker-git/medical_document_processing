"""
API endpoints for RAG Q&A
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_db
from app.services.rag_service import get_rag_service
from app.schemas.rag import QuestionRequest, QuestionResponse, Source
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("/answer_question", response_model=QuestionResponse, status_code=200)
async def answer_question(
    request: QuestionRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Answer a question using RAG (Retrieval-Augmented Generation)
    
    This endpoint:
    1. Generates an embedding for the question
    2. Performs vector similarity search to find relevant document chunks
    3. Uses the retrieved context to generate an answer with Claude
    4. Returns the answer with source citations
    
    **Example Request:**
    ```json
    {
      "question": "What medications was the patient prescribed?",
      "top_k": 5,
      "document_id": null
    }
    ```
    
    **Example Response:**
    ```json
    {
      "answer": "According to Source 1, the patient was prescribed Lisinopril 10mg daily for hypertension and Metformin 500mg twice daily for type 2 diabetes.",
      "sources": [
        {
          "document_id": 1,
          "chunk_id": 3,
          "chunk_index": 2,
          "content": "Plan: 1. Lisinopril 10mg PO daily for HTN 2. Metformin 500mg PO BID for T2DM...",
          "similarity_score": 0.89
        }
      ],
      "num_sources": 1,
      "confidence": 0.89,
      "duration": 2.34
    }
    ```
    
    **Parameters:**
    - `question`: The question to answer
    - `top_k`: Number of chunks to retrieve (default: 5, max: 20)
    - `document_id`: Optional - restrict search to a specific document
    
    **Notes:**
    - Documents must be ingested first using `/ingest_document`
    - Higher `top_k` provides more context but may be slower
    - `similarity_score` ranges from 0-1 (higher is better)
    """
    try:
        service = get_rag_service()
        result = await service.answer_question(
            db=db,
            question=request.question,
            top_k=request.top_k,
            document_id=request.document_id,
        )
        
        # Convert sources to Pydantic models
        sources = [Source(**source) for source in result["sources"]]
        
        return QuestionResponse(
            answer=result["answer"],
            sources=sources,
            num_sources=result["num_sources"],
            confidence=result["confidence"],
            duration=result["duration"],
        )
        
    except Exception as e:
        logger.exception(
            "question_answering_failed",
            question=request.question[:100],
            error=str(e),
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to answer question: {str(e)}"
        )

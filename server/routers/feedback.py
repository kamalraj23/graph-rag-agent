from fastapi import APIRouter
from models.schemas import FeedbackRequest, FeedbackResponse
from services.chat_service import process_feedback
from utils.performance import measure_performance

# Create router
router = APIRouter()


@router.post("/feedback", response_model=FeedbackResponse)
@measure_performance("feedback")
async def feedback(request: FeedbackRequest):
    """
    Process user feedback on answers
    
    Args:
        request: Feedback request
        
    Returns:
        FeedbackResponse: Feedback response
    """
    result = await process_feedback(
        message_id=request.message_id,
        query=request.query,
        is_positive=request.is_positive,
        thread_id=request.thread_id,
        agent_type=request.agent_type
    )
    
    return FeedbackResponse(**result)
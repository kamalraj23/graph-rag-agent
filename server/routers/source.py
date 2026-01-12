from typing import Dict
from fastapi import APIRouter, HTTPException
from models.schemas import SourceRequest, SourceResponse, SourceInfoResponse, SourceInfoBatchRequest, ContentBatchRequest
from services.kg_service import get_source_content, get_source_file_info
from utils.neo4j_batch import BatchProcessor
from graphrag_agent.config.neo4jdb import get_db_manager

# Create router
router = APIRouter()


@router.post("/source", response_model=SourceResponse)
async def source(request: SourceRequest):
    """
    Process source content request
    
    Args:
        request: Source content request
        
    Returns:
        SourceResponse: Source content response
    """
    content = get_source_content(request.source_id)
    return SourceResponse(content=content)

@router.post("/source_info")
async def source_info(request: SourceRequest):
    """
    Process source file information request
    
    Args:
        request: Source content request
        
    Returns:
        Dict: Response containing file name and other information
    """
    info = get_source_file_info(request.source_id)
    return info

@router.post("/content_batch", response_model=Dict)
async def get_content_batch(request: ContentBatchRequest):
    """Batch get content"""
    try:
        # Get database driver
        db_manager = get_db_manager()
        driver = db_manager.get_driver()
        
        # Use BatchProcessor for batch processing
        result = BatchProcessor.get_content_batch(request.chunk_ids, driver)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to batch get content: {str(e)}")


@router.post("/source_info_batch", response_model=Dict)
async def get_source_info_batch(request: SourceInfoBatchRequest):
    """Batch get source information"""
    try:
        # Get database driver
        db_manager = get_db_manager()
        driver = db_manager.get_driver()
        
        # Use BatchProcessor for batch processing
        result = BatchProcessor.get_source_info_batch(request.source_ids, driver)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to batch get source information: {str(e)}")
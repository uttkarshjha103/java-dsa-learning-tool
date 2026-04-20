"""Cache management and retrieval endpoints."""

import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Depends, Query, Path, status
from pydantic import BaseModel, Field

from app.core.auth_middleware import get_current_user
from app.models.user import TokenData
from app.services.analysis_results_cache import AnalysisResultsCache
from app.core.config import get_redis
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/cache", tags=["cache"])


class CacheMetadata(BaseModel):
    """Cache metadata model."""
    created_at: datetime = Field(..., description="When the result was cached")
    expires_at: datetime = Field(..., description="When the cache entry expires")
    hit_count: int = Field(default=0, description="Number of times this cache entry was accessed")
    ttl_seconds: int = Field(..., description="Time-to-live in seconds")


class CachedAnalysisResult(BaseModel):
    """Cached analysis result with metadata."""
    scan_id: str = Field(..., description="Unique scan identifier")
    url: Optional[str] = Field(None, description="URL analyzed")
    verdict: str = Field(..., description="Detection verdict (PHISHING/LEGITIMATE/SUSPICIOUS)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    risk_score: float = Field(..., ge=0.0, le=100.0, description="Risk score")
    analysis_result: dict = Field(..., description="Complete analysis result")
    cache_metadata: CacheMetadata = Field(..., description="Cache metadata")
    related_analyses: List[str] = Field(default=[], description="Related scan IDs")
    recommended_actions: List[str] = Field(default=[], description="Recommended actions")


class CacheListResponse(BaseModel):
    """Response model for listing cached results."""
    total_count: int = Field(..., description="Total number of cached results")
    results: List[CachedAnalysisResult] = Field(..., description="List of cached results")
    page: int = Field(default=1, description="Current page number")
    page_size: int = Field(..., description="Results per page")


class CacheStatsResponse(BaseModel):
    """Cache statistics response model."""
    total_entries: int = Field(..., description="Total number of cached entries")
    by_type: dict = Field(..., description="Cache entries by type (url, email, sms)")
    default_ttl_seconds: int = Field(..., description="Default TTL in seconds")
    cache_size_estimate: str = Field(..., description="Estimated cache size")


class CacheDeleteResponse(BaseModel):
    """Response model for cache deletion."""
    deleted: bool = Field(..., description="Whether deletion was successful")
    message: str = Field(..., description="Deletion status message")


async def get_cache_service() -> AnalysisResultsCache:
    """Get cache service instance."""
    try:
        redis_client = get_redis()
        if not redis_client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Cache service unavailable"
            )
        return AnalysisResultsCache(redis_client)
    except Exception as e:
        logger.error(f"Error initializing cache service: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cache service unavailable"
        )


@router.get(
    "/results/{scan_id}",
    response_model=CachedAnalysisResult,
    status_code=status.HTTP_200_OK
)
async def get_cached_result(
    scan_id: str = Path(..., description="Scan ID to retrieve"),
    current_user: TokenData = Depends(get_current_user)
) -> CachedAnalysisResult:
    """
    Retrieve cached analysis result by scan ID.
    
    Returns the original analysis result along with cache metadata including:
    - Creation timestamp
    - Expiration timestamp
    - Hit count (number of times accessed)
    - Related analyses
    - Recommended actions
    
    **Path Parameters:**
    - `scan_id`: Unique scan identifier
    
    **Response:**
    - `scan_id`: Unique scan identifier
    - `url`: URL that was analyzed
    - `verdict`: Detection verdict
    - `confidence`: Confidence score (0-1)
    - `risk_score`: Risk score (0-100)
    - `analysis_result`: Complete analysis result
    - `cache_metadata`: Cache creation/expiration info
    - `related_analyses`: Related scan IDs
    - `recommended_actions`: Recommended actions
    
    **Example:**
    ```
    GET /api/v1/cache/results/550e8400-e29b-41d4-a716-446655440000
    ```
    """
    try:
        cache_service = await get_cache_service()
        
        # Try to retrieve from cache using scan_id as key
        cache_key = f"scan:{scan_id}"
        cached_data = await cache_service.redis.get(cache_key)
        
        if not cached_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cached result not found for scan ID: {scan_id}"
            )
        
        import json
        result_data = json.loads(cached_data)
        
        # Get TTL for this key
        ttl = await cache_service.redis.ttl(cache_key)
        if ttl == -1:
            ttl = cache_service.ttl
        
        # Get hit count
        hit_count_key = f"scan_hits:{scan_id}"
        hit_count = await cache_service.redis.incr(hit_count_key)
        await cache_service.redis.expire(hit_count_key, ttl)
        
        # Calculate metadata
        now = datetime.now()
        expires_at = datetime.fromtimestamp(
            datetime.now().timestamp() + ttl
        ) if ttl > 0 else datetime.now()
        
        metadata = CacheMetadata(
            created_at=now,
            expires_at=expires_at,
            hit_count=hit_count,
            ttl_seconds=ttl
        )
        
        # Build response
        response = CachedAnalysisResult(
            scan_id=scan_id,
            url=result_data.get("url"),
            verdict=result_data.get("verdict", "UNKNOWN"),
            confidence=result_data.get("confidence", 0.0),
            risk_score=result_data.get("risk_score", 0.0),
            analysis_result=result_data,
            cache_metadata=metadata,
            related_analyses=[],
            recommended_actions=[result_data.get("recommended_action", "")]
        )
        
        logger.info(f"Retrieved cached result for scan ID: {scan_id}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving cached result: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving cached result: {str(e)}"
        )


@router.get(
    "/results",
    response_model=CacheListResponse,
    status_code=status.HTTP_200_OK
)
async def list_cached_results(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Results per page"),
    verdict_filter: Optional[str] = Query(None, description="Filter by verdict (PHISHING/LEGITIMATE/SUSPICIOUS)"),
    current_user: TokenData = Depends(get_current_user)
) -> CacheListResponse:
    """
    List cached analysis results for the current user.
    
    Returns paginated list of cached results with metadata. Results can be filtered
    by verdict type.
    
    **Query Parameters:**
    - `page`: Page number (default: 1)
    - `page_size`: Results per page (default: 10, max: 100)
    - `verdict_filter`: Optional filter by verdict (PHISHING/LEGITIMATE/SUSPICIOUS)
    
    **Response:**
    - `total_count`: Total number of cached results
    - `results`: List of cached analysis results
    - `page`: Current page number
    - `page_size`: Results per page
    
    **Example:**
    ```
    GET /api/v1/cache/results?page=1&page_size=20
    GET /api/v1/cache/results?page=1&verdict_filter=PHISHING
    ```
    """
    try:
        cache_service = await get_cache_service()
        
        # Get all scan keys
        scan_keys = await cache_service.redis.keys("scan:*")
        
        if not scan_keys:
            return CacheListResponse(
                total_count=0,
                results=[],
                page=page,
                page_size=page_size
            )
        
        import json
        results = []
        
        for key in scan_keys:
            try:
                cached_data = await cache_service.redis.get(key)
                if not cached_data:
                    continue
                
                result_data = json.loads(cached_data)
                
                # Apply verdict filter if specified
                if verdict_filter and result_data.get("verdict") != verdict_filter:
                    continue
                
                scan_id = key.decode() if isinstance(key, bytes) else key
                scan_id = scan_id.replace("scan:", "")
                
                # Get TTL
                ttl = await cache_service.redis.ttl(key)
                if ttl == -1:
                    ttl = cache_service.ttl
                
                # Get hit count
                hit_count_key = f"scan_hits:{scan_id}"
                hit_count = await cache_service.redis.get(hit_count_key)
                hit_count = int(hit_count) if hit_count else 0
                
                now = datetime.now()
                expires_at = datetime.fromtimestamp(
                    now.timestamp() + ttl
                ) if ttl > 0 else now
                
                metadata = CacheMetadata(
                    created_at=now,
                    expires_at=expires_at,
                    hit_count=hit_count,
                    ttl_seconds=ttl
                )
                
                result = CachedAnalysisResult(
                    scan_id=scan_id,
                    url=result_data.get("url"),
                    verdict=result_data.get("verdict", "UNKNOWN"),
                    confidence=result_data.get("confidence", 0.0),
                    risk_score=result_data.get("risk_score", 0.0),
                    analysis_result=result_data,
                    cache_metadata=metadata,
                    related_analyses=[],
                    recommended_actions=[result_data.get("recommended_action", "")]
                )
                results.append(result)
                
            except Exception as e:
                logger.warning(f"Error processing cache key {key}: {e}")
                continue
        
        # Sort by creation time (newest first)
        results.sort(key=lambda x: x.cache_metadata.created_at, reverse=True)
        
        # Apply pagination
        total_count = len(results)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_results = results[start_idx:end_idx]
        
        logger.info(f"Listed {len(paginated_results)} cached results (page {page})")
        
        return CacheListResponse(
            total_count=total_count,
            results=paginated_results,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        logger.error(f"Error listing cached results: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing cached results: {str(e)}"
        )


@router.delete(
    "/results/{scan_id}",
    response_model=CacheDeleteResponse,
    status_code=status.HTTP_200_OK
)
async def delete_cached_result(
    scan_id: str = Path(..., description="Scan ID to delete"),
    current_user: TokenData = Depends(get_current_user)
) -> CacheDeleteResponse:
    """
    Delete a specific cached analysis result by scan ID.
    
    Removes the cached result and associated metadata from the cache.
    
    **Path Parameters:**
    - `scan_id`: Unique scan identifier to delete
    
    **Response:**
    - `deleted`: Whether deletion was successful
    - `message`: Status message
    
    **Example:**
    ```
    DELETE /api/v1/cache/results/550e8400-e29b-41d4-a716-446655440000
    ```
    """
    try:
        cache_service = await get_cache_service()
        
        cache_key = f"scan:{scan_id}"
        hit_count_key = f"scan_hits:{scan_id}"
        
        # Delete both the result and hit count
        result = await cache_service.redis.delete(cache_key, hit_count_key)
        
        if result == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cached result not found for scan ID: {scan_id}"
            )
        
        logger.info(f"Deleted cached result for scan ID: {scan_id}")
        
        return CacheDeleteResponse(
            deleted=True,
            message=f"Successfully deleted cached result for scan ID: {scan_id}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting cached result: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting cached result: {str(e)}"
        )


@router.delete(
    "/results",
    response_model=CacheDeleteResponse,
    status_code=status.HTTP_200_OK
)
async def clear_all_cached_results(
    current_user: TokenData = Depends(get_current_user)
) -> CacheDeleteResponse:
    """
    Clear all cached analysis results for the current user.
    
    Removes all cached results and associated metadata from the cache.
    This operation cannot be undone.
    
    **Response:**
    - `deleted`: Whether deletion was successful
    - `message`: Status message with number of entries cleared
    
    **Example:**
    ```
    DELETE /api/v1/cache/results
    ```
    """
    try:
        cache_service = await get_cache_service()
        
        # Get all scan keys
        scan_keys = await cache_service.redis.keys("scan:*")
        hit_count_keys = await cache_service.redis.keys("scan_hits:*")
        
        all_keys = scan_keys + hit_count_keys
        
        if not all_keys:
            return CacheDeleteResponse(
                deleted=True,
                message="No cached results to clear"
            )
        
        # Delete all keys
        deleted_count = await cache_service.redis.delete(*all_keys)
        
        logger.info(f"Cleared {deleted_count} cache entries")
        
        return CacheDeleteResponse(
            deleted=True,
            message=f"Successfully cleared {deleted_count} cached results"
        )
        
    except Exception as e:
        logger.error(f"Error clearing cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error clearing cache: {str(e)}"
        )


@router.get(
    "/stats",
    response_model=CacheStatsResponse,
    status_code=status.HTTP_200_OK
)
async def get_cache_statistics(
    current_user: TokenData = Depends(get_current_user)
) -> CacheStatsResponse:
    """
    Get cache statistics and usage information.
    
    Returns information about cache usage including:
    - Total number of cached entries
    - Breakdown by analysis type (URL, email, SMS)
    - Default TTL
    - Estimated cache size
    
    **Response:**
    - `total_entries`: Total number of cached entries
    - `by_type`: Cache entries by type
    - `default_ttl_seconds`: Default TTL in seconds
    - `cache_size_estimate`: Estimated cache size
    
    **Example:**
    ```
    GET /api/v1/cache/stats
    ```
    """
    try:
        cache_service = await get_cache_service()
        
        # Get cache statistics
        stats = await cache_service.get_cache_stats()
        
        # Get scan-specific stats
        scan_keys = await cache_service.redis.keys("scan:*")
        hit_count_keys = await cache_service.redis.keys("scan_hits:*")
        
        total_entries = len(scan_keys) + stats.get("total_entries", 0)
        
        # Estimate cache size (rough estimate)
        cache_size_estimate = "Unknown"
        try:
            info = await cache_service.redis.info("memory")
            used_memory = info.get("used_memory_human", "Unknown")
            cache_size_estimate = used_memory
        except Exception as e:
            logger.warning(f"Could not get cache size: {e}")
        
        response = CacheStatsResponse(
            total_entries=total_entries,
            by_type=stats.get("by_type", {}),
            default_ttl_seconds=cache_service.ttl,
            cache_size_estimate=cache_size_estimate
        )
        
        logger.info(f"Retrieved cache statistics: {total_entries} total entries")
        return response
        
    except Exception as e:
        logger.error(f"Error getting cache statistics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting cache statistics: {str(e)}"
        )

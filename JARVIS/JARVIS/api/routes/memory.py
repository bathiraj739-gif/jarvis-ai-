"""FastAPI routes for accessing JARVIS memory.

Provides REST endpoints for memory storage, retrieval,
search, and management operations.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
import sys

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Add JARVIS root to path
jarvis_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(jarvis_root))

from brain import BrainOrchestrator
try:
    from memory_pkg.memory_manager import MemoryManager
except ImportError:
    from memory.memory_manager import MemoryManager
from security.security_integration import get_security_manager, SecurityManager
from api.server import get_jarvis_instance

logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Pydantic models
class MemoryEntry(BaseModel):
    """Model for memory entries."""
    content: str = Field(..., description="Memory content")
    category: Optional[str] = Field(default="general", description="Memory category")
    tags: Optional[List[str]] = Field(default=None, description="Memory tags")
    importance: Optional[float] = Field(default=1.0, description="Importance score (0-1)")
    expires_at: Optional[datetime] = Field(default=None, description="Expiration time")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")


class MemoryUpdate(BaseModel):
    """Model for memory updates."""
    content: Optional[str] = Field(default=None, description="Updated content")
    category: Optional[str] = Field(default=None, description="Updated category")
    tags: Optional[List[str]] = Field(default=None, description="Updated tags")
    importance: Optional[float] = Field(default=None, description="Updated importance")
    expires_at: Optional[datetime] = Field(default=None, description="Updated expiration")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Updated metadata")


class MemorySearch(BaseModel):
    """Model for memory search queries."""
    query: str = Field(..., description="Search query")
    category: Optional[str] = Field(default=None, description="Filter by category")
    tags: Optional[List[str]] = Field(default=None, description="Filter by tags")
    importance_min: Optional[float] = Field(default=0.0, description="Minimum importance")
    importance_max: Optional[float] = Field(default=1.0, description="Maximum importance")
    date_from: Optional[datetime] = Field(default=None, description="Start date filter")
    date_to: Optional[datetime] = Field(default=None, description="End date filter")
    limit: Optional[int] = Field(default=50, description="Maximum results")
    fuzzy: Optional[bool] = Field(default=True, description="Enable fuzzy search")


class MemoryResponse(BaseModel):
    """Response model for memory operations."""
    success: bool
    memory_id: Optional[str] = None
    message: str
    timestamp: str


# Security dependency
async def get_security_manager_instance() -> SecurityManager:
    """Get security manager instance."""
    return get_security_manager()


# Memory management helpers
async def get_memory_manager(jarvis: BrainOrchestrator) -> MemoryManager:
    """Get memory manager from JARVIS instance."""
    try:
        return await jarvis.get_memory_manager()
    except Exception as e:
        logger.error(f"Error getting memory manager: {e}")
        raise HTTPException(status_code=500, detail="Memory manager not available")


# API Endpoints
@router.post("/store", response_model=MemoryResponse)
async def store_memory(
    entry: MemoryEntry,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Store a new memory entry."""
    try:
        # Check if user has permission to store memories
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to store memories"
            )
        
        memory_manager = await get_memory_manager(jarvis)
        
        # Store memory
        memory_id = await memory_manager.store_memory(
            content=entry.content,
            category=entry.category,
            tags=entry.tags or [],
            importance=entry.importance,
            user_id=user_id,
            expires_at=entry.expires_at,
            metadata=entry.metadata or {}
        )
        
        return MemoryResponse(
            success=True,
            memory_id=memory_id,
            message="Memory stored successfully",
            timestamp=datetime.now().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error storing memory: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/retrieve/{memory_id}")
async def retrieve_memory(
    memory_id: str,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Retrieve a specific memory entry."""
    try:
        memory_manager = await get_memory_manager(jarvis)
        
        # Retrieve memory
        memory = await memory_manager.retrieve_memory(memory_id, user_id)
        
        if not memory:
            raise HTTPException(
                status_code=404,
                detail="Memory not found"
            )
        
        return {
            "memory": memory,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving memory: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/update/{memory_id}", response_model=MemoryResponse)
async def update_memory(
    memory_id: str,
    update: MemoryUpdate,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Update an existing memory entry."""
    try:
        # Check if user has permission to update memories
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to update memories"
            )
        
        memory_manager = await get_memory_manager(jarvis)
        
        # Check if memory exists
        existing = await memory_manager.retrieve_memory(memory_id, user_id)
        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Memory not found"
            )
        
        # Update memory
        success = await memory_manager.update_memory(
            memory_id=memory_id,
            user_id=user_id,
            content=update.content,
            category=update.category,
            tags=update.tags,
            importance=update.importance,
            expires_at=update.expires_at,
            metadata=update.metadata
        )
        
        if success:
            return MemoryResponse(
                success=True,
                memory_id=memory_id,
                message="Memory updated successfully",
                timestamp=datetime.now().isoformat()
            )
        else:
            return MemoryResponse(
                success=False,
                message="Failed to update memory",
                timestamp=datetime.now().isoformat()
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating memory: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/delete/{memory_id}", response_model=MemoryResponse)
async def delete_memory(
    memory_id: str,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Delete a memory entry."""
    try:
        # Check if user has permission to delete memories
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to delete memories"
            )
        
        memory_manager = await get_memory_manager(jarvis)
        
        # Check if memory exists
        existing = await memory_manager.retrieve_memory(memory_id, user_id)
        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Memory not found"
            )
        
        # Delete memory
        success = await memory_manager.delete_memory(memory_id, user_id)
        
        if success:
            return MemoryResponse(
                success=True,
                memory_id=memory_id,
                message="Memory deleted successfully",
                timestamp=datetime.now().isoformat()
            )
        else:
            return MemoryResponse(
                success=False,
                message="Failed to delete memory",
                timestamp=datetime.now().isoformat()
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting memory: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search")
async def search_memories(
    search: MemorySearch,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Search memory entries."""
    try:
        memory_manager = await get_memory_manager(jarvis)
        
        # Search memories
        results = await memory_manager.search_memories(
            query=search.query,
            user_id=user_id,
            category=search.category,
            tags=search.tags,
            importance_min=search.importance_min,
            importance_max=search.importance_max,
            date_from=search.date_from,
            date_to=search.date_to,
            limit=search.limit,
            fuzzy=search.fuzzy
        )
        
        return {
            "results": results,
            "total_count": len(results),
            "query": search.query,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error searching memories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_memories(
    category: Optional[str] = Query(default=None, description="Filter by category"),
    tags: Optional[List[str]] = Query(default=None, description="Filter by tags"),
    limit: int = Query(default=50, description="Maximum results"),
    offset: int = Query(default=0, description="Results offset"),
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """List memory entries with optional filtering."""
    try:
        memory_manager = await get_memory_manager(jarvis)
        
        # List memories
        memories = await memory_manager.list_memories(
            user_id=user_id,
            category=category,
            tags=tags,
            limit=limit,
            offset=offset
        )
        
        return {
            "memories": memories,
            "total_count": len(memories),
            "category": category,
            "tags": tags,
            "limit": limit,
            "offset": offset,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error listing memories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/categories")
async def get_memory_categories(
    user_id: Optional[str] = None,
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get all memory categories."""
    try:
        memory_manager = await get_memory_manager(jarvis)
        
        categories = await memory_manager.get_categories(user_id)
        
        return {
            "categories": categories,
            "total_count": len(categories),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting memory categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tags")
async def get_memory_tags(
    user_id: Optional[str] = None,
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get all memory tags."""
    try:
        memory_manager = await get_memory_manager(jarvis)
        
        tags = await memory_manager.get_tags(user_id)
        
        return {
            "tags": tags,
            "total_count": len(tags),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting memory tags: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_memory_statistics(
    user_id: Optional[str] = None,
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get memory statistics."""
    try:
        memory_manager = await get_memory_manager(jarvis)
        
        stats = await memory_manager.get_statistics(user_id)
        
        return {
            "statistics": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting memory statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/import")
async def import_memories(
    memories: List[MemoryEntry],
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Import multiple memory entries."""
    try:
        # Check if user has permission to import memories
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to import memories"
            )
        
        memory_manager = await get_memory_manager(jarvis)
        
        results = []
        success_count = 0
        
        for entry in memories:
            try:
                memory_id = await memory_manager.store_memory(
                    content=entry.content,
                    category=entry.category,
                    tags=entry.tags or [],
                    importance=entry.importance,
                    user_id=user_id,
                    expires_at=entry.expires_at,
                    metadata=entry.metadata or {}
                )
                results.append({
                    "success": True,
                    "memory_id": memory_id,
                    "content": entry.content[:100] + "..." if len(entry.content) > 100 else entry.content
                })
                success_count += 1
            except Exception as e:
                results.append({
                    "success": False,
                    "error": str(e),
                    "content": entry.content[:100] + "..." if len(entry.content) > 100 else entry.content
                })
        
        return {
            "results": results,
            "total_imported": len(memories),
            "successful_imports": success_count,
            "failed_imports": len(memories) - success_count,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error importing memories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export")
async def export_memories(
    category: Optional[str] = Query(default=None, description="Filter by category"),
    tags: Optional[List[str]] = Query(default=None, description="Filter by tags"),
    format: str = Query(default="json", description="Export format (json, csv)"),
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Export memory entries."""
    try:
        # Check if user has permission to export memories
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to export memories"
            )
        
        memory_manager = await get_memory_manager(jarvis)
        
        # Get memories to export
        memories = await memory_manager.list_memories(
            user_id=user_id,
            category=category,
            tags=tags,
            limit=10000  # Large limit for export
        )
        
        if format.lower() == "json":
            return {
                "memories": memories,
                "export_info": {
                    "total_count": len(memories),
                    "category": category,
                    "tags": tags,
                    "format": "json",
                    "exported_at": datetime.now().isoformat()
                }
            }
        elif format.lower() == "csv":
            # Convert to CSV format
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow(["id", "content", "category", "tags", "importance", "created_at", "expires_at"])
            
            # Write memories
            for memory in memories:
                writer.writerow([
                    memory.get("id", ""),
                    memory.get("content", ""),
                    memory.get("category", ""),
                    ",".join(memory.get("tags", [])),
                    memory.get("importance", ""),
                    memory.get("created_at", ""),
                    memory.get("expires_at", "")
                ])
            
            csv_content = output.getvalue()
            output.close()
            
            from fastapi.responses import Response
            return Response(
                content=csv_content,
                media_type="text/csv",
                headers={"Content-Disposition": "attachment; filename=jarvis_memories.csv"}
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported export format: {format}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting memories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cleanup")
async def cleanup_memories(
    expired_only: bool = Query(default=True, description="Only clean expired memories"),
    older_than_days: Optional[int] = Query(default=None, description="Clean memories older than this many days"),
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Clean up old or expired memory entries."""
    try:
        # Check if user has permission to cleanup memories
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to cleanup memories"
            )
        
        memory_manager = await get_memory_manager(jarvis)
        
        # Perform cleanup
        cleanup_result = await memory_manager.cleanup_memories(
            user_id=user_id,
            expired_only=expired_only,
            older_than_days=older_than_days
        )
        
        return {
            "cleanup_result": cleanup_result,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cleaning up memories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/consolidate")
async def consolidate_memories(
    similarity_threshold: float = Query(default=0.8, description="Similarity threshold for consolidation"),
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Consolidate similar memory entries."""
    try:
        # Check if user has permission to consolidate memories
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to consolidate memories"
            )
        
        memory_manager = await get_memory_manager(jarvis)
        
        # Perform consolidation
        consolidation_result = await memory_manager.consolidate_memories(
            user_id=user_id,
            similarity_threshold=similarity_threshold
        )
        
        return {
            "consolidation_result": consolidation_result,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error consolidating memories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


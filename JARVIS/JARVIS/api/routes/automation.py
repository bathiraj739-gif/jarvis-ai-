"""FastAPI routes for managing JARVIS automations.

Provides REST endpoints for scheduler management,
job creation, monitoring, and automation control.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from pathlib import Path
import sys

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Add JARVIS root to path
jarvis_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(jarvis_root))

from brain import BrainOrchestrator
from automation.scheduler import AutomationScheduler
from security.security_integration import get_security_manager, SecurityManager
from api.server import get_jarvis_instance

logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Pydantic models
class JobDefinition(BaseModel):
    """Model for job definitions."""
    name: str = Field(..., description="Job name")
    description: Optional[str] = Field(default=None, description="Job description")
    trigger_type: str = Field(..., description="Trigger type (cron, interval, date, event)")
    trigger_config: Dict[str, Any] = Field(..., description="Trigger configuration")
    action_type: str = Field(..., description="Action type (command, script, webhook, plugin)")
    action_config: Dict[str, Any] = Field(..., description="Action configuration")
    enabled: Optional[bool] = Field(default=True, description="Whether job is enabled")
    max_instances: Optional[int] = Field(default=1, description="Maximum concurrent instances")
    coalesce: Optional[bool] = Field(default=True, description="Coalesce overlapping runs")
    tags: Optional[List[str]] = Field(default=None, description="Job tags")


class JobUpdate(BaseModel):
    """Model for job updates."""
    name: Optional[str] = Field(default=None, description="Updated job name")
    description: Optional[str] = Field(default=None, description="Updated job description")
    trigger_config: Optional[Dict[str, Any]] = Field(default=None, description="Updated trigger config")
    action_config: Optional[Dict[str, Any]] = Field(default=None, description="Updated action config")
    enabled: Optional[bool] = Field(default=None, description="Updated enabled status")
    max_instances: Optional[int] = Field(default=None, description="Updated max instances")
    coalesce: Optional[bool] = Field(default=None, description="Updated coalesce setting")
    tags: Optional[List[str]] = Field(default=None, description="Updated tags")


class JobResponse(BaseModel):
    """Response model for job operations."""
    success: bool
    job_id: Optional[str] = None
    message: str
    timestamp: str


# Security dependency
async def get_security_manager_instance() -> SecurityManager:
    """Get security manager instance."""
    return get_security_manager()


# Scheduler management helpers
async def get_scheduler(jarvis: BrainOrchestrator) -> AutomationScheduler:
    """Get scheduler from JARVIS instance."""
    try:
        return await jarvis.get_scheduler()
    except Exception as e:
        logger.error(f"Error getting scheduler: {e}")
        raise HTTPException(status_code=500, detail="Scheduler not available")


# API Endpoints
@router.post("/jobs", response_model=JobResponse)
async def create_job(
    job: JobDefinition,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Create a new scheduled job."""
    try:
        # Check if user has permission to create jobs
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to create jobs"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        # Create job
        job_id = await scheduler.create_job(
            name=job.name,
            description=job.description,
            trigger_type=job.trigger_type,
            trigger_config=job.trigger_config,
            action_type=job.action_type,
            action_config=job.action_config,
            user_id=user_id,
            enabled=job.enabled,
            max_instances=job.max_instances,
            coalesce=job.coalesce,
            tags=job.tags or []
        )
        
        return JobResponse(
            success=True,
            job_id=job_id,
            message="Job created successfully",
            timestamp=datetime.now().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs/{job_id}")
async def get_job(
    job_id: str,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get a specific job."""
    try:
        scheduler = await get_scheduler(jarvis)
        
        # Get job
        job = await scheduler.get_job(job_id, user_id)
        
        if not job:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )
        
        return {
            "job": job,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/jobs/{job_id}", response_model=JobResponse)
async def update_job(
    job_id: str,
    update: JobUpdate,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Update an existing job."""
    try:
        # Check if user has permission to update jobs
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to update jobs"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        # Check if job exists
        existing = await scheduler.get_job(job_id, user_id)
        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )
        
        # Update job
        success = await scheduler.update_job(
            job_id=job_id,
            user_id=user_id,
            name=update.name,
            description=update.description,
            trigger_config=update.trigger_config,
            action_config=update.action_config,
            enabled=update.enabled,
            max_instances=update.max_instances,
            coalesce=update.coalesce,
            tags=update.tags
        )
        
        if success:
            return JobResponse(
                success=True,
                job_id=job_id,
                message="Job updated successfully",
                timestamp=datetime.now().isoformat()
            )
        else:
            return JobResponse(
                success=False,
                message="Failed to update job",
                timestamp=datetime.now().isoformat()
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/jobs/{job_id}", response_model=JobResponse)
async def delete_job(
    job_id: str,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Delete a job."""
    try:
        # Check if user has permission to delete jobs
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to delete jobs"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        # Check if job exists
        existing = await scheduler.get_job(job_id, user_id)
        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )
        
        # Delete job
        success = await scheduler.delete_job(job_id, user_id)
        
        if success:
            return JobResponse(
                success=True,
                job_id=job_id,
                message="Job deleted successfully",
                timestamp=datetime.now().isoformat()
            )
        else:
            return JobResponse(
                success=False,
                message="Failed to delete job",
                timestamp=datetime.now().isoformat()
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs")
async def list_jobs(
    enabled_only: bool = Query(default=False, description="Filter enabled jobs only"),
    tags: Optional[List[str]] = Query(default=None, description="Filter by tags"),
    limit: int = Query(default=50, description="Maximum results"),
    offset: int = Query(default=0, description="Results offset"),
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """List jobs with optional filtering."""
    try:
        scheduler = await get_scheduler(jarvis)
        
        # List jobs
        jobs = await scheduler.list_jobs(
            user_id=user_id,
            enabled_only=enabled_only,
            tags=tags,
            limit=limit,
            offset=offset
        )
        
        return {
            "jobs": jobs,
            "total_count": len(jobs),
            "enabled_only": enabled_only,
            "tags": tags,
            "limit": limit,
            "offset": offset,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error listing jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/jobs/{job_id}/start", response_model=JobResponse)
async def start_job(
    job_id: str,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Start a job."""
    try:
        # Check if user has permission to start jobs
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to start jobs"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        # Check if job exists
        existing = await scheduler.get_job(job_id, user_id)
        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )
        
        # Start job
        success = await scheduler.start_job(job_id, user_id)
        
        if success:
            return JobResponse(
                success=True,
                job_id=job_id,
                message="Job started successfully",
                timestamp=datetime.now().isoformat()
            )
        else:
            return JobResponse(
                success=False,
                message="Failed to start job",
                timestamp=datetime.now().isoformat()
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/jobs/{job_id}/stop", response_model=JobResponse)
async def stop_job(
    job_id: str,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Stop a job."""
    try:
        # Check if user has permission to stop jobs
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to stop jobs"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        # Check if job exists
        existing = await scheduler.get_job(job_id, user_id)
        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )
        
        # Stop job
        success = await scheduler.stop_job(job_id, user_id)
        
        if success:
            return JobResponse(
                success=True,
                job_id=job_id,
                message="Job stopped successfully",
                timestamp=datetime.now().isoformat()
            )
        else:
            return JobResponse(
                success=False,
                message="Failed to stop job",
                timestamp=datetime.now().isoformat()
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error stopping job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/jobs/{job_id}/run", response_model=JobResponse)
async def run_job_now(
    job_id: str,
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Run a job immediately."""
    try:
        # Check if user has permission to run jobs
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to run jobs"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        # Check if job exists
        existing = await scheduler.get_job(job_id, user_id)
        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )
        
        # Run job
        success = await scheduler.run_job_now(job_id, user_id)
        
        if success:
            return JobResponse(
                success=True,
                job_id=job_id,
                message="Job executed successfully",
                timestamp=datetime.now().isoformat()
            )
        else:
            return JobResponse(
                success=False,
                message="Failed to execute job",
                timestamp=datetime.now().isoformat()
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs/{job_id}/history")
async def get_job_history(
    job_id: str,
    limit: int = Query(default=20, description="Maximum results"),
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get job execution history."""
    try:
        scheduler = await get_scheduler(jarvis)
        
        # Check if job exists
        existing = await scheduler.get_job(job_id, user_id)
        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Job not found"
            )
        
        # Get history
        history = await scheduler.get_job_history(job_id, user_id, limit)
        
        return {
            "history": history,
            "total_count": len(history),
            "job_id": job_id,
            "limit": limit,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_scheduler_status(
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get scheduler status."""
    try:
        scheduler = await get_scheduler(jarvis)
        
        # Get status
        status = await scheduler.get_status()
        
        return {
            "status": status,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting scheduler status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/running")
async def get_running_jobs(
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get currently running jobs."""
    try:
        scheduler = await get_scheduler(jarvis)
        
        # Get running jobs
        running_jobs = await scheduler.get_running_jobs(user_id)
        
        return {
            "running_jobs": running_jobs,
            "total_count": len(running_jobs),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting running jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/next-runs")
async def get_next_runs(
    limit: int = Query(default=10, description="Maximum results"),
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get upcoming job runs."""
    try:
        scheduler = await get_scheduler(jarvis)
        
        # Get next runs
        next_runs = await scheduler.get_next_runs(user_id, limit)
        
        return {
            "next_runs": next_runs,
            "total_count": len(next_runs),
            "limit": limit,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting next runs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics")
async def get_scheduler_statistics(
    user_id: Optional[str] = None,
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Get scheduler statistics."""
    try:
        scheduler = await get_scheduler(jarvis)
        
        # Get statistics
        stats = await scheduler.get_statistics(user_id)
        
        return {
            "statistics": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting scheduler statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/pause", response_model=JobResponse)
async def pause_scheduler(
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Pause the scheduler."""
    try:
        # Check if user has permission to pause scheduler
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to pause scheduler"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        # Pause scheduler
        success = await scheduler.pause_scheduler()
        
        if success:
            return JobResponse(
                success=True,
                message="Scheduler paused successfully",
                timestamp=datetime.now().isoformat()
            )
        else:
            return JobResponse(
                success=False,
                message="Failed to pause scheduler",
                timestamp=datetime.now().isoformat()
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error pausing scheduler: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/resume", response_model=JobResponse)
async def resume_scheduler(
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Resume the scheduler."""
    try:
        # Check if user has permission to resume scheduler
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to resume scheduler"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        # Resume scheduler
        success = await scheduler.resume_scheduler()
        
        if success:
            return JobResponse(
                success=True,
                message="Scheduler resumed successfully",
                timestamp=datetime.now().isoformat()
            )
        else:
            return JobResponse(
                success=False,
                message="Failed to resume scheduler",
                timestamp=datetime.now().isoformat()
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resuming scheduler: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/import")
async def import_jobs(
    jobs: List[JobDefinition],
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Import multiple jobs."""
    try:
        # Check if user has permission to import jobs
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to import jobs"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        results = []
        success_count = 0
        
        for job in jobs:
            try:
                job_id = await scheduler.create_job(
                    name=job.name,
                    description=job.description,
                    trigger_type=job.trigger_type,
                    trigger_config=job.trigger_config,
                    action_type=job.action_type,
                    action_config=job.action_config,
                    user_id=user_id,
                    enabled=job.enabled,
                    max_instances=job.max_instances,
                    coalesce=job.coalesce,
                    tags=job.tags or []
                )
                results.append({
                    "success": True,
                    "job_id": job_id,
                    "name": job.name
                })
                success_count += 1
            except Exception as e:
                results.append({
                    "success": False,
                    "error": str(e),
                    "name": job.name
                })
        
        return {
            "results": results,
            "total_imported": len(jobs),
            "successful_imports": success_count,
            "failed_imports": len(jobs) - success_count,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error importing jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export")
async def export_jobs(
    enabled_only: bool = Query(default=False, description="Export enabled jobs only"),
    tags: Optional[List[str]] = Query(default=None, description="Filter by tags"),
    user_id: Optional[str] = None,
    security: SecurityManager = Depends(get_security_manager_instance),
    jarvis: BrainOrchestrator = Depends(get_jarvis_instance)
):
    """Export jobs."""
    try:
        # Check if user has permission to export jobs
        if not security.is_authenticated():
            raise HTTPException(
                status_code=403,
                detail="Authentication required to export jobs"
            )
        
        scheduler = await get_scheduler(jarvis)
        
        # Get jobs to export
        jobs = await scheduler.list_jobs(
            user_id=user_id,
            enabled_only=enabled_only,
            tags=tags,
            limit=10000  # Large limit for export
        )
        
        return {
            "jobs": jobs,
            "export_info": {
                "total_count": len(jobs),
                "enabled_only": enabled_only,
                "tags": tags,
                "exported_at": datetime.now().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


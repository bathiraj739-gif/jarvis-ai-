"""Advanced automation scheduler for JARVIS using APScheduler.

Features:
- Scheduled job management with persistence
- Voice command integration for recurring tasks
- Conditional automations (battery, weather, etc.)
- Job monitoring and alerting
"""

import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import threading
import time

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ThreadPoolExecutor
import psutil
import requests


class JobType(Enum):
    SCHEDULED = "scheduled"
    RECURRING = "recurring"
    CONDITIONAL = "conditional"
    VOICE_TRIGGERED = "voice_triggered"


class JobStatus(Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class TriggerType(Enum):
    CRON = "cron"
    INTERVAL = "interval"
    DATE = "date"
    CONDITION = "condition"


@dataclass
class JobDefinition:
    id: str
    name: str
    description: str
    job_type: JobType
    trigger_type: TriggerType
    trigger_config: Dict[str, Any]
    action: str
    parameters: Dict[str, Any]
    status: JobStatus
    created_at: datetime
    updated_at: datetime
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    run_count: int = 0
    max_runs: Optional[int] = None
    enabled: bool = True


@dataclass
class Condition:
    type: str
    operator: str
    value: Any
    threshold: Any


class ConditionalAutomations:
    """Handles conditional automations like battery monitoring, weather alerts, etc."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.conditions = {}
        self.callbacks = {}
    
    def check_battery_low(self, threshold: float = 20.0) -> bool:
        """Check if battery is below threshold."""
        try:
            battery = psutil.sensors_battery()
            if battery:
                percent = battery.percent
                self.logger.debug(f"Battery level: {percent}%")
                return percent < threshold
        except Exception as e:
            self.logger.error(f"Error checking battery: {e}")
        return False
    
    def check_rain_alert(self, location: str = "current") -> bool:
        """Check for rain conditions (requires weather API)."""
        try:
            # This would integrate with a weather API
            # For now, return False as placeholder
            self.logger.debug(f"Checking rain conditions for {location}")
            return False
        except Exception as e:
            self.logger.error(f"Error checking weather: {e}")
        return False
    
    def check_system_memory(self, threshold: float = 80.0) -> bool:
        """Check if system memory usage is above threshold."""
        try:
            memory = psutil.virtual_memory()
            percent = memory.percent
            self.logger.debug(f"Memory usage: {percent}%")
            return percent > threshold
        except Exception as e:
            self.logger.error(f"Error checking memory: {e}")
        return False
    
    def check_cpu_usage(self, threshold: float = 80.0) -> bool:
        """Check if CPU usage is above threshold."""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            self.logger.debug(f"CPU usage: {cpu_percent}%")
            return cpu_percent > threshold
        except Exception as e:
            self.logger.error(f"Error checking CPU: {e}")
        return False


class VoiceCommandIntegration:
    """Integration layer for voice command triggered automations."""
    
    def __init__(self, scheduler):
        self.scheduler = scheduler
        self.logger = logging.getLogger(__name__)
        self.voice_patterns = {
            "schedule": ["schedule", "set reminder", "create task"],
            "recurring": ["every day", "weekly", "monthly", "repeat"],
            "cancel": ["cancel", "stop", "delete"],
            "list": ["show tasks", "list jobs", "what's scheduled"]
        }
    
    def parse_voice_command(self, command: str) -> Dict[str, Any]:
        """Parse voice command and extract scheduling information."""
        command_lower = command.lower()
        
        result = {
            "action": None,
            "job_type": None,
            "time": None,
            "recurrence": None,
            "task": None,
            "parameters": {}
        }
        
        # Detect action type
        if any(pattern in command_lower for pattern in self.voice_patterns["schedule"]):
            result["action"] = "schedule"
        elif any(pattern in command_lower for pattern in self.voice_patterns["cancel"]):
            result["action"] = "cancel"
        elif any(pattern in command_lower for pattern in self.voice_patterns["list"]):
            result["action"] = "list"
        
        # Detect recurrence
        if any(pattern in command_lower for pattern in self.voice_patterns["recurring"]):
            result["job_type"] = "recurring"
            if "every day" in command_lower or "daily" in command_lower:
                result["recurrence"] = "daily"
            elif "weekly" in command_lower:
                result["recurrence"] = "weekly"
            elif "monthly" in command_lower:
                result["recurrence"] = "monthly"
        
        # Extract time information
        time_patterns = {
            "morning": "08:00",
            "afternoon": "14:00",
            "evening": "18:00",
            "night": "22:00"
        }
        
        for pattern, time_val in time_patterns.items():
            if pattern in command_lower:
                result["time"] = time_val
                break
        
        # Extract task description
        words = command.split()
        if result["action"] == "schedule":
            task_start = -1
            for i, word in enumerate(words):
                if word.lower() in ["to", "for", "that"] and i + 1 < len(words):
                    task_start = i + 1
                    break
            
            if task_start != -1:
                result["task"] = " ".join(words[task_start:])
        
        return result
    
    def create_job_from_voice(self, command: str) -> Optional[str]:
        """Create a job from voice command."""
        try:
            parsed = self.parse_voice_command(command)
            
            if parsed["action"] != "schedule" or not parsed["task"]:
                self.logger.warning(f"Cannot create job from command: {command}")
                return None
            
            job_id = f"voice_{int(time.time())}"
            
            if parsed["job_type"] == "recurring":
                trigger_config = {
                    "cron_expression": self._get_cron_from_recurrence(parsed["recurrence"], parsed["time"])
                }
                job_type = JobType.RECURRING
                trigger_type = TriggerType.CRON
            else:
                run_date = parsed["time"] or datetime.now() + timedelta(hours=1)
                if isinstance(run_date, str):
                    # Try to parse time string
                    try:
                        hour, minute = run_date.split(":")
                        today = datetime.now().replace(hour=int(hour), minute=int(minute), second=0, microsecond=0)
                        if today <= datetime.now():
                            today += timedelta(days=1)
                        run_date = today
                    except:
                        run_date = datetime.now() + timedelta(hours=1)
                
                trigger_config = {
                    "run_date": run_date
                }
                job_type = JobType.VOICE_TRIGGERED
                trigger_type = TriggerType.DATE
            
            job_def = JobDefinition(
                id=job_id,
                name=f"Voice: {parsed['task']}",
                description=f"Created from voice command: {command}",
                job_type=job_type,
                trigger_type=trigger_type,
                trigger_config=trigger_config,
                action="voice_task",
                parameters={"task": parsed["task"], "command": command},
                status=JobStatus.ACTIVE,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            self.scheduler.add_job(job_def)
            self.logger.info(f"Created job {job_id} from voice command")
            return job_id
            
        except Exception as e:
            self.logger.error(f"Error creating job from voice command: {e}")
            return None
    
    def _get_cron_from_recurrence(self, recurrence: str, time_str: str = None) -> str:
        """Convert recurrence pattern to cron expression."""
        hour, minute = "08", "00"
        if time_str:
            hour, minute = time_str.split(":")
        
        if recurrence == "daily":
            return f"{minute} {hour} * * *"
        elif recurrence == "weekly":
            return f"{minute} {hour} * * 1"
        elif recurrence == "monthly":
            return f"{minute} {hour} 1 * *"
        else:
            return f"{minute} {hour} * * *"


class AutomationScheduler:
    """Advanced automation scheduler for JARVIS."""
    
    def __init__(self, jobs_file: str = "automation/jobs.json"):
        self.logger = logging.getLogger(__name__)
        self.jobs_file = jobs_file
        self.jobs: Dict[str, JobDefinition] = {}
        self.scheduler = None
        self.conditional_automations = ConditionalAutomations()
        self.voice_integration = VoiceCommandIntegration(self)
        self.action_handlers = {}
        self.running = False
        
    def initialize(self) -> None:
        """Initialize the scheduler."""
        try:
            # Configure APScheduler
            jobstores = {
                'default': MemoryJobStore()
            }
            executors = {
                'default': ThreadPoolExecutor(20)
            }
            job_defaults = {
                'coalesce': False,
                'max_instances': 3
            }
            
            self.scheduler = BackgroundScheduler(
                jobstores=jobstores,
                executors=executors,
                job_defaults=job_defaults,
                timezone='Asia/Kolkata'
            )
            
            # Load existing jobs
            self.load_jobs()
            
            # Register default action handlers
            self._register_default_handlers()
            
            # Start conditional monitoring
            self._start_conditional_monitoring()
            
            self.logger.info("Automation scheduler initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize scheduler: {e}")
            raise
    
    def start(self) -> None:
        """Start the scheduler."""
        if not self.scheduler:
            self.initialize()
        
        try:
            self.scheduler.start()
            self.running = True
            self.logger.info("Automation scheduler started")
        except Exception as e:
            self.logger.error(f"Failed to start scheduler: {e}")
            raise
    
    def stop(self) -> None:
        """Stop the scheduler."""
        try:
            if self.scheduler and self.running:
                self.scheduler.shutdown()
                self.running = False
                self.logger.info("Automation scheduler stopped")
        except Exception as e:
            self.logger.error(f"Error stopping scheduler: {e}")
    
    def add_job(self, job_def: JobDefinition) -> bool:
        """Add a job to the scheduler."""
        try:
            # Store job definition
            self.jobs[job_def.id] = job_def
            
            # Create APScheduler job based on trigger type
            if job_def.trigger_type == TriggerType.CRON:
                trigger = CronTrigger.from_crontab(job_def.trigger_config["cron_expression"])
            elif job_def.trigger_type == TriggerType.INTERVAL:
                config = job_def.trigger_config
                trigger = IntervalTrigger(
                    seconds=config.get("seconds", 0),
                    minutes=config.get("minutes", 0),
                    hours=config.get("hours", 0),
                    days=config.get("days", 0)
                )
            elif job_def.trigger_type == TriggerType.DATE:
                trigger = DateTrigger(run_date=job_def.trigger_config["run_date"])
            else:
                self.logger.warning(f"Unsupported trigger type: {job_def.trigger_type}")
                return False
            
            # Add job to scheduler
            self.scheduler.add_job(
                func=self._execute_job,
                trigger=trigger,
                args=[job_def.id],
                id=job_def.id,
                name=job_def.name,
                max_instances=job_def.trigger_config.get("max_instances", 1),
                replace_existing=True
            )
            
            # Update next run time
            job = self.scheduler.get_job(job_def.id)
            if job and hasattr(job, 'next_run_time'):
                job_def.next_run = job.next_run_time
            
            # Save to file
            self.save_jobs()
            
            self.logger.info(f"Added job {job_def.id}: {job_def.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add job {job_def.id}: {e}")
            return False
    
    def remove_job(self, job_id: str) -> bool:
        """Remove a job from the scheduler."""
        try:
            if job_id in self.jobs:
                del self.jobs[job_id]
            
            if self.scheduler:
                self.scheduler.remove_job(job_id)
            
            self.save_jobs()
            self.logger.info(f"Removed job {job_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to remove job {job_id}: {e}")
            return False
    
    def pause_job(self, job_id: str) -> bool:
        """Pause a job."""
        try:
            if job_id in self.jobs:
                self.jobs[job_id].status = JobStatus.PAUSED
            
            if self.scheduler:
                self.scheduler.pause_job(job_id)
            
            self.save_jobs()
            self.logger.info(f"Paused job {job_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to pause job {job_id}: {e}")
            return False
    
    def resume_job(self, job_id: str) -> bool:
        """Resume a paused job."""
        try:
            if job_id in self.jobs:
                self.jobs[job_id].status = JobStatus.ACTIVE
            
            if self.scheduler:
                self.scheduler.resume_job(job_id)
            
            self.save_jobs()
            self.logger.info(f"Resumed job {job_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to resume job {job_id}: {e}")
            return False
    
    def list_jobs(self) -> List[Dict[str, Any]]:
        """List all jobs with their status."""
        jobs_list = []
        for job_id, job_def in self.jobs.items():
            job_info = {
                "id": job_id,
                "name": job_def.name,
                "description": job_def.description,
                "type": job_def.job_type.value,
                "status": job_def.status.value,
                "created_at": job_def.created_at.isoformat(),
                "last_run": job_def.last_run.isoformat() if job_def.last_run else None,
                "next_run": job_def.next_run.isoformat() if job_def.next_run else None,
                "run_count": job_def.run_count
            }
            jobs_list.append(job_info)
        return jobs_list
    
    def _execute_job(self, job_id: str) -> None:
        """Execute a job."""
        try:
            job_def = self.jobs.get(job_id)
            if not job_def:
                self.logger.error(f"Job {job_id} not found")
                return
            
            self.logger.info(f"Executing job {job_id}: {job_def.name}")
            
            # Update job statistics
            job_def.last_run = datetime.now()
            job_def.run_count += 1
            job_def.updated_at = datetime.now()
            
            # Execute action
            handler = self.action_handlers.get(job_def.action)
            if handler:
                result = handler(job_def.parameters)
                if result:
                    job_def.status = JobStatus.COMPLETED
                else:
                    job_def.status = JobStatus.FAILED
            else:
                self.logger.warning(f"No handler for action: {job_def.action}")
                job_def.status = JobStatus.FAILED
            
            # Check if job should be removed (max runs reached)
            if job_def.max_runs and job_def.run_count >= job_def.max_runs:
                self.remove_job(job_id)
            else:
                # Update next run time
                job = self.scheduler.get_job(job_id)
                if job and hasattr(job, 'next_run_time'):
                    job_def.next_run = job.next_run_time
                
                self.save_jobs()
            
        except Exception as e:
            self.logger.error(f"Error executing job {job_id}: {e}")
            if job_id in self.jobs:
                self.jobs[job_id].status = JobStatus.FAILED
                self.save_jobs()
    
    def _register_default_handlers(self) -> None:
        """Register default action handlers."""
        self.action_handlers.update({
            "voice_task": self._handle_voice_task,
            "system_check": self._handle_system_check,
            "battery_alert": self._handle_battery_alert,
            "weather_alert": self._handle_weather_alert,
            "food_order": self._handle_food_order,
            "cab_booking": self._handle_cab_booking
        })
    
    def _handle_voice_task(self, parameters: Dict[str, Any]) -> bool:
        """Handle voice-triggered task."""
        try:
            task = parameters.get("task")
            if task:
                self.logger.info(f"Executing voice task: {task}")
                # Integration with other JARVIS modules would go here
                return True
        except Exception as e:
            self.logger.error(f"Error handling voice task: {e}")
        return False
    
    def _handle_system_check(self, parameters: Dict[str, Any]) -> bool:
        """Handle system monitoring task."""
        try:
            self.logger.info("Performing system check")
            # System monitoring logic
            return True
        except Exception as e:
            self.logger.error(f"Error in system check: {e}")
        return False
    
    def _handle_battery_alert(self, parameters: Dict[str, Any]) -> bool:
        """Handle battery low alert."""
        try:
            self.logger.warning("Battery level is low")
            # Battery alert logic
            return True
        except Exception as e:
            self.logger.error(f"Error handling battery alert: {e}")
        return False
    
    def _handle_weather_alert(self, parameters: Dict[str, Any]) -> bool:
        """Handle weather alert."""
        try:
            self.logger.info("Weather alert triggered")
            # Weather alert logic
            return True
        except Exception as e:
            self.logger.error(f"Error handling weather alert: {e}")
        return False
    
    def _handle_food_order(self, parameters: Dict[str, Any]) -> bool:
        """Handle automated food ordering."""
        try:
            self.logger.info("Processing food order automation")
            # Integration with food_order.py
            return True
        except Exception as e:
            self.logger.error(f"Error handling food order: {e}")
        return False
    
    def _handle_cab_booking(self, parameters: Dict[str, Any]) -> bool:
        """Handle automated cab booking."""
        try:
            self.logger.info("Processing cab booking automation")
            # Integration with cab_booking.py
            return True
        except Exception as e:
            self.logger.error(f"Error handling cab booking: {e}")
        return False
    
    def _start_conditional_monitoring(self) -> None:
        """Start background thread for conditional automations."""
        def monitor_conditions():
            while self.running:
                try:
                    # Check battery condition
                    if self.conditional_automations.check_battery_low():
                        self._trigger_conditional_job("battery_alert", {"level": "low"})
                    
                    # Check weather condition
                    if self.conditional_automations.check_rain_alert():
                        self._trigger_conditional_job("weather_alert", {"condition": "rain"})
                    
                    # Check system memory
                    if self.conditional_automations.check_system_memory():
                        self._trigger_conditional_job("system_check", {"type": "memory_high"})
                    
                    time.sleep(60)  # Check every minute
                    
                except Exception as e:
                    self.logger.error(f"Error in conditional monitoring: {e}")
                    time.sleep(60)
        
        monitor_thread = threading.Thread(target=monitor_conditions, daemon=True)
        monitor_thread.start()
        self.logger.info("Conditional monitoring started")
    
    def _trigger_conditional_job(self, action: str, parameters: Dict[str, Any]) -> None:
        """Trigger a conditional automation job."""
        try:
            job_id = f"conditional_{action}_{int(time.time())}"
            
            job_def = JobDefinition(
                id=job_id,
                name=f"Conditional: {action}",
                description=f"Triggered by condition: {action}",
                job_type=JobType.CONDITIONAL,
                trigger_type=TriggerType.CONDITION,
                trigger_config={},
                action=action,
                parameters=parameters,
                status=JobStatus.ACTIVE,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            # Execute immediately for conditional jobs
            self._execute_job(job_id)
            
        except Exception as e:
            self.logger.error(f"Error triggering conditional job: {e}")
    
    def save_jobs(self) -> None:
        """Save jobs to JSON file."""
        try:
            jobs_data = []
            for job_id, job_def in self.jobs.items():
                job_dict = asdict(job_def)
                # Convert datetime objects to strings
                job_dict["created_at"] = job_def.created_at.isoformat()
                job_dict["updated_at"] = job_def.updated_at.isoformat()
                job_dict["last_run"] = job_def.last_run.isoformat() if job_def.last_run else None
                job_dict["next_run"] = job_def.next_run.isoformat() if job_def.next_run else None
                
                # Convert enums to strings
                job_dict["job_type"] = job_def.job_type.value
                job_dict["trigger_type"] = job_def.trigger_type.value
                job_dict["status"] = job_def.status.value
                
                jobs_data.append(job_dict)
            
            with open(self.jobs_file, 'w') as f:
                json.dump(jobs_data, f, indent=2)
            
        except Exception as e:
            self.logger.error(f"Error saving jobs: {e}")
    
    def load_jobs(self) -> None:
        """Load jobs from JSON file."""
        try:
            with open(self.jobs_file, 'r') as f:
                jobs_data = json.load(f)
            
            for job_dict in jobs_data:
                # Convert string timestamps back to datetime objects
                job_dict["created_at"] = datetime.fromisoformat(job_dict["created_at"])
                job_dict["updated_at"] = datetime.fromisoformat(job_dict["updated_at"])
                if job_dict.get("last_run"):
                    job_dict["last_run"] = datetime.fromisoformat(job_dict["last_run"])
                if job_dict.get("next_run"):
                    job_dict["next_run"] = datetime.fromisoformat(job_dict["next_run"])
                
                # Convert enums back
                job_dict["job_type"] = JobType(job_dict["job_type"])
                job_dict["trigger_type"] = TriggerType(job_dict["trigger_type"])
                job_dict["status"] = JobStatus(job_dict["status"])
                
                job_def = JobDefinition(**job_dict)
                self.jobs[job_def.id] = job_def
                
                # Re-add to scheduler if it's not a conditional job
                if job_def.job_type != JobType.CONDITIONAL:
                    self.add_job(job_def)
            
            self.logger.info(f"Loaded {len(self.jobs)} jobs from file")
            
        except FileNotFoundError:
            self.logger.info("Jobs file not found, starting with empty scheduler")
        except Exception as e:
            self.logger.error(f"Error loading jobs: {e}")


# Global scheduler instance
scheduler_instance = None


def get_scheduler() -> AutomationScheduler:
    """Get the global scheduler instance."""
    global scheduler_instance
    if scheduler_instance is None:
        scheduler_instance = AutomationScheduler()
    return scheduler_instance


def start_scheduler() -> None:
    """Start the global scheduler."""
    scheduler = get_scheduler()
    scheduler.start()


def stop_scheduler() -> None:
    """Stop the global scheduler."""
    scheduler = get_scheduler()
    scheduler.stop()


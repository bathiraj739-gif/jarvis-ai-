# JARVIS Automation Scheduler - Step 12

## Overview

The automation scheduler provides advanced task scheduling and automation capabilities for JARVIS AI assistant using APScheduler.

## Features Implemented

### ✅ Core Scheduler Features
- **APScheduler Integration**: Full-featured scheduling with BackgroundScheduler
- **Multiple Trigger Types**: Cron, Interval, Date, and Conditional triggers
- **Job Persistence**: JSON-based job storage and recovery
- **Job Management**: Create, pause, resume, remove, and list jobs
- **Error Handling**: Comprehensive error handling and logging

### ✅ Voice Command Integration
- **Natural Language Parsing**: Extract scheduling information from voice commands
- **Pattern Recognition**: Identify schedule, recurring, cancel, and list commands
- **Time Extraction**: Parse time expressions (morning, afternoon, evening, night)
- **Recurrence Detection**: Handle daily, weekly, monthly patterns
- **Automatic Job Creation**: Convert voice commands to scheduled jobs

### ✅ Conditional Automations
- **Battery Monitoring**: Alert when battery level drops below threshold
- **System Memory Monitoring**: Monitor memory usage and alert when high
- **CPU Usage Monitoring**: Track CPU utilization and alert on high usage
- **Weather Alerts**: Framework for weather-based automations (rain, temperature)
- **Real-time Monitoring**: Background thread for continuous condition checking

### ✅ Job Types
- **Scheduled**: One-time tasks with specific execution time
- **Recurring**: Tasks that repeat on schedules (daily, weekly, monthly)
- **Conditional**: Tasks triggered by system conditions
- **Voice-Triggered**: Tasks created from voice commands

## File Structure

```
automation/
├── scheduler.py           # Main scheduler implementation
├── jobs.json            # Sample job definitions
├── test_scheduler.py    # Comprehensive test suite
├── integration_example.py # Integration demo with JARVIS
└── README.md           # This documentation
```

## Usage Examples

### Basic Scheduler Usage
```python
from scheduler import AutomationScheduler, JobDefinition, JobType, TriggerType, JobStatus

# Initialize scheduler
scheduler = AutomationScheduler()
scheduler.initialize()
scheduler.start()

# Create a daily job
job = JobDefinition(
    id="daily_reminder",
    name="Daily Reminder",
    description="Daily morning reminder",
    job_type=JobType.RECURRING,
    trigger_type=TriggerType.CRON,
    trigger_config={"cron_expression": "0 8 * * *"},  # 8 AM daily
    action="voice_task",
    parameters={"task": "Good morning! Time to start your day."},
    status=JobStatus.ACTIVE,
    created_at=datetime.now(),
    updated_at=datetime.now()
)

scheduler.add_job(job)
```

### Voice Command Integration
```python
# Process voice commands
command = "Schedule to send email every morning"
job_id = scheduler.voice_integration.create_job_from_voice(command)

# Check automation status
jobs = scheduler.list_jobs()
```

### Conditional Automations
```python
# Monitor battery level
if scheduler.conditional_automations.check_battery_low(20.0):
    # Trigger battery alert automation
    scheduler._trigger_conditional_job("battery_alert", {"level": "low"})

# Monitor system resources
memory_high = scheduler.conditional_automations.check_system_memory(80.0)
cpu_high = scheduler.conditional_automations.check_cpu_usage(80.0)
```

## Job Configuration

### Cron Expressions
```
0 8 * * *    # Daily at 8:00 AM
0 13 * * 1-5 # Weekdays at 1:00 PM
0 2 * * 0    # Weekly on Sunday at 2:00 AM
0 0 1 * *    # Monthly on 1st at midnight
```

### Job Definition Structure
```json
{
  "id": "unique_job_id",
  "name": "Human-readable name",
  "description": "Job description",
  "job_type": "recurring|scheduled|conditional|voice_triggered",
  "trigger_type": "cron|interval|date|condition",
  "trigger_config": {
    "cron_expression": "0 8 * * *"
  },
  "action": "voice_task|system_check|battery_alert|weather_alert",
  "parameters": {
    "task": "Task description",
    "type": "automation_type"
  },
  "status": "active|paused|completed|failed",
  "created_at": "2024-01-01T08:00:00",
  "updated_at": "2024-01-01T08:00:00",
  "last_run": null,
  "next_run": "2024-01-02T08:00:00",
  "run_count": 0,
  "max_runs": null,
  "enabled": true
}
```

## Voice Command Patterns

### Scheduling Commands
- "Schedule to send email every morning"
- "Set reminder to call mom weekly"
- "Create task to backup files daily"
- "Automate system check every Sunday"

### Time Patterns
- "morning" → 08:00
- "afternoon" → 14:00
- "evening" → 18:00
- "night" → 22:00

### Recurrence Patterns
- "every day" / "daily" → Daily recurrence
- "weekly" → Weekly recurrence
- "monthly" → Monthly recurrence

## Conditional Monitoring

The system continuously monitors:
- **Battery Level**: Alerts when below threshold (default 20%)
- **Memory Usage**: Alerts when above threshold (default 80%)
- **CPU Usage**: Alerts when above threshold (default 80%)
- **Weather Conditions**: Framework for weather-based triggers

## Integration with JARVIS

### Main System Integration
```python
# In main.py
from automation.scheduler import start_scheduler, get_scheduler

# Start scheduler during JARVIS initialization
start_scheduler()

# Get scheduler instance for voice command processing
scheduler = get_scheduler()
job_id = scheduler.voice_integration.create_job_from_voice(voice_command)
```

### Voice Module Integration
```python
# In voice processing pipeline
if is_automation_command(transcript):
    job_id = scheduler.voice_integration.create_job_from_voice(transcript)
    response = f"Automation created with ID: {job_id}"
```

## Testing

Run the comprehensive test suite:
```bash
cd automation
python test_scheduler.py
```

Run the integration demo:
```bash
cd automation
python integration_example.py
```

## Configuration

### Environment Variables
- `JOBS_FILE`: Path to jobs JSON file (default: "automation/jobs.json")
- `TIMEZONE`: Scheduler timezone (default: "Asia/Kolkata")

### Thresholds
- Battery threshold: 20.0%
- Memory threshold: 80.0%
- CPU threshold: 80.0%

## Error Handling

The scheduler includes comprehensive error handling:
- Job creation failures
- Execution errors
- Persistence issues
- Voice command parsing errors
- Conditional monitoring errors

All errors are logged with appropriate levels for debugging.

## Performance Considerations

- **Memory Store**: Uses MemoryJobStore for simplicity (can be upgraded to SQLAlchemy)
- **Thread Pool**: 20 thread executor for parallel job execution
- **Monitoring Interval**: Conditional checks every 60 seconds
- **Max Instances**: 3 concurrent instances per job by default

## Future Enhancements

- **Database Persistence**: Upgrade to SQLite/PostgreSQL for job storage
- **Web Interface**: Dashboard for job management
- **API Endpoints**: REST API for external integrations
- **Advanced Conditions**: More sophisticated conditional logic
- **Weather Integration**: Real weather API integration
- **Mobile Notifications**: Push notifications for job execution
- **Job Dependencies**: Support for job dependencies and workflows

## Dependencies

- `apscheduler`: Core scheduling functionality
- `psutil`: System monitoring (battery, memory, CPU)
- `requests`: HTTP requests for weather APIs
- `sqlalchemy`: Optional database job store (not required for basic functionality)

## Troubleshooting

### Common Issues

1. **Missing Dependencies**: Install required packages with `pip install apscheduler psutil`
2. **Timezone Issues**: Ensure system timezone matches scheduler timezone
3. **Permission Errors**: Check file permissions for jobs.json
4. **Memory Issues**: Monitor memory usage with many concurrent jobs

### Debug Mode

Enable debug logging:
```python
logging.basicConfig(level=logging.DEBUG)
```

This completes Step 12 - Automation Scheduler implementation for JARVIS AI assistant.

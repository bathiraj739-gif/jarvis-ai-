"""
Integration example for JARVIS automation scheduler.

This script demonstrates how to integrate the automation scheduler
with the main JARVIS system for voice commands and task automation.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from scheduler import get_scheduler, start_scheduler, stop_scheduler


class JARVISAutomationIntegration:
    """Integration layer for JARVIS automation scheduler."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.scheduler = get_scheduler()
        self.running = False
    
    def initialize(self):
        """Initialize the automation system."""
        try:
            self.scheduler.initialize()
            self.logger.info("JARVIS automation system initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize automation system: {e}")
            raise
    
    def start(self):
        """Start the automation system."""
        try:
            self.scheduler.start()
            self.running = True
            self.logger.info("JARVIS automation system started")
        except Exception as e:
            self.logger.error(f"Failed to start automation system: {e}")
            raise
    
    def stop(self):
        """Stop the automation system."""
        try:
            self.scheduler.stop()
            self.running = False
            self.logger.info("JARVIS automation system stopped")
        except Exception as e:
            self.logger.error(f"Failed to stop automation system: {e}")
    
    def process_voice_command(self, command: str) -> str:
        """Process voice command and create automation if needed."""
        try:
            # Check if command is automation-related
            automation_keywords = [
                "schedule", "reminder", "every", "daily", "weekly", "monthly",
                "repeat", "automate", "set", "create", "task", "job"
            ]
            
            command_lower = command.lower()
            if any(keyword in command_lower for keyword in automation_keywords):
                # Use voice integration to create job
                job_id = self.scheduler.voice_integration.create_job_from_voice(command)
                
                if job_id:
                    return f"✅ Automation created successfully. Job ID: {job_id}"
                else:
                    return "❌ Failed to create automation from command"
            else:
                return "ℹ️ Command not recognized as automation task"
        
        except Exception as e:
            self.logger.error(f"Error processing voice command: {e}")
            return f"❌ Error processing command: {e}"
    
    def get_automations_status(self) -> str:
        """Get status of all automations."""
        try:
            jobs = self.scheduler.list_jobs()
            
            if not jobs:
                return "📋 No active automations"
            
            status_lines = ["📋 Active Automations:"]
            
            for job in jobs:
                status_emoji = "✅" if job["status"] == "active" else "⏸️"
                next_run = job["next_run"][:19] if job["next_run"] else "Not scheduled"
                
                status_lines.append(
                    f"{status_emoji} {job['name']} (ID: {job['id'][:8]}...)"
                    f"\n   📅 Next run: {next_run}"
                    f"\n   🔄 Runs: {job['run_count']}"
                )
            
            return "\n".join(status_lines)
        
        except Exception as e:
            self.logger.error(f"Error getting automation status: {e}")
            return f"❌ Error getting status: {e}"
    
    def create_quick_automation(self, task: str, schedule: str = None) -> str:
        """Create a quick automation with simple parameters."""
        try:
            from scheduler import JobDefinition, JobType, TriggerType, JobStatus
            
            job_id = f"quick_{int(datetime.now().timestamp())}"
            
            if schedule and "daily" in schedule.lower():
                # Daily recurring task
                trigger_config = {"cron_expression": "0 9 * * *"}  # 9 AM daily
                job_type = JobType.RECURRING
                trigger_type = TriggerType.CRON
                description = f"Daily task: {task}"
            else:
                # One-time task in 1 hour
                trigger_config = {"run_date": datetime.now() + timedelta(hours=1)}
                job_type = JobType.SCHEDULED
                trigger_type = TriggerType.DATE
                description = f"One-time task: {task}"
            
            job_def = JobDefinition(
                id=job_id,
                name=f"Quick: {task}",
                description=description,
                job_type=job_type,
                trigger_type=trigger_type,
                trigger_config=trigger_config,
                action="voice_task",
                parameters={"task": task, "type": "quick_automation"},
                status=JobStatus.ACTIVE,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            success = self.scheduler.add_job(job_def)
            
            if success:
                return f"✅ Quick automation created: {task}"
            else:
                return "❌ Failed to create quick automation"
        
        except Exception as e:
            self.logger.error(f"Error creating quick automation: {e}")
            return f"❌ Error: {e}"
    
    def setup_default_automations(self):
        """Set up default JARVIS automations."""
        try:
            from scheduler import JobDefinition, JobType, TriggerType, JobStatus
            
            default_jobs = [
                {
                    "id": "morning_briefing",
                    "name": "Morning Briefing",
                    "description": "Daily morning briefing with weather and schedule",
                    "cron": "0 8 * * *",  # 8 AM daily
                    "task": "Good morning! Here's your daily briefing."
                },
                {
                    "id": "lunch_reminder",
                    "name": "Lunch Reminder",
                    "description": "Daily lunch time reminder",
                    "cron": "0 13 * * *",  # 1 PM daily
                    "task": "It's lunch time! Don't forget to take a break."
                },
                {
                    "id": "evening_wrapup",
                    "name": "Evening Wrap-up",
                    "description": "Evening work wrap-up reminder",
                    "cron": "0 18 * * *",  # 6 PM daily
                    "task": "Time to wrap up your work day."
                }
            ]
            
            created_count = 0
            
            for job_config in default_jobs:
                # Check if job already exists
                if job_config["id"] not in self.scheduler.jobs:
                    job_def = JobDefinition(
                        id=job_config["id"],
                        name=job_config["name"],
                        description=job_config["description"],
                        job_type=JobType.RECURRING,
                        trigger_type=TriggerType.CRON,
                        trigger_config={"cron_expression": job_config["cron"]},
                        action="voice_task",
                        parameters={"task": job_config["task"], "type": "default_automation"},
                        status=JobStatus.ACTIVE,
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )
                    
                    if self.scheduler.add_job(job_def):
                        created_count += 1
                        self.logger.info(f"Created default automation: {job_config['name']}")
            
            return f"✅ Set up {created_count} default automations"
        
        except Exception as e:
            self.logger.error(f"Error setting up default automations: {e}")
            return f"❌ Error: {e}"


def demo_integration():
    """Demonstrate the integration functionality."""
    logging.basicConfig(level=logging.INFO)
    
    print("=== JARVIS Automation Integration Demo ===\n")
    
    # Initialize integration
    integration = JARVISAutomationIntegration()
    
    try:
        print("1. Initializing automation system...")
        integration.initialize()
        print("✅ Automation system initialized\n")
        
        print("2. Starting automation system...")
        integration.start()
        print("✅ Automation system started\n")
        
        print("3. Setting up default automations...")
        result = integration.setup_default_automations()
        print(f"{result}\n")
        
        print("4. Processing voice commands...")
        commands = [
            "Schedule to send daily report every morning",
            "Set reminder to take medicine daily at night",
            "Create task to water plants weekly",
            "Automate backup system every Sunday"
        ]
        
        for command in commands:
            print(f"🗣️  Command: {command}")
            result = integration.process_voice_command(command)
            print(f"🤖 Response: {result}\n")
        
        print("5. Creating quick automation...")
        result = integration.create_quick_automation("Check email notifications", "daily")
        print(f"{result}\n")
        
        print("6. Getting automation status...")
        status = integration.get_automations_status()
        print(f"{status}\n")
        
        print("7. System is now running with automations...")
        print("📊 Monitoring system conditions (battery, memory, CPU)")
        print("⏰ Scheduled tasks will execute automatically")
        print("🎤 Voice commands can create new automations")
        
        # Keep running for a bit to show it's working
        import time
        print("\n⏳ System will run for 10 seconds...")
        time.sleep(10)
        
    except KeyboardInterrupt:
        print("\n🛑 Interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        print("\n8. Stopping automation system...")
        integration.stop()
        print("✅ Automation system stopped")
        print("\n🎉 Demo completed!")


if __name__ == "__main__":
    demo_integration()

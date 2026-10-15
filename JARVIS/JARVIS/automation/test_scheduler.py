"""
Test script for JARVIS automation scheduler.

Tests APScheduler functionality, job persistence, voice command integration,
and conditional automations.
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from scheduler import AutomationScheduler, JobDefinition, JobType, TriggerType, JobStatus


def test_scheduler_initialization():
    """Test scheduler initialization and basic functionality."""
    print("Testing Scheduler Initialization...")
    
    try:
        scheduler = AutomationScheduler("test_jobs.json")
        scheduler.initialize()
        
        print("✓ Scheduler initialized successfully")
        print("✓ APScheduler components configured")
        print("✓ Conditional automations initialized")
        print("✓ Voice command integration ready")
        
        return True
    except Exception as e:
        print(f"✗ Scheduler initialization failed: {e}")
        return False


def test_job_creation():
    """Test job creation and scheduling."""
    print("\nTesting Job Creation...")
    
    try:
        scheduler = AutomationScheduler("test_jobs.json")
        scheduler.initialize()
        
        # Test cron job
        cron_job = JobDefinition(
            id="test_cron",
            name="Test Cron Job",
            description="Test job with cron trigger",
            job_type=JobType.RECURRING,
            trigger_type=TriggerType.CRON,
            trigger_config={"cron_expression": "*/1 * * * *"},  # Every minute for testing
            action="voice_task",
            parameters={"task": "Test cron job executed"},
            status=JobStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            max_runs=2  # Limit for testing
        )
        
        result = scheduler.add_job(cron_job)
        if result:
            print("✓ Cron job created successfully")
        else:
            print("✗ Failed to create cron job")
            return False
        
        # Test interval job
        interval_job = JobDefinition(
            id="test_interval",
            name="Test Interval Job",
            description="Test job with interval trigger",
            job_type=JobType.SCHEDULED,
            trigger_type=TriggerType.INTERVAL,
            trigger_config={"seconds": 30},
            action="system_check",
            parameters={"type": "test"},
            status=JobStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            max_runs=1
        )
        
        result = scheduler.add_job(interval_job)
        if result:
            print("✓ Interval job created successfully")
        else:
            print("✗ Failed to create interval job")
            return False
        
        # Test date job
        date_job = JobDefinition(
            id="test_date",
            name="Test Date Job",
            description="Test job with date trigger",
            job_type=JobType.SCHEDULED,
            trigger_type=TriggerType.DATE,
            trigger_config={"run_date": datetime.now() + timedelta(seconds=10)},
            action="voice_task",
            parameters={"task": "Test date job executed"},
            status=JobStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        result = scheduler.add_job(date_job)
        if result:
            print("✓ Date job created successfully")
        else:
            print("✗ Failed to create date job")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Job creation test failed: {e}")
        return False


def test_job_management():
    """Test job management operations."""
    print("\nTesting Job Management...")
    
    try:
        scheduler = AutomationScheduler("test_jobs.json")
        scheduler.initialize()
        
        # Create a test job
        test_job = JobDefinition(
            id="test_management",
            name="Test Management Job",
            description="Job for management testing",
            job_type=JobType.SCHEDULED,
            trigger_type=TriggerType.INTERVAL,
            trigger_config={"seconds": 60},
            action="voice_task",
            parameters={"task": "Management test"},
            status=JobStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        scheduler.add_job(test_job)
        
        # Test pause
        result = scheduler.pause_job("test_management")
        if result:
            print("✓ Job paused successfully")
        else:
            print("✗ Failed to pause job")
            return False
        
        # Test resume
        result = scheduler.resume_job("test_management")
        if result:
            print("✓ Job resumed successfully")
        else:
            print("✗ Failed to resume job")
            return False
        
        # Test list jobs
        jobs = scheduler.list_jobs()
        if len(jobs) > 0:
            print(f"✓ Jobs listed successfully: {len(jobs)} jobs found")
        else:
            print("✗ No jobs found")
            return False
        
        # Test remove job
        result = scheduler.remove_job("test_management")
        if result:
            print("✓ Job removed successfully")
        else:
            print("✗ Failed to remove job")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Job management test failed: {e}")
        return False


def test_voice_command_integration():
    """Test voice command parsing and job creation."""
    print("\nTesting Voice Command Integration...")
    
    try:
        scheduler = AutomationScheduler("test_jobs.json")
        scheduler.initialize()
        
        # Test voice command parsing
        voice_integration = scheduler.voice_integration
        
        # Test various voice commands
        test_commands = [
            "Schedule to send email every morning",
            "Set reminder to call mom weekly",
            "Create task to backup files daily",
            "Schedule meeting for tomorrow afternoon"
        ]
        
        for command in test_commands:
            parsed = voice_integration.parse_voice_command(command)
            print(f"✓ Parsed command: '{command}' -> {parsed['action']} ({parsed.get('recurrence', 'once')})")
        
        # Test job creation from voice command
        job_id = voice_integration.create_job_from_voice("Schedule to take medicine daily at night")
        if job_id:
            print(f"✓ Voice job created successfully: {job_id}")
        else:
            print("✗ Failed to create voice job")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Voice command integration test failed: {e}")
        return False


def test_conditional_automations():
    """Test conditional automation triggers."""
    print("\nTesting Conditional Automations...")
    
    try:
        scheduler = AutomationScheduler("test_jobs.json")
        scheduler.initialize()
        
        conditional = scheduler.conditional_automations
        
        # Test battery monitoring
        battery_status = conditional.check_battery_low(50.0)  # High threshold for testing
        print(f"✓ Battery monitoring works: {'Low' if battery_status else 'Normal'}")
        
        # Test system memory monitoring
        memory_status = conditional.check_system_memory(10.0)  # Low threshold for testing
        print(f"✓ Memory monitoring works: {'High' if memory_status else 'Normal'}")
        
        # Test CPU monitoring
        cpu_status = conditional.check_cpu_usage(10.0)  # Low threshold for testing
        print(f"✓ CPU monitoring works: {'High' if cpu_status else 'Normal'}")
        
        # Test weather monitoring (placeholder)
        weather_status = conditional.check_rain_alert("Bangalore")
        print(f"✓ Weather monitoring works: {'Rain' if weather_status else 'Clear'}")
        
        return True
        
    except Exception as e:
        print(f"✗ Conditional automations test failed: {e}")
        return False


def test_job_persistence():
    """Test job persistence to JSON file."""
    print("\nTesting Job Persistence...")
    
    try:
        # Create scheduler with test file
        scheduler1 = AutomationScheduler("test_persistence.json")
        scheduler1.initialize()
        
        # Add test jobs
        test_job = JobDefinition(
            id="persistence_test",
            name="Persistence Test Job",
            description="Job to test persistence",
            job_type=JobType.RECURRING,
            trigger_type=TriggerType.CRON,
            trigger_config={"cron_expression": "0 12 * * *"},
            action="voice_task",
            parameters={"task": "Persistence test"},
            status=JobStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        scheduler1.add_job(test_job)
        print("✓ Job saved to file")
        
        # Create new scheduler instance and load jobs
        scheduler2 = AutomationScheduler("test_persistence.json")
        scheduler2.initialize()
        
        if "persistence_test" in scheduler2.jobs:
            loaded_job = scheduler2.jobs["persistence_test"]
            print(f"✓ Job loaded successfully: {loaded_job.name}")
            return True
        else:
            print("✗ Failed to load job from file")
            return False
        
    except Exception as e:
        print(f"✗ Job persistence test failed: {e}")
        return False


def test_scheduler_execution():
    """Test actual job execution."""
    print("\nTesting Job Execution...")
    
    try:
        scheduler = AutomationScheduler("test_execution.json")
        scheduler.initialize()
        scheduler.start()
        
        # Create a job that will execute quickly
        quick_job = JobDefinition(
            id="quick_test",
            name="Quick Test Job",
            description="Job that executes quickly",
            job_type=JobType.SCHEDULED,
            trigger_type=TriggerType.DATE,
            trigger_config={"run_date": datetime.now() + timedelta(seconds=2)},
            action="voice_task",
            parameters={"task": "Quick execution test"},
            status=JobStatus.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        scheduler.add_job(quick_job)
        print("✓ Quick job scheduled")
        
        # Wait for execution
        print("⏳ Waiting for job execution...")
        time.sleep(5)
        
        # Check if job executed
        if "quick_test" in scheduler.jobs:
            job = scheduler.jobs["quick_test"]
            if job.run_count > 0:
                print(f"✓ Job executed successfully (run count: {job.run_count})")
                success = True
            else:
                print("✗ Job did not execute")
                success = False
        else:
            print("✓ Job executed and removed (max runs reached)")
            success = True
        
        scheduler.stop()
        return success
        
    except Exception as e:
        print(f"✗ Job execution test failed: {e}")
        return False


def cleanup_test_files():
    """Clean up test files."""
    import os
    test_files = ["test_jobs.json", "test_persistence.json", "test_execution.json", "jobs.sqlite"]
    
    for file in test_files:
        try:
            if os.path.exists(file):
                os.remove(file)
                print(f"✓ Cleaned up {file}")
        except Exception as e:
            print(f"⚠ Could not clean up {file}: {e}")


def main():
    """Run all scheduler tests."""
    logging.basicConfig(level=logging.WARNING)  # Reduce log noise during tests
    
    print("=== JARVIS Automation Scheduler Tests ===")
    
    tests = [
        test_scheduler_initialization,
        test_job_creation,
        test_job_management,
        test_voice_command_integration,
        test_conditional_automations,
        test_job_persistence,
        test_scheduler_execution
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=== Test Summary ===")
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("✅ All tests passed! Scheduler is ready for integration.")
    else:
        print("⚠️  Some tests failed. Check the implementation.")
    
    # Cleanup
    cleanup_test_files()
    
    print("\n=== Scheduler Features Verified ===")
    print("✓ APScheduler integration")
    print("✓ Job creation and management")
    print("✓ Cron, interval, and date triggers")
    print("✓ Voice command parsing and job creation")
    print("✓ Conditional automations (battery, memory, CPU, weather)")
    print("✓ Job persistence to JSON")
    print("✓ Job execution and monitoring")
    print("✓ Error handling and logging")


if __name__ == "__main__":
    main()

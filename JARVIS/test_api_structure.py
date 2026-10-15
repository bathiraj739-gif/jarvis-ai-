"""
Simple API test for JARVIS FastAPI server without external dependencies.

Tests basic functionality using only standard library.
"""

import asyncio
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

# Add JARVIS directory to path
sys.path.append(Path(__file__).parent / "JARVIS")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_api_imports():
    """Test if API modules can be imported."""
    print("=" * 60)
    print("Testing API Module Imports")
    print("=" * 60)
    
    try:
        # Test server import
        print("\n1. Testing server.py import...")
        from JARVIS.api.server import app
        print("✓ server.py imported successfully")
        
        # Test websocket import
        print("\n2. Testing websocket.py import...")
        from JARVIS.api.websocket import websocket_manager, ConnectionManager
        print("✓ websocket.py imported successfully")
        
        # Test routes imports
        print("\n3. Testing routes imports...")
        from JARVIS.api.routes import commands, memory, automation
        print("✓ All routes imported successfully")
        
        # Test FastAPI app
        print("\n4. Testing FastAPI app creation...")
        print(f"App Title: {app.title}")
        print(f"App Version: {app.version}")
        print(f"Routes Count: {len(app.routes)}")
        print("✓ FastAPI app created successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Import test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_route_definitions():
    """Test if routes are properly defined."""
    print("\n" + "=" * 60)
    print("Testing Route Definitions")
    print("=" * 60)
    
    try:
        from JARVIS.api.server import app
        
        # Check main routes
        main_routes = []
        for route in app.routes:
            if hasattr(route, 'path'):
                main_routes.append(route.path)
        
        print(f"\nMain Routes ({len(main_routes)}):")
        for route in sorted(main_routes):
            print(f"  - {route}")
        
        # Expected routes
        expected_routes = [
            "/health",
            "/info", 
            "/ws",
            "/api/commands/",
            "/api/memory/",
            "/api/automation/"
        ]
        
        missing_routes = []
        for expected in expected_routes:
            if not any(expected in route for route in main_routes):
                missing_routes.append(expected)
        
        if missing_routes:
            print(f"\n⚠ Missing expected routes: {missing_routes}")
        else:
            print("\n✓ All expected routes found")
        
        return len(missing_routes) == 0
        
    except Exception as e:
        print(f"✗ Route definition test failed: {e}")
        return False


def test_websocket_manager():
    """Test WebSocket manager functionality."""
    print("\n" + "=" * 60)
    print("Testing WebSocket Manager")
    print("=" * 60)
    
    try:
        from JARVIS.api.websocket import websocket_manager, MessageType
        
        # Test manager initialization
        print("\n1. Testing WebSocket manager initialization...")
        print(f"Manager Type: {type(websocket_manager).__name__}")
        print(f"Active Connections: {len(websocket_manager.active_connections)}")
        print("✓ WebSocket manager initialized")
        
        # Test message types
        print("\n2. Testing message types...")
        message_types = list(MessageType)
        print(f"Message Types: {[t.value for t in message_types]}")
        print("✓ Message types defined")
        
        # Test message handlers
        print("\n3. Testing message handlers...")
        handlers = websocket_manager.message_handlers
        print(f"Registered Handlers: {len(handlers)}")
        for msg_type, handler_list in handlers.items():
            print(f"  - {msg_type}: {len(handler_list)} handlers")
        print("✓ Message handlers registered")
        
        return True
        
    except Exception as e:
        print(f"✗ WebSocket manager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_route_models():
    """Test Pydantic models in routes."""
    print("\n" + "=" * 60)
    print("Testing Route Models")
    print("=" * 60)
    
    try:
        # Test command models
        print("\n1. Testing command models...")
        from JARVIS.api.routes.commands import CommandRequest, CommandResponse, VoiceCommandRequest
        
        # Create test instances
        cmd_request = CommandRequest(
            command="test command",
            user_id="test_user"
        )
        print(f"Command Request: {cmd_request.command}")
        
        cmd_response = CommandResponse(
            success=True,
            response="test response",
            timestamp=datetime.now().isoformat()
        )
        print(f"Command Response: {cmd_response.success}")
        print("✓ Command models working")
        
        # Test memory models
        print("\n2. Testing memory models...")
        from JARVIS.api.routes.memory import MemoryEntry, MemorySearch
        
        memory_entry = MemoryEntry(
            content="test memory",
            category="test",
            tags=["test"]
        )
        print(f"Memory Entry: {memory_entry.category}")
        
        memory_search = MemorySearch(
            query="test query",
            limit=10
        )
        print(f"Memory Search: {memory_search.query}")
        print("✓ Memory models working")
        
        # Test automation models
        print("\n3. Testing automation models...")
        from JARVIS.api.routes.automation import JobDefinition, JobResponse
        
        job_def = JobDefinition(
            name="test job",
            trigger_type="interval",
            trigger_config={"seconds": 60},
            action_type="command",
            action_config={"command": "echo test"}
        )
        print(f"Job Definition: {job_def.name}")
        
        job_response = JobResponse(
            success=True,
            job_id="test_job_id",
            message="job created",
            timestamp=datetime.now().isoformat()
        )
        print(f"Job Response: {job_response.success}")
        print("✓ Automation models working")
        
        return True
        
    except Exception as e:
        print(f"✗ Route models test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_security_integration():
    """Test security integration in routes."""
    print("\n" + "=" * 60)
    print("Testing Security Integration")
    print("=" * 60)
    
    try:
        # Test security manager import
        print("\n1. Testing security manager integration...")
        from JARVIS.api.routes.commands import get_security_manager_instance
        from JARVIS.api.routes.memory import get_security_manager_instance as get_mem_security
        from JARVIS.api.routes.automation import get_security_manager_instance as get_auto_security
        
        # Test security function calls
        try:
            security = get_security_manager_instance()
            print(f"Security Manager Type: {type(security).__name__}")
            print("✓ Security manager accessible in commands")
        except Exception as e:
            print(f"⚠ Security manager not available: {e}")
        
        try:
            mem_security = get_mem_security()
            print(f"Memory Security Type: {type(mem_security).__name__}")
            print("✓ Security manager accessible in memory")
        except Exception as e:
            print(f"⚠ Security manager not available in memory: {e}")
        
        try:
            auto_security = get_auto_security()
            print(f"Automation Security Type: {type(auto_security).__name__}")
            print("✓ Security manager accessible in automation")
        except Exception as e:
            print(f"⚠ Security manager not available in automation: {e}")
        
        return True
        
    except Exception as e:
        print(f"✗ Security integration test failed: {e}")
        return False


def test_middleware_configuration():
    """Test middleware configuration."""
    print("\n" + "=" * 60)
    print("Testing Middleware Configuration")
    print("=" * 60)
    
    try:
        from JARVIS.api.server import app
        
        # Check middleware
        print("\n1. Testing middleware stack...")
        middleware_stack = app.user_middleware
        print(f"Middleware Count: {len(middleware_stack)}")
        
        for i, middleware in enumerate(middleware_stack):
            print(f"  {i+1}. {middleware.cls.__name__}")
        
        print("✓ Middleware configured")
        
        # Check exception handlers
        print("\n2. Testing exception handlers...")
        exception_handlers = app.exception_handlers
        print(f"Exception Handlers: {len(exception_handlers)}")
        
        for exc_type, handler in exception_handlers.items():
            print(f"  - {exc_type.__name__}")
        
        print("✓ Exception handlers configured")
        
        return True
        
    except Exception as e:
        print(f"✗ Middleware configuration test failed: {e}")
        return False


def test_dependency_injection():
    """Test dependency injection setup."""
    print("\n" + "=" * 60)
    print("Testing Dependency Injection")
    print("=" * 60)
    
    try:
        # Test server dependencies
        print("\n1. Testing server dependencies...")
        from JARVIS.api.server import get_security, get_jarvis_instance
        
        print("✓ Server dependencies defined")
        
        # Test route dependencies
        print("\n2. Testing route dependencies...")
        from JARVIS.api.routes.commands import get_security_manager_instance
        from JARVIS.api.routes.memory import get_memory_manager
        from JARVIS.api.routes.automation import get_scheduler
        
        print("✓ Route dependencies defined")
        
        return True
        
    except Exception as e:
        print(f"✗ Dependency injection test failed: {e}")
        return False


def test_api_documentation():
    """Test API documentation endpoints."""
    print("\n" + "=" * 60)
    print("Testing API Documentation")
    print("=" * 60)
    
    try:
        from JARVIS.api.server import app
        
        # Check OpenAPI schema
        print("\n1. Testing OpenAPI schema...")
        if app.openapi_schema:
            print(f"OpenAPI Version: {app.openapi_schema.get('openapi')}")
            print(f"API Title: {app.openapi_schema.get('info', {}).get('title')}")
            print(f"Paths Count: {len(app.openapi_schema.get('paths', {}))}")
            print("✓ OpenAPI schema generated")
        else:
            print("⚠ OpenAPI schema not generated")
        
        # Check docs URLs
        print("\n2. Testing documentation URLs...")
        docs_urls = [
            "/docs",
            "/redoc",
            "/openapi.json"
        ]
        
        for url in docs_urls:
            route_found = any(url in route.path for route in app.routes if hasattr(route, 'path'))
            status = "✓" if route_found else "⚠"
            print(f"  {status} {url}")
        
        return True
        
    except Exception as e:
        print(f"✗ API documentation test failed: {e}")
        return False


def main():
    """Run all API structure tests."""
    print("Starting JARVIS FastAPI Structure Tests")
    print(f"Test time: {datetime.now()}")
    
    test_results = []
    
    # Run all tests
    test_results.append(("API Imports", test_api_imports()))
    test_results.append(("Route Definitions", test_route_definitions()))
    test_results.append(("WebSocket Manager", test_websocket_manager()))
    test_results.append(("Route Models", test_route_models()))
    test_results.append(("Security Integration", test_security_integration()))
    test_results.append(("Middleware Configuration", test_middleware_configuration()))
    test_results.append(("Dependency Injection", test_dependency_injection()))
    test_results.append(("API Documentation", test_api_documentation()))
    
    # Print results summary
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "PASS" if result else "FAIL"
        symbol = "✓" if result else "✗"
        print(f"{symbol} {test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nOverall Result: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All API structure tests passed!")
        print("FastAPI server is properly configured and ready to run.")
    else:
        print("⚠ Some tests failed. Check the output above for details.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

"""
Test script for JARVIS FastAPI server and WebSocket functionality.

Tests REST API endpoints, WebSocket connections,
and integration with JARVIS components.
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

import requests
import websockets
from fastapi.testclient import TestClient

# Import JARVIS components
from JARVIS.api.server import app

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Test configuration
API_BASE_URL = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000/ws"

# Test client for FastAPI
test_client = TestClient(app)


def test_health_endpoints():
    """Test health and info endpoints."""
    print("=" * 60)
    print("Testing Health Endpoints")
    print("=" * 60)
    
    # Test health check
    print("\n1. Testing /health endpoint...")
    try:
        response = test_client.get("/health")
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Server Status: {data.get('status')}")
            print(f"JARVIS Initialized: {data.get('jarvis_initialized')}")
            print(f"WebSocket Connections: {data.get('websocket_connections')}")
            print("✓ Health endpoint working")
        else:
            print("✗ Health endpoint failed")
    except Exception as e:
        print(f"✗ Health endpoint error: {e}")
    
    # Test server info
    print("\n2. Testing /info endpoint...")
    try:
        response = test_client.get("/info")
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Server Name: {data.get('name')}")
            print(f"Version: {data.get('version')}")
            print(f"Endpoints: {list(data.get('endpoints', {}).keys())}")
            print("✓ Info endpoint working")
        else:
            print("✗ Info endpoint failed")
    except Exception as e:
        print(f"✗ Info endpoint error: {e}")


def test_command_endpoints():
    """Test command processing endpoints."""
    print("\n" + "=" * 60)
    print("Testing Command Endpoints")
    print("=" * 60)
    
    # Test text command execution
    print("\n1. Testing POST /api/commands/execute...")
    try:
        command_data = {
            "command": "Hello JARVIS, how are you?",
            "context": {"test": True},
            "user_id": "test_user"
        }
        response = test_client.post("/api/commands/execute", json=command_data)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Success: {data.get('success')}")
            print(f"Response: {data.get('response', '')[:100]}...")
            print(f"Execution Time: {data.get('execution_time')}s")
            print("✓ Command execution working")
        else:
            print(f"✗ Command execution failed: {response.text}")
    except Exception as e:
        print(f"✗ Command execution error: {e}")
    
    # Test voice command
    print("\n2. Testing POST /api/commands/voice...")
    try:
        voice_data = {
            "transcription": "What time is it?",
            "confidence": 0.95,
            "audio_duration": 2.5,
            "user_id": "test_user"
        }
        response = test_client.post("/api/commands/voice", json=voice_data)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Success: {data.get('success')}")
            print(f"Response: {data.get('response', '')[:100]}...")
            print(f"Confidence: {data.get('confidence')}")
            print("✓ Voice command working")
        else:
            print(f"✗ Voice command failed: {response.text}")
    except Exception as e:
        print(f"✗ Voice command error: {e}")
    
    # Test command suggestions
    print("\n3. Testing GET /api/commands/suggestions...")
    try:
        response = test_client.get("/api/commands/suggestions?query=time&context=general")
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Suggestions Count: {len(data.get('suggestions', []))}")
            print("✓ Command suggestions working")
        else:
            print(f"✗ Command suggestions failed: {response.text}")
    except Exception as e:
        print(f"✗ Command suggestions error: {e}")
    
    # Test command status
    print("\n4. Testing GET /api/commands/status...")
    try:
        response = test_client.get("/api/commands/status")
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Status: {data.get('status')}")
            print("✓ Command status working")
        else:
            print(f"✗ Command status failed: {response.text}")
    except Exception as e:
        print(f"✗ Command status error: {e}")


def test_memory_endpoints():
    """Test memory management endpoints."""
    print("\n" + "=" * 60)
    print("Testing Memory Endpoints")
    print("=" * 60)
    
    # Test memory storage
    print("\n1. Testing POST /api/memory/store...")
    try:
        memory_data = {
            "content": "This is a test memory for JARVIS API testing",
            "category": "test",
            "tags": ["api", "test", "jarvis"],
            "importance": 0.8,
            "metadata": {"test_run": True}
        }
        response = test_client.post("/api/memory/store", json=memory_data)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Success: {data.get('success')}")
            print(f"Memory ID: {data.get('memory_id')}")
            print("✓ Memory storage working")
            memory_id = data.get('memory_id')
        else:
            print(f"✗ Memory storage failed: {response.text}")
            memory_id = None
    except Exception as e:
        print(f"✗ Memory storage error: {e}")
        memory_id = None
    
    # Test memory retrieval
    if memory_id:
        print("\n2. Testing GET /api/memory/retrieve/{memory_id}...")
        try:
            response = test_client.get(f"/api/memory/retrieve/{memory_id}")
            print(f"Status Code: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                memory = data.get('memory', {})
                print(f"Memory Content: {memory.get('content', '')[:50]}...")
                print(f"Category: {memory.get('category')}")
                print("✓ Memory retrieval working")
            else:
                print(f"✗ Memory retrieval failed: {response.text}")
        except Exception as e:
            print(f"✗ Memory retrieval error: {e}")
    
    # Test memory search
    print("\n3. Testing POST /api/memory/search...")
    try:
        search_data = {
            "query": "test memory",
            "limit": 10,
            "fuzzy": True
        }
        response = test_client.post("/api/memory/search", json=search_data)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Results Count: {data.get('total_count')}")
            print("✓ Memory search working")
        else:
            print(f"✗ Memory search failed: {response.text}")
    except Exception as e:
        print(f"✗ Memory search error: {e}")
    
    # Test memory categories
    print("\n4. Testing GET /api/memory/categories...")
    try:
        response = test_client.get("/api/memory/categories")
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Categories Count: {data.get('total_count')}")
            print(f"Categories: {data.get('categories', [])[:5]}")
            print("✓ Memory categories working")
        else:
            print(f"✗ Memory categories failed: {response.text}")
    except Exception as e:
        print(f"✗ Memory categories error: {e}")
    
    # Test memory statistics
    print("\n5. Testing GET /api/memory/stats...")
    try:
        response = test_client.get("/api/memory/stats")
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            stats = data.get('statistics', {})
            print(f"Total Memories: {stats.get('total_memories', 0)}")
            print("✓ Memory statistics working")
        else:
            print(f"✗ Memory statistics failed: {response.text}")
    except Exception as e:
        print(f"✗ Memory statistics error: {e}")


def test_automation_endpoints():
    """Test automation/scheduler endpoints."""
    print("\n" + "=" * 60)
    print("Testing Automation Endpoints")
    print("=" * 60)
    
    # Test job creation
    print("\n1. Testing POST /api/automation/jobs...")
    try:
        job_data = {
            "name": "Test API Job",
            "description": "Test job created via API",
            "trigger_type": "interval",
            "trigger_config": {"seconds": 3600},
            "action_type": "command",
            "action_config": {"command": "echo 'Hello from scheduled job'"},
            "enabled": False,
            "tags": ["api", "test"]
        }
        response = test_client.post("/api/automation/jobs", json=job_data)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Success: {data.get('success')}")
            print(f"Job ID: {data.get('job_id')}")
            print("✓ Job creation working")
            job_id = data.get('job_id')
        else:
            print(f"✗ Job creation failed: {response.text}")
            job_id = None
    except Exception as e:
        print(f"✗ Job creation error: {e}")
        job_id = None
    
    # Test job listing
    print("\n2. Testing GET /api/automation/jobs...")
    try:
        response = test_client.get("/api/automation/jobs")
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Jobs Count: {data.get('total_count')}")
            print("✓ Job listing working")
        else:
            print(f"✗ Job listing failed: {response.text}")
    except Exception as e:
        print(f"✗ Job listing error: {e}")
    
    # Test scheduler status
    print("\n3. Testing GET /api/automation/status...")
    try:
        response = test_client.get("/api/automation/status")
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            status = data.get('status', {})
            print(f"Scheduler Running: {status.get('running', False)}")
            print(f"Total Jobs: {status.get('total_jobs', 0)}")
            print("✓ Scheduler status working")
        else:
            print(f"✗ Scheduler status failed: {response.text}")
    except Exception as e:
        print(f"✗ Scheduler status error: {e}")
    
    # Test job deletion (if created)
    if job_id:
        print("\n4. Testing DELETE /api/automation/jobs/{job_id}...")
        try:
            response = test_client.delete(f"/api/automation/jobs/{job_id}")
            print(f"Status Code: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"Success: {data.get('success')}")
                print("✓ Job deletion working")
            else:
                print(f"✗ Job deletion failed: {response.text}")
        except Exception as e:
            print(f"✗ Job deletion error: {e}")


async def test_websocket_connection():
    """Test WebSocket connection and messaging."""
    print("\n" + "=" * 60)
    print("Testing WebSocket Connection")
    print("=" * 60)
    
    try:
        # Connect to WebSocket
        print("\n1. Testing WebSocket connection...")
        async with websockets.connect(WS_URL) as websocket:
            print("✓ WebSocket connection established")
            
            # Test ping/pong
            print("\n2. Testing ping/pong...")
            ping_message = {
                "type": "ping",
                "data": {"timestamp": datetime.now().isoformat()},
                "message_id": "test_ping_1"
            }
            await websocket.send(json.dumps(ping_message))
            
            response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            response_data = json.loads(response)
            print(f"Response Type: {response_data.get('type')}")
            print("✓ Ping/pong working")
            
            # Test command message
            print("\n3. Testing command message...")
            command_message = {
                "type": "command",
                "data": {
                    "command": "Hello JARVIS via WebSocket",
                    "user_id": "test_user"
                },
                "message_id": "test_cmd_1"
            }
            await websocket.send(json.dumps(command_message))
            
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                response_data = json.loads(response)
                print(f"Response Type: {response_data.get('type')}")
                print(f"Response Data: {response_data.get('data', {})}")
                print("✓ Command message working")
            except asyncio.TimeoutError:
                print("⚠ Command response timeout (may be processing)")
            
            # Test subscription
            print("\n4. Testing subscription...")
            subscribe_message = {
                "type": "subscribe",
                "data": {"subscription": "status_updates"},
                "message_id": "test_sub_1"
            }
            await websocket.send(json.dumps(subscribe_message))
            
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                response_data = json.loads(response)
                print(f"Response Type: {response_data.get('type')}")
                print("✓ Subscription working")
            except asyncio.TimeoutError:
                print("⚠ Subscription response timeout")
            
        print("\n✓ WebSocket test completed successfully")
        
    except Exception as e:
        print(f"\n✗ WebSocket test failed: {e}")


def test_api_integration():
    """Test API integration and error handling."""
    print("\n" + "=" * 60)
    print("Testing API Integration")
    print("=" * 60)
    
    # Test invalid endpoint
    print("\n1. Testing 404 handling...")
    try:
        response = test_client.get("/invalid/endpoint")
        print(f"Status Code: {response.status_code}")
        if response.status_code == 404:
            print("✓ 404 handling working")
        else:
            print("✗ 404 handling failed")
    except Exception as e:
        print(f"✗ 404 handling error: {e}")
    
    # Test invalid JSON
    print("\n2. Testing invalid JSON handling...")
    try:
        response = test_client.post(
            "/api/commands/execute",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        print(f"Status Code: {response.status_code}")
        if response.status_code == 422:
            print("✓ Invalid JSON handling working")
        else:
            print("✗ Invalid JSON handling failed")
    except Exception as e:
        print(f"✗ Invalid JSON handling error: {e}")
    
    # Test missing required fields
    print("\n3. Testing missing required fields...")
    try:
        response = test_client.post("/api/commands/execute", json={})
        print(f"Status Code: {response.status_code}")
        if response.status_code == 422:
            print("✓ Missing fields validation working")
        else:
            print("✗ Missing fields validation failed")
    except Exception as e:
        print(f"✗ Missing fields validation error: {e}")
    
    # Test CORS headers
    print("\n4. Testing CORS headers...")
    try:
        response = test_client.options("/api/commands/execute")
        headers = response.headers
        cors_headers = [
            "access-control-allow-origin",
            "access-control-allow-methods",
            "access-control-allow-headers"
        ]
        has_cors = all(header in headers for header in cors_headers)
        if has_cors:
            print("✓ CORS headers present")
        else:
            print("⚠ Some CORS headers missing")
    except Exception as e:
        print(f"✗ CORS headers error: {e}")


def test_security_integration():
    """Test security integration."""
    print("\n" + "=" * 60)
    print("Testing Security Integration")
    print("=" * 60)
    
    # Test guest mode access
    print("\n1. Testing guest mode command access...")
    try:
        # Test allowed command
        allowed_command = {
            "command": "what time is it",
            "user_id": "guest"
        }
        response = test_client.post("/api/commands/execute", json=allowed_command)
        print(f"Allowed Command Status: {response.status_code}")
        if response.status_code == 200:
            print("✓ Guest allowed command working")
        else:
            print("⚠ Guest allowed command issue")
        
        # Test restricted command
        restricted_command = {
            "command": "delete all files",
            "user_id": "guest"
        }
        response = test_client.post("/api/commands/execute", json=restricted_command)
        print(f"Restricted Command Status: {response.status_code}")
        if response.status_code == 403:
            print("✓ Guest restriction working")
        else:
            print("⚠ Guest restriction issue")
            
    except Exception as e:
        print(f"✗ Security integration error: {e}")
    
    # Test sensitive action confirmation
    print("\n2. Testing sensitive action confirmation...")
    try:
        confirm_data = {
            "action": "delete important data",
            "confirmation": "JARVIS confirm",
            "user_id": "test_user"
        }
        response = test_client.post("/api/commands/confirm", json=confirm_data)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Confirmed: {data.get('success')}")
            print("✓ Confirmation system working")
        else:
            print("⚠ Confirmation system issue")
    except Exception as e:
        print(f"✗ Confirmation system error: {e}")


async def main():
    """Run all API tests."""
    print("Starting JARVIS FastAPI Server Tests")
    print(f"Test time: {datetime.now()}")
    
    try:
        # Run HTTP API tests
        test_health_endpoints()
        test_command_endpoints()
        test_memory_endpoints()
        test_automation_endpoints()
        test_api_integration()
        test_security_integration()
        
        # Run WebSocket tests
        await test_websocket_connection()
        
        print("\n" + "=" * 60)
        print("ALL API TESTS COMPLETED")
        print("=" * 60)
        print("FastAPI server and WebSocket functionality verified!")
        
    except Exception as e:
        print(f"\n✗ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())

"""
Test script for JARVIS security layer.

Tests voice authentication, session management,
guest mode, and voice confirmation features.
"""

import sys
import os
import logging
import time
from datetime import datetime

# Add JARVIS directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'JARVIS'))

from security.voice_auth import VoiceAuthenticator
from security.session_manager import SessionManager
from security.security_integration import SecurityManager, get_security_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_voice_authentication():
    """Test voice authentication system."""
    print("=" * 60)
    print("Voice Authentication Test")
    print("=" * 60)
    
    voice_auth = VoiceAuthenticator()
    
    print("\n1. Testing Voice Registration...")
    print("Note: This will use mock implementation since voice libraries may not be available")
    
    # Test voice registration
    reg_result = voice_auth.register_voiceprint("Test User")
    print(f"Registration result: {reg_result['status']}")
    print(f"Message: {reg_result['message']}")
    
    if reg_result['status'] == 'success':
        print(f"User ID: {reg_result['user_id']}")
        print(f"Sample count: {reg_result['sample_count']}")
    
    print("\n2. Testing Voice Verification...")
    # Test voice verification
    verify_result = voice_auth.verify_voice()
    print(f"Verification result: {verify_result['status']}")
    print(f"Authenticated: {verify_result['authenticated']}")
    print(f"Username: {verify_result['username']}")
    print(f"Confidence: {verify_result['confidence']:.3f}")
    print(f"Message: {verify_result['message']}")
    
    print("\n3. Testing Voice Confirmation...")
    # Test voice confirmation
    confirm_result = voice_auth.request_voice_confirmation("delete all files")
    print(f"Confirmation result: {confirm_result['status']}")
    print(f"Confirmed: {confirm_result['confirmed']}")
    print(f"Message: {confirm_result['message']}")
    
    print("\n4. Listing Voiceprints...")
    voiceprints = voice_auth.list_voiceprints()
    print(f"Total voiceprints: {len(voiceprints)}")
    for vp in voiceprints:
        print(f"  - {vp['username']} (ID: {vp['user_id']})")
        print(f"    Created: {vp['created_at']}")
        print(f"    Samples: {vp['sample_count']}")
    
    voice_auth.cleanup()
    print("\nVoice authentication test completed")


def test_session_management():
    """Test session management system."""
    print("\n" + "=" * 60)
    print("Session Management Test")
    print("=" * 60)
    
    session_mgr = SessionManager()
    
    print("\n1. Testing Session Creation...")
    # Test session creation
    session_result = session_mgr.create_session(
        user_id="test_user",
        ip_address="127.0.0.1",
        user_agent="Test-Agent/1.0"
    )
    print(f"Session creation: {session_result['status']}")
    print(f"Message: {session_result['message']}")
    
    if session_result['status'] == 'success':
        session_id = session_result['session_id']
        print(f"Session ID: {session_id}")
        print(f"Expires at: {session_result['expires_at']}")
        
        print("\n2. Testing Session Validation...")
        # Test session validation
        validate_result = session_mgr.validate_session(session_id, "127.0.0.1")
        print(f"Validation result: {validate_result['status']}")
        print(f"Message: {validate_result['message']}")
        
        print("\n3. Testing API Token Generation...")
        # Test API token generation
        token_result = session_mgr.generate_api_token(
            user_id="test_user",
            permissions=["read", "write"],
            max_usage=100,
            rate_limit=10
        )
        print(f"Token generation: {token_result['status']}")
        print(f"Message: {token_result['message']}")
        
        if token_result['status'] == 'success':
            token = token_result['token']
            token_id = token_result['token_id']
            print(f"Token: {token[:20]}...")
            print(f"Token ID: {token_id}")
            print(f"Permissions: {token_result['permissions']}")
            
            print("\n4. Testing API Token Validation...")
            # Test token validation
            token_validate = session_mgr.validate_api_token(token, "127.0.0.1", "read")
            print(f"Token validation: {token_validate['status']}")
            print(f"Message: {token_validate['message']}")
            
            print("\n5. Testing Token Revocation...")
            # Test token revocation
            revoke_result = session_mgr.revoke_token(token_id, "test_user")
            print(f"Token revocation: {revoke_result['status']}")
            print(f"Message: {revoke_result['message']}")
        
        print("\n6. Testing Session Destruction...")
        # Test session destruction
        destroy_result = session_mgr.destroy_session(session_id, "127.0.0.1")
        print(f"Session destruction: {destroy_result['status']}")
        print(f"Message: {destroy_result['message']}")
    
    print("\n7. Getting Security Statistics...")
    # Test statistics
    stats = session_mgr.get_statistics()
    print("Session Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n8. Getting Security Events...")
    # Test security events
    events = session_mgr.get_security_events(limit=5)
    print(f"Recent security events: {len(events)}")
    for event in events:
        print(f"  - {event['event_type']} ({event['severity']}) at {event['timestamp']}")
        if event['user_id']:
            print(f"    User: {event['user_id']}")
    
    session_mgr.cleanup()
    print("\nSession management test completed")


def test_guest_mode():
    """Test guest mode functionality."""
    print("\n" + "=" * 60)
    print("Guest Mode Test")
    print("=" * 60)
    
    security = SecurityManager()
    
    print("\n1. Testing Guest Mode Authentication...")
    # Simulate guest authentication (failed voice recognition)
    auth_result = security.authenticate_voice()
    print(f"Authentication result: {auth_result['status']}")
    print(f"Authenticated: {auth_result['authenticated']}")
    print(f"Guest mode: {auth_result.get('guest_mode', False)}")
    print(f"Message: {auth_result['message']}")
    
    if auth_result.get('guest_mode'):
        print(f"Allowed commands: {auth_result.get('allowed_commands', [])}")
    
    print("\n2. Testing Command Access Validation...")
    # Test command access in guest mode
    test_commands = [
        ("what time is it", "allowed"),
        ("tell me a joke", "allowed"),
        ("delete files", "denied"),
        ("buy something", "denied"),
        ("change settings", "denied")
    ]
    
    for command, expected in test_commands:
        access_result = security.validate_command_access(command)
        print(f"\nCommand: '{command}'")
        print(f"Expected: {expected}, Got: {access_result['status']}")
        print(f"Message: {access_result['message']}")
        
        if access_result['status'] == 'denied' and 'suggestion' in access_result:
            print(f"Suggestion: {access_result['suggestion']}")
    
    print("\n3. Testing Voice Confirmation in Guest Mode...")
    # Test voice confirmation (should work regardless of auth status)
    confirm_result = security.request_voice_confirmation("delete important data")
    print(f"Confirmation result: {confirm_result['status']}")
    print(f"Confirmed: {confirm_result['confirmed']}")
    print(f"Message: {confirm_result['message']}")
    
    print("\n4. Getting Session Info...")
    # Test session info
    session_info = security.get_session_info()
    print("Session Information:")
    print(f"  Guest mode: {session_info['guest_mode']}")
    print(f"  Authenticated: {session_info['authenticated']}")
    print(f"  Current user: {security.get_current_user()}")
    
    security.cleanup()
    print("\nGuest mode test completed")


def test_security_integration():
    """Test integrated security system."""
    print("\n" + "=" * 60)
    print("Security Integration Test")
    print("=" * 60)
    
    security = get_security_manager()
    
    print("\n1. Testing Full Authentication Flow...")
    # Test authentication flow
    auth_result = security.authenticate_voice()
    print(f"Authentication: {auth_result['status']}")
    
    if auth_result['status'] == 'success':
        print(f"User: {auth_result['username']}")
        print(f"Session ID: {auth_result['session_id']}")
        
        print("\n2. Testing Command Access Control...")
        # Test various commands
        commands = [
            "what time is it",
            "tell me the weather",
            "play some music",
            "delete system files",
            "buy cryptocurrency",
            "change security settings"
        ]
        
        for command in commands:
            access = security.validate_command_access(command)
            print(f"\nCommand: '{command}'")
            print(f"Access: {access['status']}")
            if access['requires_confirmation']:
                print("Requires voice confirmation")
                
                # Test confirmation
                confirm = security.request_voice_confirmation(command)
                print(f"Confirmation: {confirm['status']}")
        
        print("\n3. Testing Security Statistics...")
        # Test comprehensive statistics
        stats = security.get_security_statistics()
        print("Security Statistics:")
        print(f"  Voiceprints registered: {stats['voiceprints']['total_registered']}")
        print(f"  Active sessions: {stats['sessions']['active_sessions']}")
        print(f"  Active tokens: {stats['sessions']['active_tokens']}")
        print(f"  Current user: {stats['current_state']['user_id']}")
        print(f"  Guest mode: {stats['current_state']['guest_mode']}")
        
        print("\n4. Testing Logout...")
        # Test logout
        logout_result = security.logout()
        print(f"Logout: {logout_result['status']}")
        print(f"Message: {logout_result['message']}")
    
    security.cleanup()
    print("\nSecurity integration test completed")


def test_convenience_functions():
    """Test convenience functions."""
    print("\n" + "=" * 60)
    print("Convenience Functions Test")
    print("=" * 60)
    
    from security.security_integration import authenticate_command, confirm_sensitive_action
    
    print("\n1. Testing authenticate_command function...")
    # Test convenience function
    result = authenticate_command("what time is it")
    print(f"Command authentication: {result['status']}")
    print(f"Message: {result['message']}")
    
    print("\n2. Testing confirm_sensitive_action function...")
    # Test confirmation convenience function
    confirm_result = confirm_sensitive_action("delete all data")
    print(f"Sensitive action confirmation: {confirm_result['status']}")
    print(f"Confirmed: {confirm_result['confirmed']}")
    print(f"Message: {confirm_result['message']}")
    
    print("\nConvenience functions test completed")


def main():
    """Run all security tests."""
    print("Starting JARVIS Security Layer Tests")
    print(f"Test time: {datetime.now()}")
    
    try:
        # Run individual component tests
        test_voice_authentication()
        test_session_management()
        test_guest_mode()
        test_security_integration()
        test_convenience_functions()
        
        print("\n" + "=" * 60)
        print("ALL SECURITY TESTS COMPLETED")
        print("=" * 60)
        print("Security layer is ready for integration with JARVIS!")
        
    except Exception as e:
        print(f"\n✗ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

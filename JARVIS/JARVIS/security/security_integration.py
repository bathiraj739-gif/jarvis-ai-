"""
Security integration module for JARVIS.

Integrates voice authentication, session management,
and provides unified security interface for the main application.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from .voice_auth import VoiceAuthenticator
from .session_manager import SessionManager


class SecurityManager:
    """Unified security management for JARVIS."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Initialize security components
        self.voice_auth = VoiceAuthenticator()
        self.session_manager = SessionManager()
        
        # Security state
        self.current_user_id = None
        self.current_session_id = None
        self._is_guest_mode = False
        
        self.logger.info("Security manager initialized")
    
    def initialize(self):
        """Initialize security system (for compatibility with main.py)."""
        self.logger.info("Security system initialization complete")
        return True
    
    def authenticate_voice(self, audio_data=None) -> Dict[str, Any]:
        """Authenticate user via voice and create session."""
        try:
            # Verify voice
            voice_result = self.voice_auth.verify_voice(audio_data)
            
            if voice_result['status'] != 'success':
                return voice_result
            
            # Create session based on authentication result
            if voice_result['authenticated']:
                # Authenticated user - create full session
                session_result = self.session_manager.create_session(
                    user_id=voice_result['user_id'],
                    ip_address='local',
                    user_agent='JARVIS-Voice'
                )
                
                if session_result['status'] == 'success':
                    self.current_user_id = voice_result['user_id']
                    self.current_session_id = session_result['session_id']
                    self._is_guest_mode = False
                    
                    return {
                        'status': 'success',
                        'authenticated': True,
                        'user_id': voice_result['user_id'],
                        'username': voice_result['username'],
                        'session_id': session_result['session_id'],
                        'confidence': voice_result['confidence'],
                        'message': f"Welcome back, {voice_result['username']}!"
                    }
                else:
                    return session_result
            else:
                # Unknown voice - create guest session
                session_result = self.session_manager.create_session(
                    user_id='guest',
                    ip_address='local',
                    user_agent='JARVIS-Guest'
                )
                
                if session_result['status'] == 'success':
                    self.current_user_id = 'guest'
                    self.current_session_id = session_result['session_id']
                    self._is_guest_mode = True
                    
                    return {
                        'status': 'success',
                        'authenticated': False,
                        'user_id': 'guest',
                        'username': 'Guest',
                        'session_id': session_result['session_id'],
                        'confidence': voice_result['confidence'],
                        'message': 'Voice not recognized. Guest mode activated with limited access.',
                        'guest_mode': True,
                        'allowed_commands': list(self.voice_auth.guest_allowed_commands)
                    }
                else:
                    return session_result
                    
        except Exception as e:
            self.logger.error(f"Error in voice authentication: {e}")
            return {
                'status': 'error',
                'message': f'Authentication failed: {str(e)}'
            }
    
    def validate_command_access(self, command: str) -> Dict[str, Any]:
        """Validate if current user can execute command."""
        try:
            command_lower = command.lower()
            
            # Check if user is authenticated
            if not self.is_authenticated():
                # Guest mode - check if command is allowed
                if self.voice_auth.is_command_allowed_for_guest(command):
                    return {
                        'status': 'allowed',
                        'requires_confirmation': False,
                        'guest_mode': True,
                        'message': 'Command allowed in guest mode'
                    }
                else:
                    return {
                        'status': 'denied',
                        'requires_confirmation': False,
                        'guest_mode': True,
                        'message': 'Command not available in guest mode. Please register your voice for full access.',
                        'suggestion': 'Say "JARVIS register my voice" to register your voiceprint.'
                    }
            else:
                # Authenticated user - check if command requires confirmation
                requires_confirmation = self.voice_auth.requires_voice_confirmation(command)
                
                if requires_confirmation:
                    return {
                        'status': 'confirmation_required',
                        'requires_confirmation': True,
                        'guest_mode': False,
                        'message': 'This is a sensitive action that requires voice confirmation.',
                        'action': command
                    }
                else:
                    return {
                        'status': 'allowed',
                        'requires_confirmation': False,
                        'guest_mode': False,
                        'message': 'Command access granted'
                    }
                    
        except Exception as e:
            self.logger.error(f"Error validating command access: {e}")
            return {
                'status': 'error',
                'message': f'Access validation failed: {str(e)}'
            }
    
    def request_voice_confirmation(self, action: str) -> Dict[str, Any]:
        """Request voice confirmation for sensitive action."""
        try:
            return self.voice_auth.request_voice_confirmation(action)
        except Exception as e:
            self.logger.error(f"Error requesting voice confirmation: {e}")
            return {
                'status': 'error',
                'message': f'Confirmation request failed: {str(e)}'
            }
    
    def register_voiceprint(self, username: str) -> Dict[str, Any]:
        """Register a new voiceprint."""
        try:
            return self.voice_auth.register_voiceprint(username)
        except Exception as e:
            self.logger.error(f"Error registering voiceprint: {e}")
            return {
                'status': 'error',
                'message': f'Voice registration failed: {str(e)}'
            }
    
    def is_authenticated(self) -> bool:
        """Check if current user is authenticated (not guest)."""
        return self.voice_auth.is_authenticated() and not self._is_guest_mode
    
    def is_guest_mode(self) -> bool:
        """Check if in guest mode."""
        return self._is_guest_mode
    
    def get_current_user(self) -> Optional[str]:
        """Get current authenticated user ID."""
        return self.current_user_id
    
    def get_session_info(self) -> Dict[str, Any]:
        """Get current session information."""
        session_info = self.session_manager.validate_session(
            self.current_session_id, 
            'local'
        ) if self.current_session_id else {'status': 'error', 'message': 'No active session'}
        
        voice_info = self.voice_auth.get_session_info()
        
        return {
            'session': session_info,
            'voice': voice_info,
            'guest_mode': self._is_guest_mode,
            'authenticated': self.is_authenticated()
        }
    
    def logout(self) -> Dict[str, Any]:
        """Logout current user."""
        try:
            if self.current_session_id:
                result = self.session_manager.destroy_session(
                    self.current_session_id,
                    'local'
                )
                
                # Clear security state
                self.current_user_id = None
                self.current_session_id = None
                self._is_guest_mode = False
                
                return result
            else:
                return {
                    'status': 'error',
                    'message': 'No active session to logout'
                }
                
        except Exception as e:
            self.logger.error(f"Error during logout: {e}")
            return {
                'status': 'error',
                'message': f'Logout failed: {str(e)}'
            }
    
    def get_security_statistics(self) -> Dict[str, Any]:
        """Get comprehensive security statistics."""
        try:
            session_stats = self.session_manager.get_statistics()
            voiceprints = self.voice_auth.list_voiceprints()
            
            return {
                'sessions': session_stats,
                'voiceprints': {
                    'total_registered': len(voiceprints),
                    'details': voiceprints
                },
                'current_state': {
                    'user_id': self.current_user_id,
                    'session_id': self.current_session_id,
                    'guest_mode': self._is_guest_mode,
                    'authenticated': self.is_authenticated()
                }
            }
        except Exception as e:
            self.logger.error(f"Error getting security statistics: {e}")
            return {
                'status': 'error',
                'message': f'Statistics retrieval failed: {str(e)}'
            }
    
    def cleanup(self):
        """Cleanup security resources."""
        try:
            self.voice_auth.cleanup()
            self.session_manager.cleanup()
            
            # Clear state
            self.current_user_id = None
            self.current_session_id = None
            self._is_guest_mode = False
            
            self.logger.info("Security manager cleaned up")
        except Exception as e:
            self.logger.error(f"Error during security cleanup: {e}")


# Global security manager instance
_security_manager = None


def get_security_manager() -> SecurityManager:
    """Get the global security manager instance."""
    global _security_manager
    if _security_manager is None:
        _security_manager = SecurityManager()
    return _security_manager


def authenticate_command(command: str, audio_data=None) -> Dict[str, Any]:
    """Convenience function to authenticate and validate command access."""
    security = get_security_manager()
    
    # Authenticate if not already authenticated
    if not security.is_authenticated():
        auth_result = security.authenticate_voice(audio_data)
        if auth_result['status'] != 'success':
            return auth_result
    
    # Validate command access
    return security.validate_command_access(command)


def confirm_sensitive_action(action: str) -> Dict[str, Any]:
    """Convenience function to request confirmation for sensitive actions."""
    security = get_security_manager()
    return security.request_voice_confirmation(action)

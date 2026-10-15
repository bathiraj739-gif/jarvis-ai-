"""
Session token management and API authentication for JARVIS.

Provides secure session management, API authentication,
rate limiting, and security monitoring.
"""

import json
import os
import logging
import time
import hashlib
import secrets
import threading
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict, deque
import jwt
from pathlib import Path


@dataclass
class APIToken:
    """Represents an API token."""
    token_id: str
    user_id: str
    token_hash: str
    permissions: List[str]
    created_at: datetime
    expires_at: datetime
    last_used: datetime
    usage_count: int
    max_usage: int
    rate_limit: int  # requests per minute
    ip_whitelist: List[str]
    is_active: bool


@dataclass
class Session:
    """Represents a user session."""
    session_id: str
    user_id: str
    token_id: Optional[str]
    ip_address: str
    user_agent: str
    created_at: datetime
    last_activity: datetime
    expires_at: datetime
    is_active: bool
    security_flags: Dict[str, Any]


@dataclass
class SecurityEvent:
    """Represents a security event."""
    event_id: str
    event_type: str  # login, logout, failed_auth, rate_limit, suspicious_activity
    user_id: Optional[str]
    ip_address: str
    timestamp: datetime
    details: Dict[str, Any]
    severity: str  # low, medium, high, critical


class SessionManager:
    """Manages sessions, tokens, and security for JARVIS."""
    
    def __init__(self, config_file: str = "security/session_config.json"):
        self.config_file = config_file
        self.sessions: Dict[str, Session] = {}
        self.api_tokens: Dict[str, APIToken] = {}
        self.security_events: List[SecurityEvent] = []
        self.rate_limit_tracker: Dict[str, deque] = defaultdict(deque)
        
        # Security settings
        self.session_timeout = 3600  # 1 hour
        self.token_expiry_days = 30
        self.max_sessions_per_user = 5
        self.max_tokens_per_user = 10
        self.rate_limit_window = 60  # seconds
        self.max_failed_attempts = 5
        self.lockout_duration = 900  # 15 minutes
        
        # Failed attempt tracking
        self.failed_attempts: Dict[str, List[datetime]] = defaultdict(list)
        self.locked_accounts: Dict[str, datetime] = {}
        
        # Thread safety
        self.lock = threading.RLock()
        self.logger = logging.getLogger(__name__)
        
        self._load_config()
        self._start_cleanup_thread()
    
    def _load_config(self):
        """Load configuration from file."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.session_timeout = config.get('session_timeout', self.session_timeout)
                    self.token_expiry_days = config.get('token_expiry_days', self.token_expiry_days)
                    self.max_sessions_per_user = config.get('max_sessions_per_user', self.max_sessions_per_user)
                    self.max_tokens_per_user = config.get('max_tokens_per_user', self.max_tokens_per_user)
                    self.max_failed_attempts = config.get('max_failed_attempts', self.max_failed_attempts)
                    self.lockout_duration = config.get('lockout_duration', self.lockout_duration)
                self.logger.info("Session configuration loaded")
            else:
                self._save_config()
        except Exception as e:
            self.logger.error(f"Error loading config: {e}")
    
    def _save_config(self):
        """Save configuration to file."""
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            config = {
                'session_timeout': self.session_timeout,
                'token_expiry_days': self.token_expiry_days,
                'max_sessions_per_user': self.max_sessions_per_user,
                'max_tokens_per_user': self.max_tokens_per_user,
                'max_failed_attempts': self.max_failed_attempts,
                'lockout_duration': self.lockout_duration
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving config: {e}")
    
    def _start_cleanup_thread(self):
        """Start background cleanup thread."""
        def cleanup():
            while True:
                try:
                    self._cleanup_expired_sessions()
                    self._cleanup_expired_tokens()
                    self._cleanup_failed_attempts()
                    time.sleep(300)  # Run every 5 minutes
                except Exception as e:
                    self.logger.error(f"Cleanup error: {e}")
        
        cleanup_thread = threading.Thread(target=cleanup, daemon=True)
        cleanup_thread.start()
        self.logger.info("Session cleanup thread started")
    
    def _generate_session_id(self) -> str:
        """Generate a secure session ID."""
        return secrets.token_urlsafe(32)
    
    def _generate_token_id(self) -> str:
        """Generate a secure token ID."""
        return secrets.token_urlsafe(16)
    
    def _hash_token(self, token: str) -> str:
        """Hash a token for storage."""
        return hashlib.sha256(token.encode()).hexdigest()
    
    def _is_account_locked(self, user_id: str) -> bool:
        """Check if account is locked."""
        if user_id in self.locked_accounts:
            lock_time = self.locked_accounts[user_id]
            if datetime.now() < lock_time:
                return True
            else:
                del self.locked_accounts[user_id]
        return False
    
    def _record_failed_attempt(self, user_id: str, ip_address: str):
        """Record a failed authentication attempt."""
        now = datetime.now()
        self.failed_attempts[user_id].append(now)
        
        # Keep only recent attempts
        cutoff = now - timedelta(hours=1)
        self.failed_attempts[user_id] = [
            attempt for attempt in self.failed_attempts[user_id] 
            if attempt > cutoff
        ]
        
        # Check if account should be locked
        if len(self.failed_attempts[user_id]) >= self.max_failed_attempts:
            self.locked_accounts[user_id] = now + timedelta(seconds=self.lockout_duration)
            self._log_security_event(
                'account_locked',
                user_id,
                ip_address,
                {'failed_attempts': len(self.failed_attempts[user_id])},
                'high'
            )
    
    def _log_security_event(self, event_type: str, user_id: Optional[str], 
                          ip_address: str, details: Dict[str, Any], 
                          severity: str = 'medium'):
        """Log a security event."""
        event = SecurityEvent(
            event_id=secrets.token_urlsafe(8),
            event_type=event_type,
            user_id=user_id,
            ip_address=ip_address,
            timestamp=datetime.now(),
            details=details,
            severity=severity
        )
        
        with self.lock:
            self.security_events.append(event)
            # Keep only last 1000 events
            if len(self.security_events) > 1000:
                self.security_events = self.security_events[-1000:]
    
    def _cleanup_expired_sessions(self):
        """Remove expired sessions."""
        now = datetime.now()
        expired_sessions = []
        
        with self.lock:
            for session_id, session in self.sessions.items():
                if now > session.expires_at:
                    expired_sessions.append(session_id)
            
            for session_id in expired_sessions:
                session = self.sessions[session_id]
                self._log_security_event(
                    'session_expired',
                    session.user_id,
                    session.ip_address,
                    {'session_duration': (now - session.created_at).total_seconds()},
                    'low'
                )
                del self.sessions[session_id]
        
        if expired_sessions:
            self.logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
    
    def _cleanup_expired_tokens(self):
        """Remove expired tokens."""
        now = datetime.now()
        expired_tokens = []
        
        with self.lock:
            for token_id, token in self.api_tokens.items():
                if now > token.expires_at:
                    expired_tokens.append(token_id)
            
            for token_id in expired_tokens:
                token = self.api_tokens[token_id]
                self._log_security_event(
                    'token_expired',
                    token.user_id,
                    'system',
                    {'token_id': token_id},
                    'medium'
                )
                del self.api_tokens[token_id]
        
        if expired_tokens:
            self.logger.info(f"Cleaned up {len(expired_tokens)} expired tokens")
    
    def _cleanup_failed_attempts(self):
        """Clean up old failed attempts."""
        cutoff = datetime.now() - timedelta(hours=24)
        
        with self.lock:
            for user_id in list(self.failed_attempts.keys()):
                self.failed_attempts[user_id] = [
                    attempt for attempt in self.failed_attempts[user_id]
                    if attempt > cutoff
                ]
                if not self.failed_attempts[user_id]:
                    del self.failed_attempts[user_id]
    
    def create_session(self, user_id: str, ip_address: str, 
                     user_agent: str, token_id: Optional[str] = None) -> Dict[str, Any]:
        """Create a new user session."""
        try:
            # Check if account is locked
            if self._is_account_locked(user_id):
                return {
                    'status': 'error',
                    'message': 'Account is temporarily locked due to failed attempts'
                }
            
            # Check session limits
            user_sessions = [
                s for s in self.sessions.values() 
                if s.user_id == user_id and s.is_active
            ]
            if len(user_sessions) >= self.max_sessions_per_user:
                return {
                    'status': 'error',
                    'message': f'Maximum sessions ({self.max_sessions_per_user}) exceeded'
                }
            
            # Create session
            session_id = self._generate_session_id()
            session = Session(
                session_id=session_id,
                user_id=user_id,
                token_id=token_id,
                ip_address=ip_address,
                user_agent=user_agent,
                created_at=datetime.now(),
                last_activity=datetime.now(),
                expires_at=datetime.now() + timedelta(seconds=self.session_timeout),
                is_active=True,
                security_flags={}
            )
            
            with self.lock:
                self.sessions[session_id] = session
            
            # Clear failed attempts on successful login
            if user_id in self.failed_attempts:
                del self.failed_attempts[user_id]
            
            self._log_security_event(
                'session_created',
                user_id,
                ip_address,
                {'session_id': session_id, 'token_id': token_id},
                'low'
            )
            
            self.logger.info(f"Session created for {user_id} from {ip_address}")
            return {
                'status': 'success',
                'session_id': session_id,
                'expires_at': session.expires_at.isoformat(),
                'message': 'Session created successfully'
            }
            
        except Exception as e:
            self.logger.error(f"Error creating session: {e}")
            return {
                'status': 'error',
                'message': f'Session creation failed: {str(e)}'
            }
    
    def validate_session(self, session_id: str, ip_address: str) -> Dict[str, Any]:
        """Validate a session."""
        try:
            with self.lock:
                if session_id not in self.sessions:
                    return {
                        'status': 'error',
                        'message': 'Invalid session'
                    }
                
                session = self.sessions[session_id]
                
                # Check if session is active
                if not session.is_active:
                    return {
                        'status': 'error',
                        'message': 'Session is inactive'
                    }
                
                # Check if session has expired
                if datetime.now() > session.expires_at:
                    session.is_active = False
                    return {
                        'status': 'error',
                        'message': 'Session has expired'
                    }
                
                # Check IP address (optional security)
                if session.ip_address != ip_address:
                    self._log_security_event(
                        'suspicious_ip',
                        session.user_id,
                        ip_address,
                        {'original_ip': session.ip_address, 'session_id': session_id},
                        'medium'
                    )
                    # Allow but log for security monitoring
                
                # Update last activity
                session.last_activity = datetime.now()
                session.expires_at = datetime.now() + timedelta(seconds=self.session_timeout)
                
                return {
                    'status': 'success',
                    'user_id': session.user_id,
                    'session_id': session_id,
                    'expires_at': session.expires_at.isoformat(),
                    'message': 'Session is valid'
                }
                
        except Exception as e:
            self.logger.error(f"Error validating session: {e}")
            return {
                'status': 'error',
                'message': f'Session validation failed: {str(e)}'
            }
    
    def destroy_session(self, session_id: str, ip_address: str) -> Dict[str, Any]:
        """Destroy a session."""
        try:
            with self.lock:
                if session_id not in self.sessions:
                    return {
                        'status': 'error',
                        'message': 'Session not found'
                    }
                
                session = self.sessions[session_id]
                session.is_active = False
                del self.sessions[session_id]
            
            self._log_security_event(
                'session_destroyed',
                session.user_id,
                ip_address,
                {'session_id': session_id},
                'low'
            )
            
            self.logger.info(f"Session destroyed for {session.user_id}")
            return {
                'status': 'success',
                'message': 'Session destroyed successfully'
            }
            
        except Exception as e:
            self.logger.error(f"Error destroying session: {e}")
            return {
                'status': 'error',
                'message': f'Session destruction failed: {str(e)}'
            }
    
    def generate_api_token(self, user_id: str, permissions: List[str], 
                         ip_whitelist: List[str] = None, 
                         max_usage: int = 1000, 
                         rate_limit: int = 60) -> Dict[str, Any]:
        """Generate an API token."""
        try:
            # Check token limits
            user_tokens = [
                t for t in self.api_tokens.values() 
                if t.user_id == user_id and t.is_active
            ]
            if len(user_tokens) >= self.max_tokens_per_user:
                return {
                    'status': 'error',
                    'message': f'Maximum tokens ({self.max_tokens_per_user}) exceeded'
                }
            
            # Generate token
            token_id = self._generate_token_id()
            token = secrets.token_urlsafe(32)
            token_hash = self._hash_token(token)
            
            api_token = APIToken(
                token_id=token_id,
                user_id=user_id,
                token_hash=token_hash,
                permissions=permissions,
                created_at=datetime.now(),
                expires_at=datetime.now() + timedelta(days=self.token_expiry_days),
                last_used=datetime.now(),
                usage_count=0,
                max_usage=max_usage,
                rate_limit=rate_limit,
                ip_whitelist=ip_whitelist or [],
                is_active=True
            )
            
            with self.lock:
                self.api_tokens[token_id] = api_token
            
            self._log_security_event(
                'token_created',
                user_id,
                'system',
                {'token_id': token_id, 'permissions': permissions},
                'medium'
            )
            
            self.logger.info(f"API token generated for {user_id}")
            return {
                'status': 'success',
                'token': token,
                'token_id': token_id,
                'expires_at': api_token.expires_at.isoformat(),
                'permissions': permissions,
                'message': 'API token generated successfully'
            }
            
        except Exception as e:
            self.logger.error(f"Error generating token: {e}")
            return {
                'status': 'error',
                'message': f'Token generation failed: {str(e)}'
            }
    
    def validate_api_token(self, token: str, ip_address: str, 
                       required_permission: str = None) -> Dict[str, Any]:
        """Validate an API token."""
        try:
            token_hash = self._hash_token(token)
            
            with self.lock:
                # Find token by hash
                api_token = None
                for t in self.api_tokens.values():
                    if t.token_hash == token_hash and t.is_active:
                        api_token = t
                        break
                
                if not api_token:
                    self._log_security_event(
                        'invalid_token',
                        None,
                        ip_address,
                        {'token_hash': token_hash},
                        'high'
                    )
                    return {
                        'status': 'error',
                        'message': 'Invalid token'
                    }
                
                # Check if token has expired
                if datetime.now() > api_token.expires_at:
                    api_token.is_active = False
                    return {
                        'status': 'error',
                        'message': 'Token has expired'
                    }
                
                # Check usage limit
                if api_token.usage_count >= api_token.max_usage:
                    return {
                        'status': 'error',
                        'message': 'Token usage limit exceeded'
                    }
                
                # Check IP whitelist
                if api_token.ip_whitelist and ip_address not in api_token.ip_whitelist:
                    self._log_security_event(
                        'unauthorized_ip',
                        api_token.user_id,
                        ip_address,
                        {'token_id': api_token.token_id},
                        'medium'
                    )
                    return {
                        'status': 'error',
                        'message': 'IP address not authorized'
                    }
                
                # Check permissions
                if required_permission and required_permission not in api_token.permissions:
                    return {
                        'status': 'error',
                        'message': f'Insufficient permissions. Required: {required_permission}'
                    }
                
                # Check rate limiting
                current_time = time.time()
                rate_key = f"{api_token.token_id}:{int(current_time / 60)}"
                
                if rate_key not in self.rate_limit_tracker:
                    self.rate_limit_tracker[rate_key] = deque()
                
                # Clean old entries
                cutoff_time = current_time - self.rate_limit_window
                while (self.rate_limit_tracker[rate_key] and 
                       self.rate_limit_tracker[rate_key][0] < cutoff_time):
                    self.rate_limit_tracker[rate_key].popleft()
                
                # Check rate limit
                if len(self.rate_limit_tracker[rate_key]) >= api_token.rate_limit:
                    self._log_security_event(
                        'rate_limit_exceeded',
                        api_token.user_id,
                        ip_address,
                        {'token_id': api_token.token_id},
                        'medium'
                    )
                    return {
                        'status': 'error',
                        'message': 'Rate limit exceeded'
                    }
                
                # Record usage
                self.rate_limit_tracker[rate_key].append(current_time)
                api_token.usage_count += 1
                api_token.last_used = datetime.now()
            
            return {
                'status': 'success',
                'user_id': api_token.user_id,
                'token_id': api_token.token_id,
                'permissions': api_token.permissions,
                'message': 'Token is valid'
            }
            
        except Exception as e:
            self.logger.error(f"Error validating token: {e}")
            return {
                'status': 'error',
                'message': f'Token validation failed: {str(e)}'
            }
    
    def revoke_token(self, token_id: str, user_id: str) -> Dict[str, Any]:
        """Revoke an API token."""
        try:
            with self.lock:
                if token_id not in self.api_tokens:
                    return {
                        'status': 'error',
                        'message': 'Token not found'
                    }
                
                token = self.api_tokens[token_id]
                if token.user_id != user_id:
                    return {
                        'status': 'error',
                        'message': 'Unauthorized to revoke this token'
                    }
                
                token.is_active = False
                del self.api_tokens[token_id]
            
            self._log_security_event(
                'token_revoked',
                user_id,
                'system',
                {'token_id': token_id},
                'medium'
            )
            
            self.logger.info(f"API token revoked for {user_id}")
            return {
                'status': 'success',
                'message': 'Token revoked successfully'
            }
            
        except Exception as e:
            self.logger.error(f"Error revoking token: {e}")
            return {
                'status': 'error',
                'message': f'Token revocation failed: {str(e)}'
            }
    
    def get_user_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all sessions for a user."""
        sessions = []
        with self.lock:
            for session in self.sessions.values():
                if session.user_id == user_id and session.is_active:
                    sessions.append({
                        'session_id': session.session_id,
                        'ip_address': session.ip_address,
                        'created_at': session.created_at.isoformat(),
                        'last_activity': session.last_activity.isoformat(),
                        'expires_at': session.expires_at.isoformat()
                    })
        return sessions
    
    def get_user_tokens(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all API tokens for a user."""
        tokens = []
        with self.lock:
            for token in self.api_tokens.values():
                if token.user_id == user_id and token.is_active:
                    tokens.append({
                        'token_id': token.token_id,
                        'permissions': token.permissions,
                        'created_at': token.created_at.isoformat(),
                        'expires_at': token.expires_at.isoformat(),
                        'usage_count': token.usage_count,
                        'max_usage': token.max_usage,
                        'rate_limit': token.rate_limit
                    })
        return tokens
    
    def get_security_events(self, user_id: str = None, 
                         event_type: str = None, 
                         limit: int = 100) -> List[Dict[str, Any]]:
        """Get security events."""
        events = []
        with self.lock:
            for event in self.security_events:
                if user_id and event.user_id != user_id:
                    continue
                if event_type and event.event_type != event_type:
                    continue
                events.append({
                    'event_id': event.event_id,
                    'event_type': event.event_type,
                    'user_id': event.user_id,
                    'ip_address': event.ip_address,
                    'timestamp': event.timestamp.isoformat(),
                    'details': event.details,
                    'severity': event.severity
                })
        
        # Sort by timestamp (newest first) and limit
        events.sort(key=lambda x: x['timestamp'], reverse=True)
        return events[:limit]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get session and security statistics."""
        with self.lock:
            active_sessions = len([s for s in self.sessions.values() if s.is_active])
            active_tokens = len([t for t in self.api_tokens.values() if t.is_active])
            
            # Recent events (last 24 hours)
            cutoff = datetime.now() - timedelta(hours=24)
            recent_events = [
                e for e in self.security_events 
                if e.timestamp > cutoff
            ]
            
            return {
                'active_sessions': active_sessions,
                'active_tokens': active_tokens,
                'locked_accounts': len(self.locked_accounts),
                'recent_events_24h': len(recent_events),
                'total_events': len(self.security_events),
                'failed_attempts': sum(len(attempts) for attempts in self.failed_attempts.values()),
                'rate_limit_active': len(self.rate_limit_tracker)
            }
    
    def cleanup(self):
        """Cleanup session manager resources."""
        try:
            with self.lock:
                # Deactivate all sessions
                for session in self.sessions.values():
                    session.is_active = False
                
                # Deactivate all tokens
                for token in self.api_tokens.values():
                    token.is_active = False
                
                self.sessions.clear()
                self.api_tokens.clear()
                self.security_events.clear()
                self.rate_limit_tracker.clear()
                self.failed_attempts.clear()
                self.locked_accounts.clear()
            
            self._save_config()
            self.logger.info("Session manager cleaned up")
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")


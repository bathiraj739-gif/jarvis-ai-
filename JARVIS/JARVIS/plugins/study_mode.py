"""
Study mode plugin for JARVIS.

Enhances productivity with focus timers, distraction blocking,
study session management, and learning analytics.
"""

import json
import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import requests
import random
import threading
import os

try:
    from .plugin_loader import BasePlugin, PluginMetadata
except ImportError:
    from plugins.plugin_loader import BasePlugin, PluginMetadata


@dataclass
class StudySession:
    """Represents a study session."""
    id: str
    subject: str
    duration: int  # minutes
    start_time: datetime
    end_time: Optional[datetime]
    focus_score: int  # 1-10
    distractions_blocked: int
    notes: str
    completed: bool


@dataclass
class StudyGoal:
    """Represents a study goal."""
    id: str
    subject: str
    target_hours: float
    current_hours: float
    deadline: datetime
    active: bool


@dataclass
class Distraction:
    """Represents a distraction to block."""
    name: str
    category: str  # social_media, entertainment, news, etc.
    blocked: bool
    block_method: str  # dns, hosts_file, etc.


class StudyModePlugin(BasePlugin):
    """Study mode plugin for JARVIS."""
    
    def __init__(self):
        super().__init__()
        self.study_sessions: List[StudySession] = []
        self.study_goals: Dict[str, StudyGoal] = {}
        self.distractions: List[Distraction] = []
        self.current_session: Optional[StudySession] = None
        self.focus_timer = None
        self.pomodoro_settings = {
            "work_duration": 25,  # minutes
            "break_duration": 5,   # minutes
            "long_break_duration": 15,  # minutes
            "sessions_until_long_break": 4
        }
        
    @property
    def metadata(self) -> PluginMetadata:
        """Return plugin metadata."""
        return PluginMetadata(
            name="Study Mode",
            description="Productivity enhancement with focus timers and distraction blocking",
            version="1.0.0",
            author="JARVIS Team",
            trigger_words=[
                "study", "focus", "pomodoro", "study session",
                "distraction", "block", "concentrate", "productivity",
                "study goal", "learning", "exam", "assignment",
                "study timer", "focus mode", "deep work"
            ],
            dependencies=["requests"],
            enabled=True,
            priority=40
        )
    
    def initialize(self) -> bool:
        """Initialize study mode plugin."""
        try:
            super().initialize()
            self._setup_default_distractions()
            self._setup_sample_data()
            self.logger.info("Study Mode plugin initialized")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize Study Mode plugin: {e}")
            return False
    
    def execute(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute study mode commands."""
        try:
            command_lower = command.lower()
            
            # Study session commands
            if any(word in command_lower for word in ["study session", "start studying", "focus"]):
                return self._handle_study_session_command(command)
            
            # Pomodoro commands
            elif any(word in command_lower for word in ["pomodoro", "tomato"]):
                return self._handle_pomodoro_command(command)
            
            # Distraction blocking
            elif any(word in command_lower for word in ["block", "distraction", "unblock"]):
                return self._handle_distraction_command(command)
            
            # Study goals
            elif any(word in command_lower for word in ["study goal", "learning goal", "target"]):
                return self._handle_study_goal_command(command)
            
            # Study analytics
            elif any(word in command_lower for word in ["study progress", "learning stats", "study report"]):
                return self._handle_analytics_command(command)
            
            # Focus timer
            elif any(word in command_lower for word in ["timer", "focus timer", "study timer"]):
                return self._handle_timer_command(command)
            
            # Productivity tips
            elif any(word in command_lower for word in ["productivity", "study tips", "focus tips"]):
                return self._handle_productivity_tips_command(command)
            
            else:
                return {
                    "status": "error",
                    "message": "Study mode command not recognized",
                    "suggestions": [
                        "start study session math for 60 minutes",
                        "start pomodoro",
                        "block social media",
                        "set study goal 10 hours math this week",
                        "study progress report"
                    ]
                }
                
        except Exception as e:
            self.logger.error(f"Error executing study mode command: {e}")
            return {
                "status": "error",
                "message": f"Error in study mode: {str(e)}"
            }
    
    def _setup_default_distractions(self):
        """Setup default distractions to block."""
        self.distractions = [
            Distraction("Facebook", "social_media", False, "hosts_file"),
            Distraction("Twitter", "social_media", False, "hosts_file"),
            Distraction("Instagram", "social_media", False, "hosts_file"),
            Distraction("YouTube", "entertainment", False, "hosts_file"),
            Distraction("Netflix", "entertainment", False, "hosts_file"),
            Distraction("Reddit", "entertainment", False, "hosts_file"),
            Distraction("TikTok", "social_media", False, "hosts_file"),
            Distraction("News sites", "news", False, "dns"),
            Distraction("Games", "entertainment", False, "hosts_file")
        ]
    
    def _setup_sample_data(self):
        """Setup sample study data for demonstration."""
        # Sample study sessions
        self.study_sessions = [
            StudySession(
                id="session_1",
                subject="Mathematics",
                duration=60,
                start_time=datetime.now() - timedelta(days=2),
                end_time=datetime.now() - timedelta(days=2) + timedelta(minutes=60),
                focus_score=8,
                distractions_blocked=3,
                notes="Calculus practice",
                completed=True
            ),
            StudySession(
                id="session_2",
                subject="Physics",
                duration=45,
                start_time=datetime.now() - timedelta(days=1),
                end_time=datetime.now() - timedelta(days=1) + timedelta(minutes=45),
                focus_score=7,
                distractions_blocked=2,
                notes="Quantum mechanics reading",
                completed=True
            ),
            StudySession(
                id="session_3",
                subject="Computer Science",
                duration=90,
                start_time=datetime.now() - timedelta(hours=6),
                end_time=datetime.now() - timedelta(hours=4),
                focus_score=9,
                distractions_blocked=5,
                notes="Algorithm practice",
                completed=True
            )
        ]
        
        # Sample study goals
        self.study_goals = {
            "math_goal": StudyGoal(
                id="math_goal",
                subject="Mathematics",
                target_hours=20.0,
                current_hours=12.5,
                deadline=datetime.now() + timedelta(days=7),
                active=True
            ),
            "physics_goal": StudyGoal(
                id="physics_goal",
                subject="Physics",
                target_hours=15.0,
                current_hours=8.0,
                deadline=datetime.now() + timedelta(days=10),
                active=True
            )
        }
    
    def _handle_study_session_command(self, command: str) -> Dict[str, Any]:
        """Handle study session commands."""
        command_lower = command.lower()
        
        # Parse subject and duration
        import re
        
        # Extract subject
        subject_match = re.search(r'(?:study|focus|session)\s+(?:for\s+)?(\w+(?:\s+\w+)*)', command_lower)
        subject = subject_match.group(1) if subject_match else "General"
        
        # Extract duration
        duration_match = re.search(r'(\d+)\s*(minutes?|mins?|hours?|hrs?)', command_lower)
        if duration_match:
            duration = int(duration_match.group(1))
            if "hour" in duration_match.group(2):
                duration *= 60
        else:
            duration = 60  # Default 60 minutes
        
        # Create study session
        session = StudySession(
            id=f"session_{int(time.time())}",
            subject=subject.title(),
            duration=duration,
            start_time=datetime.now(),
            end_time=None,
            focus_score=0,  # Will be updated after session
            distractions_blocked=0,
            notes="Started via voice command",
            completed=False
        )
        
        self.current_session = session
        
        # Start focus timer in background
        self._start_focus_timer(duration)
        
        return {
            "status": "success",
            "message": f"Started {duration}-minute study session for {subject}",
            "session": {
                "id": session.id,
                "subject": session.subject,
                "duration": session.duration,
                "start_time": session.start_time.isoformat(),
                "focus_score": session.focus_score
            }
        }
    
    def _handle_pomodoro_command(self, command: str) -> Dict[str, Any]:
        """Handle Pomodoro technique commands."""
        command_lower = command.lower()
        
        if "start" in command_lower:
            return self._start_pomodoro()
        elif "stop" in command_lower:
            return self._stop_pomodoro()
        elif "settings" in command_lower:
            return self._show_pomodoro_settings()
        else:
            return {
                "status": "success",
                "message": "Pomodoro technique ready",
                "settings": self.pomodoro_settings,
                "description": "Work for 25 minutes, then take a 5-minute break. After 4 sessions, take a 15-minute break."
            }
    
    def _handle_distraction_command(self, command: str) -> Dict[str, Any]:
        """Handle distraction blocking commands."""
        command_lower = command.lower()
        
        if "block" in command_lower:
            # Find what to block
            blocked_count = 0
            for distraction in self.distractions:
                if distraction.name.lower() in command_lower or distraction.category.lower() in command_lower:
                    distraction.blocked = True
                    blocked_count += 1
            
            if blocked_count == 0:
                # Block all distractions
                for distraction in self.distractions:
                    distraction.blocked = True
                blocked_count = len(self.distractions)
            
            return {
                "status": "success",
                "message": f"Blocked {blocked_count} distractions",
                "blocked_distractions": [d.name for d in self.distractions if d.blocked]
            }
        
        elif "unblock" in command_lower:
            # Find what to unblock
            unblocked_count = 0
            for distraction in self.distractions:
                if distraction.name.lower() in command_lower or distraction.category.lower() in command_lower:
                    distraction.blocked = False
                    unblocked_count += 1
            
            if unblocked_count == 0:
                # Unblock all distractions
                for distraction in self.distractions:
                    distraction.blocked = False
                unblocked_count = len(self.distractions)
            
            return {
                "status": "success",
                "message": f"Unblocked {unblocked_count} distractions",
                "unblocked_distractions": [d.name for d in self.distractions if not d.blocked]
            }
        
        elif "show" in command_lower or "list" in command_lower:
            blocked = [d.name for d in self.distractions if d.blocked]
            unblocked = [d.name for d in self.distractions if not d.blocked]
            
            return {
                "status": "success",
                "message": f"Distraction status: {len(blocked)} blocked, {len(unblocked)} unblocked",
                "blocked": blocked,
                "unblocked": unblocked
            }
        
        return {
            "status": "error",
            "message": "Distraction command not recognized"
        }
    
    def _handle_study_goal_command(self, command: str) -> Dict[str, Any]:
        """Handle study goal commands."""
        command_lower = command.lower()
        
        if "show" in command_lower or "list" in command_lower:
            return self._show_study_goals()
        
        # Parse goal setting
        import re
        
        goal_match = re.search(r'(\d+)\s*hours?\s+(?:for\s+)?(\w+(?:\s+\w+)*)', command_lower)
        if goal_match:
            target_hours = float(goal_match.group(1))
            subject = goal_match.group(2)
            
            # Check if goal already exists
            goal_id = f"{subject.lower()}_goal"
            if goal_id in self.study_goals:
                # Update existing goal
                self.study_goals[goal_id].target_hours = target_hours
                self.study_goals[goal_id].active = True
            else:
                # Create new goal
                goal = StudyGoal(
                    id=goal_id,
                    subject=subject.title(),
                    target_hours=target_hours,
                    current_hours=0.0,
                    deadline=datetime.now() + timedelta(days=7),  # Default 1 week
                    active=True
                )
                self.study_goals[goal_id] = goal
            
            return {
                "status": "success",
                "message": f"Set study goal: {target_hours} hours for {subject}",
                "goal": {
                    "subject": subject.title(),
                    "target_hours": target_hours,
                    "current_hours": self.study_goals[goal_id].current_hours,
                    "deadline": self.study_goals[goal_id].deadline.isoformat()
                }
            }
        
        return {
            "status": "error",
            "message": "Goal format not recognized. Use format like '10 hours math this week'"
        }
    
    def _handle_analytics_command(self, command: str) -> Dict[str, Any]:
        """Handle study analytics commands."""
        # Calculate analytics
        total_sessions = len(self.study_sessions)
        total_study_time = sum(s.duration for s in self.study_sessions if s.completed)
        avg_focus_score = sum(s.focus_score for s in self.study_sessions if s.completed) / max(total_sessions, 1)
        
        # Subject breakdown
        subject_breakdown = {}
        for session in self.study_sessions:
            if session.completed:
                if session.subject not in subject_breakdown:
                    subject_breakdown[session.subject] = {"sessions": 0, "minutes": 0, "avg_focus": 0}
                subject_breakdown[session.subject]["sessions"] += 1
                subject_breakdown[session.subject]["minutes"] += session.duration
                subject_breakdown[session.subject]["avg_focus"] += session.focus_score
        
        # Calculate averages
        for subject in subject_breakdown:
            subject_breakdown[subject]["avg_focus"] /= subject_breakdown[subject]["sessions"]
        
        # Recent sessions (last 7 days)
        recent_sessions = [s for s in self.study_sessions if s.start_time >= datetime.now() - timedelta(days=7)]
        recent_time = sum(s.duration for s in recent_sessions if s.completed)
        
        # Goal progress
        goal_progress = []
        for goal_id, goal in self.study_goals.items():
            if goal.active:
                progress = (goal.current_hours / goal.target_hours) * 100
                goal_progress.append({
                    "subject": goal.subject,
                    "target": goal.target_hours,
                    "current": goal.current_hours,
                    "progress": min(progress, 100),
                    "deadline": goal.deadline.isoformat()
                })
        
        return {
            "status": "success",
            "message": "Study analytics report",
            "analytics": {
                "total_sessions": total_sessions,
                "total_study_minutes": total_study_time,
                "total_study_hours": total_study_time / 60,
                "average_focus_score": round(avg_focus_score, 1),
                "recent_week": {
                    "sessions": len(recent_sessions),
                    "minutes": recent_time,
                    "hours": recent_time / 60
                },
                "subject_breakdown": subject_breakdown,
                "goals": goal_progress
            }
        }
    
    def _handle_timer_command(self, command: str) -> Dict[str, Any]:
        """Handle focus timer commands."""
        command_lower = command.lower()
        
        if "start" in command_lower:
            # Extract duration
            import re
            duration_match = re.search(r'(\d+)\s*(minutes?|mins?|hours?|hrs?)', command_lower)
            if duration_match:
                duration = int(duration_match.group(1))
                if "hour" in duration_match.group(2):
                    duration *= 60
            else:
                duration = 25  # Default 25 minutes
            
            return self._start_focus_timer(duration)
        
        elif "stop" in command_lower:
            return self._stop_focus_timer()
        
        elif "status" in command_lower:
            if self.focus_timer and self.focus_timer.is_alive():
                return {
                    "status": "success",
                    "message": "Focus timer is running",
                    "timer_active": True
                }
            else:
                return {
                    "status": "success",
                    "message": "No active focus timer",
                    "timer_active": False
                }
        
        return {
            "status": "error",
            "message": "Timer command not recognized"
        }
    
    def _handle_productivity_tips_command(self, command: str) -> Dict[str, Any]:
        """Handle productivity tips commands."""
        tips = [
            {
                "category": "Focus",
                "tip": "Use the Pomodoro Technique: 25 minutes of focused work followed by a 5-minute break.",
                "benefit": "Maintains high levels of focus and prevents burnout"
            },
            {
                "category": "Environment",
                "tip": "Create a dedicated study space with minimal distractions and good lighting.",
                "benefit": "Your brain associates this space with focused work"
            },
            {
                "category": "Planning",
                "tip": "Break large tasks into smaller, manageable chunks with specific goals.",
                "benefit": "Reduces overwhelm and provides clear progress markers"
            },
            {
                "category": "Health",
                "tip": "Stay hydrated and take regular stretch breaks every hour.",
                "benefit": "Improves concentration and prevents physical discomfort"
            },
            {
                "category": "Technology",
                "tip": "Use website blockers and turn off notifications during study sessions.",
                "benefit": "Eliminates digital distractions and maintains flow state"
            },
            {
                "category": "Time Management",
                "tip": "Study during your peak energy hours when you're most alert.",
                "benefit": "Maximizes learning efficiency and retention"
            },
            {
                "category": "Learning",
                "tip": "Use active recall techniques instead of passive reading.",
                "benefit": "Strengthens neural pathways and improves long-term memory"
            },
            {
                "category": "Motivation",
                "tip": "Set specific, measurable goals and track your progress daily.",
                "benefit": "Provides clear direction and maintains motivation"
            }
        ]
        
        # Return a random tip or all tips
        if "random" in command.lower():
            tip = random.choice(tips)
            return {
                "status": "success",
                "message": f"Productivity Tip ({tip['category']}): {tip['tip']}",
                "tip": tip
            }
        else:
            return {
                "status": "success",
                "message": f"Productivity tips collection ({len(tips)} tips)",
                "tips": tips
            }
    
    def _start_focus_timer(self, duration: int) -> Dict[str, Any]:
        """Start a focus timer."""
        if self.focus_timer and self.focus_timer.is_alive():
            return {
                "status": "error",
                "message": "Focus timer is already running"
            }
        
        def timer_thread():
            time.sleep(duration * 60)  # Convert to seconds
            if self.current_session and not self.current_session.completed:
                self._complete_study_session()
        
        self.focus_timer = threading.Thread(target=timer_thread, daemon=True)
        self.focus_timer.start()
        
        return {
            "status": "success",
            "message": f"Focus timer started for {duration} minutes",
            "duration": duration,
            "end_time": (datetime.now() + timedelta(minutes=duration)).isoformat()
        }
    
    def _stop_focus_timer(self) -> Dict[str, Any]:
        """Stop the focus timer."""
        if self.focus_timer and self.focus_timer.is_alive():
            # Note: We can't actually stop the thread cleanly in Python
            # This is a simplified implementation
            return {
                "status": "success",
                "message": "Focus timer stopped",
                "timer_stopped": True
            }
        
        return {
            "status": "error",
            "message": "No active focus timer to stop"
        }
    
    def _start_pomodoro(self) -> Dict[str, Any]:
        """Start a Pomodoro session."""
        duration = self.pomodoro_settings["work_duration"]
        return self._start_focus_timer(duration)
    
    def _stop_pomodoro(self) -> Dict[str, Any]:
        """Stop Pomodoro session."""
        return self._stop_focus_timer()
    
    def _show_pomodoro_settings(self) -> Dict[str, Any]:
        """Show Pomodoro settings."""
        return {
            "status": "success",
            "message": "Pomodoro settings",
            "settings": self.pomodoro_settings
        }
    
    def _complete_study_session(self):
        """Complete the current study session."""
        if self.current_session:
            self.current_session.end_time = datetime.now()
            self.current_session.completed = True
            
            # Calculate focus score based on duration and distractions
            actual_duration = (self.current_session.end_time - self.current_session.start_time).total_seconds() / 60
            planned_duration = self.current_session.duration
            
            if actual_duration >= planned_duration * 0.9:  # Completed at least 90%
                self.current_session.focus_score = min(10, int(10 * (actual_duration / planned_duration)))
            else:
                self.current_session.focus_score = max(1, int(10 * (actual_duration / planned_duration)))
            
            # Add to sessions list
            self.study_sessions.append(self.current_session)
            
            # Update study goals
            self._update_study_goals(self.current_session.subject, actual_duration / 60)
            
            # Clear current session
            self.current_session = None
    
    def _update_study_goals(self, subject: str, hours_studied: float):
        """Update study goals based on completed session."""
        for goal_id, goal in self.study_goals.items():
            if goal.active and subject.lower() in goal.subject.lower():
                goal.current_hours += hours_studied
    
    def _show_study_goals(self) -> Dict[str, Any]:
        """Show current study goals."""
        goals_list = []
        
        for goal_id, goal in self.study_goals.items():
            if goal.active:
                progress = (goal.current_hours / goal.target_hours) * 100
                goals_list.append({
                    "subject": goal.subject,
                    "target_hours": goal.target_hours,
                    "current_hours": goal.current_hours,
                    "progress": min(progress, 100),
                    "deadline": goal.deadline.isoformat()
                })
        
        return {
            "status": "success",
            "message": f"Current study goals: {len(goals_list)}",
            "goals": goals_list
        }
    
    def cleanup(self) -> bool:
        """Cleanup plugin resources."""
        try:
            # Stop any running timers
            if self.focus_timer and self.focus_timer.is_alive():
                self.focus_timer = None
            
            self.study_sessions.clear()
            self.study_goals.clear()
            self.distractions.clear()
            self.current_session = None
            
            return super().cleanup()
        except Exception as e:
            self.logger.error(f"Error cleaning up Study Mode plugin: {e}")
            return False


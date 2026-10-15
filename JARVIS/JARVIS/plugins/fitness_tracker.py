"""
Fitness tracking plugin for JARVIS.

Tracks fitness activities, workouts, health metrics,
and provides personalized fitness recommendations.
"""

import json
import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import requests
import random

try:
    from .plugin_loader import BasePlugin, PluginMetadata
except ImportError:
    from plugins.plugin_loader import BasePlugin, PluginMetadata


@dataclass
class Workout:
    """Represents a workout session."""
    id: str
    type: str  # cardio, strength, yoga, etc.
    name: str
    duration: int  # minutes
    calories_burned: int
    date: datetime
    intensity: str  # low, moderate, high
    notes: str


@dataclass
class HealthMetric:
    """Represents a health metric."""
    metric_type: str  # weight, heart_rate, steps, etc.
    value: float
    unit: str
    date: datetime
    notes: str


@dataclass
class FitnessGoal:
    """Represents a fitness goal."""
    goal_type: str  # weight_loss, muscle_gain, steps, etc.
    target_value: float
    current_value: float
    unit: str
    deadline: datetime
    active: bool


class FitnessTrackerPlugin(BasePlugin):
    """Fitness tracking plugin for JARVIS."""
    
    def __init__(self):
        super().__init__()
        self.workouts: List[Workout] = []
        self.health_metrics: Dict[str, List[HealthMetric]] = {}
        self.fitness_goals: Dict[str, FitnessGoal] = {}
        self.workout_types = {
            "running": {"calories_per_minute": 10, "intensity": "high"},
            "walking": {"calories_per_minute": 4, "intensity": "moderate"},
            "cycling": {"calories_per_minute": 8, "intensity": "moderate"},
            "swimming": {"calories_per_minute": 11, "intensity": "high"},
            "yoga": {"calories_per_minute": 3, "intensity": "low"},
            "weightlifting": {"calories_per_minute": 6, "intensity": "moderate"},
            "hiit": {"calories_per_minute": 12, "intensity": "high"},
            "dancing": {"calories_per_minute": 7, "intensity": "moderate"}
        }
        
    @property
    def metadata(self) -> PluginMetadata:
        """Return plugin metadata."""
        return PluginMetadata(
            name="Fitness Tracker",
            description="Track workouts, health metrics, and fitness goals",
            version="1.0.0",
            author="JARVIS Team",
            trigger_words=[
                "fitness", "workout", "exercise", "gym", "training",
                "steps", "calories", "weight", "heart rate", "health",
                "running", "walking", "cycling", "swimming", "yoga",
                "fitness goal", "workout plan", "fitness tracker"
            ],
            dependencies=["requests"],
            enabled=True,
            priority=30
        )
    
    def initialize(self) -> bool:
        """Initialize fitness tracker plugin."""
        try:
            super().initialize()
            self._setup_sample_data()
            self.logger.info("Fitness Tracker plugin initialized")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize Fitness Tracker plugin: {e}")
            return False
    
    def execute(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute fitness tracking commands."""
        try:
            command_lower = command.lower()
            
            # Workout logging
            if any(word in command_lower for word in ["workout", "exercise", "training", "gym"]):
                return self._handle_workout_command(command)
            
            # Health metrics
            elif any(word in command_lower for word in ["weight", "steps", "calories", "heart rate", "health"]):
                return self._handle_health_metric_command(command)
            
            # Fitness goals
            elif any(word in command_lower for word in ["goal", "target", "fitness goal"]):
                return self._handle_goal_command(command)
            
            # Fitness summary
            elif any(word in command_lower for word in ["summary", "progress", "stats", "fitness report"]):
                return self._handle_summary_command(command)
            
            # Workout recommendations
            elif any(word in command_lower for word in ["recommend", "suggest", "workout plan"]):
                return self._handle_recommendation_command(command)
            
            # Specific workout types
            elif any(workout in command_lower for workout in self.workout_types.keys()):
                return self._handle_specific_workout_command(command)
            
            else:
                return {
                    "status": "error",
                    "message": "Fitness command not recognized",
                    "suggestions": [
                        "log workout running for 30 minutes",
                        "track weight 70 kg",
                        "set fitness goal lose 5 kg",
                        "fitness summary",
                        "recommend workout for weight loss"
                    ]
                }
                
        except Exception as e:
            self.logger.error(f"Error executing fitness command: {e}")
            return {
                "status": "error",
                "message": f"Error tracking fitness: {str(e)}"
            }
    
    def _setup_sample_data(self):
        """Setup sample fitness data for demonstration."""
        # Sample workouts
        self.workouts = [
            Workout(
                id="workout_1",
                type="running",
                name="Morning Run",
                duration=30,
                calories_burned=300,
                date=datetime.now() - timedelta(days=1),
                intensity="moderate",
                notes="Felt good, maintained steady pace"
            ),
            Workout(
                id="workout_2",
                type="weightlifting",
                name="Upper Body Workout",
                duration=45,
                calories_burned=270,
                date=datetime.now() - timedelta(days=2),
                intensity="moderate",
                notes="Focus on chest and arms"
            ),
            Workout(
                id="workout_3",
                type="yoga",
                name="Evening Yoga",
                duration=20,
                calories_burned=60,
                date=datetime.now() - timedelta(days=3),
                intensity="low",
                notes="Relaxing session"
            )
        ]
        
        # Sample health metrics
        self.health_metrics = {
            "weight": [
                HealthMetric("weight", 72.5, "kg", datetime.now() - timedelta(days=7), "Morning weight"),
                HealthMetric("weight", 72.2, "kg", datetime.now() - timedelta(days=3), "After workout"),
                HealthMetric("weight", 71.8, "kg", datetime.now() - timedelta(days=1), "Morning weight")
            ],
            "steps": [
                HealthMetric("steps", 8500, "count", datetime.now() - timedelta(days=3), "Normal day"),
                HealthMetric("steps", 12000, "count", datetime.now() - timedelta(days=2), "Active day"),
                HealthMetric("steps", 6500, "count", datetime.now() - timedelta(days=1), "Rest day")
            ],
            "heart_rate": [
                HealthMetric("heart_rate", 72, "bpm", datetime.now() - timedelta(days=2), "Resting"),
                HealthMetric("heart_rate", 145, "bpm", datetime.now() - timedelta(days=1), "During workout")
            ]
        }
        
        # Sample fitness goals
        self.fitness_goals = {
            "weight_loss": FitnessGoal(
                goal_type="weight_loss",
                target_value=70.0,
                current_value=71.8,
                unit="kg",
                deadline=datetime.now() + timedelta(days=30),
                active=True
            ),
            "steps_daily": FitnessGoal(
                goal_type="steps_daily",
                target_value=10000.0,
                current_value=8500.0,
                unit="steps",
                deadline=datetime.now() + timedelta(days=1),
                active=True
            )
        }
    
    def _handle_workout_command(self, command: str) -> Dict[str, Any]:
        """Handle workout logging commands."""
        command_lower = command.lower()
        
        # Parse workout details
        import re
        
        # Find workout type
        workout_type = None
        for wtype in self.workout_types.keys():
            if wtype in command_lower:
                workout_type = wtype
                break
        
        # Extract duration
        duration_match = re.search(r'(\d+)\s*(minutes?|mins?|hours?|hrs?)', command_lower)
        if not duration_match:
            return {
                "status": "error",
                "message": "Workout duration not specified"
            }
        
        duration = int(duration_match.group(1))
        if "hour" in duration_match.group(2):
            duration *= 60
        
        # Calculate calories
        if workout_type:
            calories_per_minute = self.workout_types[workout_type]["calories_per_minute"]
            calories_burned = int(duration * calories_per_minute)
            intensity = self.workout_types[workout_type]["intensity"]
        else:
            # Default values
            calories_burned = int(duration * 7)  # Average calories per minute
            intensity = "moderate"
            workout_type = "general"
        
        # Create workout
        workout = Workout(
            id=f"workout_{int(time.time())}",
            type=workout_type,
            name=f"{workout_type.title()} Session",
            duration=duration,
            calories_burned=calories_burned,
            date=datetime.now(),
            intensity=intensity,
            notes="Logged via voice command"
        )
        
        self.workouts.append(workout)
        
        return {
            "status": "success",
            "message": f"Logged {duration}-minute {workout_type} workout. Calories burned: {calories_burned}",
            "workout": {
                "type": workout_type,
                "duration": duration,
                "calories_burned": calories_burned,
                "intensity": intensity,
                "date": workout.date.isoformat()
            }
        }
    
    def _handle_health_metric_command(self, command: str) -> Dict[str, Any]:
        """Handle health metric tracking commands."""
        command_lower = command.lower()
        
        # Parse metric type and value
        import re
        
        metric_patterns = {
            "weight": r'weight\s+(\d+\.?\d*)\s*(kg|lbs|pounds?)',
            "steps": r'steps\s+(\d+)',
            "heart_rate": r'heart rate\s+(\d+)\s*(bpm)?',
            "calories": r'calories?\s+(\d+)'
        }
        
        for metric_type, pattern in metric_patterns.items():
            match = re.search(pattern, command_lower)
            if match:
                value = float(match.group(1))
                unit = match.group(2) if len(match.groups()) > 1 else self._get_default_unit(metric_type)
                
                # Create health metric
                metric = HealthMetric(
                    metric_type=metric_type,
                    value=value,
                    unit=unit,
                    date=datetime.now(),
                    notes="Logged via voice command"
                )
                
                if metric_type not in self.health_metrics:
                    self.health_metrics[metric_type] = []
                
                self.health_metrics[metric_type].append(metric)
                
                # Update goals if applicable
                self._update_goals_progress(metric_type, value)
                
                return {
                    "status": "success",
                    "message": f"Logged {metric_type}: {value} {unit}",
                    "metric": {
                        "type": metric_type,
                        "value": value,
                        "unit": unit,
                        "date": metric.date.isoformat()
                    }
                }
        
        # If no specific metric found, show recent metrics
        return self._show_recent_metrics()
    
    def _handle_goal_command(self, command: str) -> Dict[str, Any]:
        """Handle fitness goal commands."""
        command_lower = command.lower()
        
        if "show" in command_lower or "list" in command_lower:
            return self._show_goals()
        
        # Parse goal setting
        import re
        
        goal_patterns = {
            "weight_loss": r'(lose|reduce)\s+(\d+\.?\d*)\s*(kg|lbs|pounds?)',
            "weight_gain": r'(gain|add)\s+(\d+\.?\d*)\s*(kg|lbs|pounds?)',
            "steps_daily": r'(\d+)\s*steps?\s+(daily|per day)',
            "workout_weekly": r'(\d+)\s+workouts?\s+(weekly|per week)'
        }
        
        for goal_type, pattern in goal_patterns.items():
            match = re.search(pattern, command_lower)
            if match:
                if goal_type in ["weight_loss", "weight_gain"]:
                    target_value = float(match.group(2))
                    unit = match.group(3)
                    current_value = self._get_current_weight()
                    if current_value is None:
                        return {
                            "status": "error",
                            "message": "No current weight data available"
                        }
                    
                    if goal_type == "weight_loss":
                        target_value = current_value - target_value
                    else:
                        target_value = current_value + target_value
                    
                    deadline = datetime.now() + timedelta(days=30)  # Default 30 days
                    
                elif goal_type == "steps_daily":
                    target_value = float(match.group(1))
                    unit = "steps"
                    current_value = self._get_average_steps()
                    deadline = datetime.now() + timedelta(days=1)
                    
                elif goal_type == "workout_weekly":
                    target_value = float(match.group(1))
                    unit = "workouts"
                    current_value = self._get_weekly_workouts()
                    deadline = datetime.now() + timedelta(days=7)
                
                # Create goal
                goal = FitnessGoal(
                    goal_type=goal_type,
                    target_value=target_value,
                    current_value=current_value,
                    unit=unit,
                    deadline=deadline,
                    active=True
                )
                
                self.fitness_goals[goal_type] = goal
                
                return {
                    "status": "success",
                    "message": f"Set {goal_type.replace('_', ' ')} goal: {target_value} {unit}",
                    "goal": {
                        "type": goal_type,
                        "target_value": target_value,
                        "current_value": current_value,
                        "unit": unit,
                        "deadline": deadline.isoformat()
                    }
                }
        
        return {
            "status": "error",
            "message": "Goal format not recognized. Use format like 'lose 5 kg' or '10000 steps daily'"
        }
    
    def _handle_summary_command(self, command: str) -> Dict[str, Any]:
        """Handle fitness summary commands."""
        # Calculate summary stats
        total_workouts = len(self.workouts)
        total_calories = sum(w.calories_burned for w in self.workouts)
        total_duration = sum(w.duration for w in self.workouts)
        
        # Recent workouts (last 7 days)
        recent_workouts = [w for w in self.workouts if w.date >= datetime.now() - timedelta(days=7)]
        recent_calories = sum(w.calories_burned for w in recent_workouts)
        recent_duration = sum(w.duration for w in recent_workouts)
        
        # Goal progress
        goal_progress = []
        for goal_type, goal in self.fitness_goals.items():
            if goal.active:
                progress = (goal.current_value / goal.target_value) * 100
                goal_progress.append({
                    "type": goal_type,
                    "target": goal.target_value,
                    "current": goal.current_value,
                    "progress": min(progress, 100),
                    "unit": goal.unit
                })
        
        return {
            "status": "success",
            "message": "Fitness summary report",
            "summary": {
                "total_workouts": total_workouts,
                "total_calories_burned": total_calories,
                "total_duration_minutes": total_duration,
                "recent_week": {
                    "workouts": len(recent_workouts),
                    "calories_burned": recent_calories,
                    "duration_minutes": recent_duration
                },
                "goals": goal_progress
            }
        }
    
    def _handle_recommendation_command(self, command: str) -> Dict[str, Any]:
        """Handle workout recommendation commands."""
        command_lower = command.lower()
        
        # Determine recommendation type
        if "weight loss" in command_lower:
            recommendations = self._get_weight_loss_recommendations()
        elif "muscle gain" in command_lower or "strength" in command_lower:
            recommendations = self._get_strength_recommendations()
        elif "cardio" in command_lower or "endurance" in command_lower:
            recommendations = self._get_cardio_recommendations()
        elif "flexibility" in command_lower or "yoga" in command_lower:
            recommendations = self._get_flexibility_recommendations()
        else:
            recommendations = self._get_general_recommendations()
        
        return {
            "status": "success",
            "message": "Personalized workout recommendations",
            "recommendations": recommendations
        }
    
    def _handle_specific_workout_command(self, command: str) -> Dict[str, Any]:
        """Handle specific workout type commands."""
        command_lower = command.lower()
        
        for workout_type in self.workout_types.keys():
            if workout_type in command_lower:
                # Get workout info
                workout_info = self.workout_types[workout_type]
                
                # Check if it's a logging command
                if any(word in command_lower for word in ["log", "track", "did", "completed"]):
                    return self._handle_workout_command(command)
                else:
                    # Provide workout information
                    return {
                        "status": "success",
                        "message": f"{workout_type.title()} workout information",
                        "workout_info": {
                            "type": workout_type,
                            "calories_per_minute": workout_info["calories_per_minute"],
                            "intensity": workout_info["intensity"],
                            "sample_duration": 30,
                            "estimated_calories": 30 * workout_info["calories_per_minute"]
                        }
                    }
        
        return {
            "status": "error",
            "message": "Workout type not recognized"
        }
    
    def _get_default_unit(self, metric_type: str) -> str:
        """Get default unit for metric type."""
        units = {
            "weight": "kg",
            "steps": "count",
            "heart_rate": "bpm",
            "calories": "kcal"
        }
        return units.get(metric_type, "")
    
    def _get_current_weight(self) -> Optional[float]:
        """Get most recent weight measurement."""
        if "weight" in self.health_metrics and self.health_metrics["weight"]:
            return self.health_metrics["weight"][-1].value
        return None
    
    def _get_average_steps(self) -> float:
        """Get average daily steps."""
        if "steps" in self.health_metrics and self.health_metrics["steps"]:
            steps = [m.value for m in self.health_metrics["steps"]]
            return sum(steps) / len(steps)
        return 0.0
    
    def _get_weekly_workouts(self) -> float:
        """Get workouts in the last week."""
        recent_workouts = [w for w in self.workouts if w.date >= datetime.now() - timedelta(days=7)]
        return len(recent_workouts)
    
    def _update_goals_progress(self, metric_type: str, value: float):
        """Update goal progress based on new metric."""
        if metric_type == "weight" and "weight_loss" in self.fitness_goals:
            self.fitness_goals["weight_loss"].current_value = value
        elif metric_type == "steps" and "steps_daily" in self.fitness_goals:
            self.fitness_goals["steps_daily"].current_value = value
    
    def _show_recent_metrics(self) -> Dict[str, Any]:
        """Show recent health metrics."""
        recent_metrics = {}
        
        for metric_type, metrics in self.health_metrics.items():
            if metrics:
                recent = metrics[-5:]  # Last 5 measurements
                recent_metrics[metric_type] = [
                    {
                        "value": m.value,
                        "unit": m.unit,
                        "date": m.date.isoformat(),
                        "notes": m.notes
                    }
                    for m in recent
                ]
        
        return {
            "status": "success",
            "message": "Recent health metrics",
            "metrics": recent_metrics
        }
    
    def _show_goals(self) -> Dict[str, Any]:
        """Show current fitness goals."""
        goals_list = []
        
        for goal_type, goal in self.fitness_goals.items():
            if goal.active:
                progress = (goal.current_value / goal.target_value) * 100
                goals_list.append({
                    "type": goal_type,
                    "target": goal.target_value,
                    "current": goal.current_value,
                    "progress": min(progress, 100),
                    "unit": goal.unit,
                    "deadline": goal.deadline.isoformat()
                })
        
        return {
            "status": "success",
            "message": f"Current fitness goals: {len(goals_list)}",
            "goals": goals_list
        }
    
    def _get_weight_loss_recommendations(self) -> List[Dict[str, Any]]:
        """Get weight loss workout recommendations."""
        return [
            {
                "type": "HIIT",
                "duration": 30,
                "frequency": "3-4 times per week",
                "description": "High-intensity interval training for maximum calorie burn"
            },
            {
                "type": "Running",
                "duration": 45,
                "frequency": "4-5 times per week",
                "description": "Steady-state cardio for fat burning"
            },
            {
                "type": "Circuit Training",
                "duration": 40,
                "frequency": "3 times per week",
                "description": "Combine strength and cardio for optimal results"
            }
        ]
    
    def _get_strength_recommendations(self) -> List[Dict[str, Any]]:
        """Get strength training recommendations."""
        return [
            {
                "type": "Weightlifting",
                "duration": 60,
                "frequency": "4-5 times per week",
                "description": "Focus on compound movements for muscle growth"
            },
            {
                "type": "Progressive Overload",
                "duration": 45,
                "frequency": "3-4 times per week",
                "description": "Gradually increase weight for continuous gains"
            },
            {
                "type": "Resistance Training",
                "duration": 50,
                "frequency": "4 times per week",
                "description": "Include both free weights and machines"
            }
        ]
    
    def _get_cardio_recommendations(self) -> List[Dict[str, Any]]:
        """Get cardio workout recommendations."""
        return [
            {
                "type": "Running",
                "duration": 30-60,
                "frequency": "5 times per week",
                "description": "Mix steady-state and interval training"
            },
            {
                "type": "Cycling",
                "duration": 45,
                "frequency": "3-4 times per week",
                "description": "Low-impact cardio option"
            },
            {
                "type": "Swimming",
                "duration": 40,
                "frequency": "3 times per week",
                "description": "Full-body cardio workout"
            }
        ]
    
    def _get_flexibility_recommendations(self) -> List[Dict[str, Any]]:
        """Get flexibility and mobility recommendations."""
        return [
            {
                "type": "Yoga",
                "duration": 30-60,
                "frequency": "Daily",
                "description": "Improve flexibility and reduce stress"
            },
            {
                "type": "Stretching",
                "duration": 15-20,
                "frequency": "Daily",
                "description": "Dynamic stretching before workouts, static after"
            },
            {
                "type": "Pilates",
                "duration": 45,
                "frequency": "3 times per week",
                "description": "Core strength and flexibility"
            }
        ]
    
    def _get_general_recommendations(self) -> List[Dict[str, Any]]:
        """Get general fitness recommendations."""
        return [
            {
                "type": "Balanced Routine",
                "duration": 45,
                "frequency": "4-5 times per week",
                "description": "Mix cardio, strength, and flexibility training"
            },
            {
                "type": "Cross-Training",
                "duration": 30-60,
                "frequency": "Vary activities",
                "description": "Prevent boredom and work different muscle groups"
            },
            {
                "type": "Active Recovery",
                "duration": 20-30,
                "frequency": "2-3 times per week",
                "description": "Light activities on rest days"
            }
        ]
    
    def cleanup(self) -> bool:
        """Cleanup plugin resources."""
        try:
            self.workouts.clear()
            self.health_metrics.clear()
            self.fitness_goals.clear()
            return super().cleanup()
        except Exception as e:
            self.logger.error(f"Error cleaning up Fitness Tracker plugin: {e}")
            return False


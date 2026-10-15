"""
Smart Home plugin for JARVIS.

Controls smart home devices including lights, thermostat, security cameras,
door locks, and other IoT devices through various protocols.
"""

import json
import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import requests
import random

try:
    from .plugin_loader import BasePlugin, PluginMetadata
except ImportError:
    from plugins.plugin_loader import BasePlugin, PluginMetadata


@dataclass
class SmartDevice:
    """Represents a smart home device."""
    id: str
    name: str
    type: str  # light, thermostat, camera, lock, sensor, etc.
    room: str
    status: str  # online, offline
    state: Dict[str, Any]
    capabilities: List[str]


class SmartHomePlugin(BasePlugin):
    """Smart home automation plugin for JARVIS."""
    
    def __init__(self):
        super().__init__()
        self.devices: Dict[str, SmartDevice] = {}
        self.rooms = ["living_room", "bedroom", "kitchen", "bathroom", "office"]
        self.scenes = {}
        self.automations = []
        
    @property
    def metadata(self) -> PluginMetadata:
        """Return plugin metadata."""
        return PluginMetadata(
            name="Smart Home",
            description="Control smart home devices, lights, thermostat, security systems",
            version="1.0.0",
            author="JARVIS Team",
            trigger_words=[
                "lights", "light", "turn on", "turn off", "dim", "brighten",
                "thermostat", "temperature", "heat", "cool", "fan",
                "lock", "unlock", "door", "garage", "security",
                "camera", "cameras", "security camera",
                "smart home", "devices", "automation", "scene"
            ],
            dependencies=["requests"],
            enabled=True,
            priority=10
        )
    
    def initialize(self) -> bool:
        """Initialize the smart home plugin."""
        try:
            super().initialize()
            self._setup_mock_devices()
            self._setup_default_scenes()
            self.logger.info("Smart Home plugin initialized with mock devices")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize Smart Home plugin: {e}")
            return False
    
    def execute(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute smart home commands."""
        try:
            command_lower = command.lower()
            
            # Light controls
            if any(word in command_lower for word in ["light", "lights"]):
                return self._handle_light_command(command)
            
            # Thermostat controls
            elif any(word in command_lower for word in ["thermostat", "temperature", "heat", "cool"]):
                return self._handle_thermostat_command(command)
            
            # Security controls
            elif any(word in command_lower for word in ["lock", "unlock", "door", "garage", "security"]):
                return self._handle_security_command(command)
            
            # Camera controls
            elif any(word in command_lower for word in ["camera", "cameras"]):
                return self._handle_camera_command(command)
            
            # Device status
            elif any(word in command_lower for word in ["devices", "status"]):
                return self._handle_device_status_command(command)
            
            # Scene controls
            elif "scene" in command_lower:
                return self._handle_scene_command(command)
            
            # Room controls
            elif any(room in command_lower for room in self.rooms):
                return self._handle_room_command(command)
            
            else:
                return {
                    "status": "error",
                    "message": "Smart home command not recognized",
                    "suggestions": [
                        "turn on living room lights",
                        "set temperature to 72 degrees",
                        "lock front door",
                        "show camera feed",
                        "activate movie scene"
                    ]
                }
                
        except Exception as e:
            self.logger.error(f"Error executing smart home command: {e}")
            return {
                "status": "error",
                "message": f"Error controlling smart home: {str(e)}"
            }
    
    def _setup_mock_devices(self):
        """Setup mock smart devices for demonstration."""
        # Lights
        for room in self.rooms:
            for i in range(2):  # 2 lights per room
                device_id = f"light_{room}_{i+1}"
                self.devices[device_id] = SmartDevice(
                    id=device_id,
                    name=f"{room.replace('_', ' ').title()} Light {i+1}",
                    type="light",
                    room=room,
                    status="online",
                    state={"on": False, "brightness": 100, "color": "#FFFFFF"},
                    capabilities=["on_off", "dimming", "color"]
                )
        
        # Thermostat
        self.devices["main_thermostat"] = SmartDevice(
            id="main_thermostat",
            name="Main Thermostat",
            type="thermostat",
            room="living_room",
            status="online",
            state={"temperature": 72, "target_temp": 72, "mode": "auto", "fan": "auto"},
            capabilities=["temperature_control", "mode_control", "fan_control"]
        )
        
        # Door locks
        self.devices["front_door"] = SmartDevice(
            id="front_door",
            name="Front Door",
            type="lock",
            room="entrance",
            status="online",
            state={"locked": True, "battery": 85},
            capabilities=["lock_unlock", "battery_monitor"]
        )
        
        self.devices["garage_door"] = SmartDevice(
            id="garage_door",
            name="Garage Door",
            type="garage",
            room="garage",
            status="online",
            state={"closed": True},
            capabilities=["open_close"]
        )
        
        # Security cameras
        for room in ["front_door", "backyard", "living_room"]:
            device_id = f"camera_{room}"
            self.devices[device_id] = SmartDevice(
                id=device_id,
                name=f"{room.replace('_', ' ').title()} Camera",
                type="camera",
                room=room,
                status="online",
                state={"recording": False, "motion_detected": False, "night_vision": True},
                capabilities=["recording", "motion_detection", "night_vision"]
            )
        
        # Sensors
        self.devices["motion_sensor_living_room"] = SmartDevice(
            id="motion_sensor_living_room",
            name="Living Room Motion Sensor",
            type="motion_sensor",
            room="living_room",
            status="online",
            state={"motion": False, "battery": 90},
            capabilities=["motion_detection", "battery_monitor"]
        )
    
    def _setup_default_scenes(self):
        """Setup default smart home scenes."""
        self.scenes = {
            "movie": {
                "name": "Movie Time",
                "description": "Dim lights and set comfortable temperature",
                "actions": [
                    {"device": "light_living_room_1", "state": {"on": True, "brightness": 20}},
                    {"device": "light_living_room_2", "state": {"on": True, "brightness": 20}},
                    {"device": "main_thermostat", "state": {"target_temp": 70}}
                ]
            },
            "goodnight": {
                "name": "Goodnight",
                "description": "Turn off all lights and lock doors",
                "actions": [
                    {"device": "*", "type": "lights", "state": {"on": False}},
                    {"device": "front_door", "state": {"locked": True}},
                    {"device": "garage_door", "state": {"closed": True}}
                ]
            },
            "morning": {
                "name": "Good Morning",
                "description": "Turn on lights and set daytime temperature",
                "actions": [
                    {"device": "light_bedroom_1", "state": {"on": True, "brightness": 80}},
                    {"device": "light_kitchen_1", "state": {"on": True, "brightness": 100}},
                    {"device": "main_thermostat", "state": {"target_temp": 72}}
                ]
            },
            "away": {
                "name": "Away Mode",
                "description": "Security mode when leaving home",
                "actions": [
                    {"device": "*", "type": "lights", "state": {"on": False}},
                    {"device": "front_door", "state": {"locked": True}},
                    {"device": "garage_door", "state": {"closed": True}},
                    {"device": "*", "type": "cameras", "state": {"recording": True}}
                ]
            }
        }
    
    def _handle_light_command(self, command: str) -> Dict[str, Any]:
        """Handle light control commands."""
        command_lower = command.lower()
        
        # Parse room
        room = None
        for r in self.rooms:
            if r in command_lower:
                room = r
                break
        
        # Parse action
        if "turn on" in command_lower or "on" in command_lower:
            action = "on"
        elif "turn off" in command_lower or "off" in command_lower:
            action = "off"
        elif "dim" in command_lower:
            action = "dim"
        elif "brighten" in command_lower or "bright" in command_lower:
            action = "brighten"
        else:
            action = "toggle"
        
        # Execute action
        affected_devices = []
        for device_id, device in self.devices.items():
            if device.type == "light" and (room is None or device.room == room):
                if action == "on":
                    device.state["on"] = True
                elif action == "off":
                    device.state["on"] = False
                elif action == "dim":
                    device.state["brightness"] = max(10, device.state["brightness"] - 30)
                    device.state["on"] = True
                elif action == "brighten":
                    device.state["brightness"] = min(100, device.state["brightness"] + 30)
                    device.state["on"] = True
                else:  # toggle
                    device.state["on"] = not device.state["on"]
                
                affected_devices.append({
                    "name": device.name,
                    "room": device.room,
                    "state": device.state
                })
        
        return {
            "status": "success",
            "message": f"Lights {action}ed" + (f" in {room.replace('_', ' ')}" if room else ""),
            "affected_devices": affected_devices,
            "action": action,
            "room": room
        }
    
    def _handle_thermostat_command(self, command: str) -> Dict[str, Any]:
        """Handle thermostat control commands."""
        command_lower = command.lower()
        thermostat = self.devices.get("main_thermostat")
        
        if not thermostat:
            return {
                "status": "error",
                "message": "Thermostat not found"
            }
        
        # Parse temperature
        import re
        temp_match = re.search(r'(\d+)\s*degrees?', command_lower)
        if temp_match:
            target_temp = int(temp_match.group(1))
            thermostat.state["target_temp"] = target_temp
            message = f"Temperature set to {target_temp}°F"
        elif "heat" in command_lower:
            thermostat.state["mode"] = "heat"
            message = "Thermostat set to heat mode"
        elif "cool" in command_lower:
            thermostat.state["mode"] = "cool"
            message = "Thermostat set to cool mode"
        elif "auto" in command_lower:
            thermostat.state["mode"] = "auto"
            message = "Thermostat set to auto mode"
        elif "fan on" in command_lower:
            thermostat.state["fan"] = "on"
            message = "Thermostat fan turned on"
        elif "fan auto" in command_lower:
            thermostat.state["fan"] = "auto"
            message = "Thermostat fan set to auto"
        else:
            # Return current status
            return {
                "status": "success",
                "message": f"Current temperature is {thermostat.state['temperature']}°F, target is {thermostat.state['target_temp']}°F",
                "current_state": thermostat.state
            }
        
        return {
            "status": "success",
            "message": message,
            "thermostat_state": thermostat.state
        }
    
    def _handle_security_command(self, command: str) -> Dict[str, Any]:
        """Handle security device commands."""
        command_lower = command.lower()
        
        if "front door" in command_lower:
            device = self.devices.get("front_door")
            if device:
                if "lock" in command_lower:
                    device.state["locked"] = True
                    action = "locked"
                elif "unlock" in command_lower:
                    device.state["locked"] = False
                    action = "unlocked"
                else:
                    action = f"{'locked' if device.state['locked'] else 'unlocked'}"
                
                return {
                    "status": "success",
                    "message": f"Front door {action}",
                    "device_state": device.state
                }
        
        elif "garage" in command_lower:
            device = self.devices.get("garage_door")
            if device:
                if "open" in command_lower:
                    device.state["closed"] = False
                    action = "opened"
                elif "close" in command_lower:
                    device.state["closed"] = True
                    action = "closed"
                else:
                    action = f"{'closed' if device.state['closed'] else 'open'}"
                
                return {
                    "status": "success",
                    "message": f"Garage door {action}",
                    "device_state": device.state
                }
        
        return {
            "status": "error",
            "message": "Security device not found or command not recognized"
        }
    
    def _handle_camera_command(self, command: str) -> Dict[str, Any]:
        """Handle camera commands."""
        command_lower = command.lower()
        
        cameras = [d for d in self.devices.values() if d.type == "camera"]
        
        if "show" in command_lower or "status" in command_lower:
            camera_status = []
            for camera in cameras:
                camera_status.append({
                    "name": camera.name,
                    "room": camera.room,
                    "recording": camera.state["recording"],
                    "motion_detected": camera.state["motion_detected"]
                })
            
            return {
                "status": "success",
                "message": f"Found {len(cameras)} cameras",
                "cameras": camera_status
            }
        
        elif "record" in command_lower:
            for camera in cameras:
                camera.state["recording"] = True
            
            return {
                "status": "success",
                "message": "All cameras started recording"
            }
        
        elif "stop recording" in command_lower:
            for camera in cameras:
                camera.state["recording"] = False
            
            return {
                "status": "success",
                "message": "All cameras stopped recording"
            }
        
        return {
            "status": "error",
            "message": "Camera command not recognized"
        }
    
    def _handle_device_status_command(self, command: str) -> Dict[str, Any]:
        """Handle device status requests."""
        device_status = []
        
        for device in self.devices.values():
            device_status.append({
                "id": device.id,
                "name": device.name,
                "type": device.type,
                "room": device.room,
                "status": device.status,
                "state": device.state
            })
        
        return {
            "status": "success",
            "message": f"Found {len(self.devices)} smart home devices",
            "devices": device_status
        }
    
    def _handle_scene_command(self, command: str) -> Dict[str, Any]:
        """Handle scene activation commands."""
        command_lower = command.lower()
        
        # Find scene
        scene_name = None
        for scene_key in self.scenes:
            if scene_key in command_lower:
                scene_name = scene_key
                break
        
        if not scene_name:
            return {
                "status": "error",
                "message": "Scene not found",
                "available_scenes": list(self.scenes.keys())
            }
        
        scene = self.scenes[scene_name]
        affected_devices = []
        
        # Execute scene actions
        for action in scene["actions"]:
            if action["device"] == "*":
                # Wildcard - apply to all devices of specified type
                device_type = action.get("type", "")
                for device in self.devices.values():
                    if device_type and device_type in device.type:
                        device.state.update(action["state"])
                        affected_devices.append(device.name)
            else:
                # Specific device
                device = self.devices.get(action["device"])
                if device:
                    device.state.update(action["state"])
                    affected_devices.append(device.name)
        
        return {
            "status": "success",
            "message": f"Scene '{scene['name']}' activated",
            "scene": scene_name,
            "affected_devices": affected_devices
        }
    
    def _handle_room_command(self, command: str) -> Dict[str, Any]:
        """Handle room-specific commands."""
        command_lower = command.lower()
        
        # Find room
        room = None
        for r in self.rooms:
            if r in command_lower:
                room = r
                break
        
        if not room:
            return {
                "status": "error",
                "message": "Room not found"
            }
        
        # Get devices in room
        room_devices = [d for d in self.devices.values() if d.room == room]
        
        return {
            "status": "success",
            "message": f"Found {len(room_devices)} devices in {room.replace('_', ' ')}",
            "room": room,
            "devices": [
                {
                    "name": device.name,
                    "type": device.type,
                    "state": device.state
                }
                for device in room_devices
            ]
        }
    
    def cleanup(self) -> bool:
        """Cleanup plugin resources."""
        try:
            self.devices.clear()
            self.scenes.clear()
            self.automations.clear()
            return super().cleanup()
        except Exception as e:
            self.logger.error(f"Error cleaning up Smart Home plugin: {e}")
            return False


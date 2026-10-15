"""
Advanced plugin system for JARVIS with auto-discovery and dynamic loading.

Features:
- Auto-discovery of plugins in the plugins directory
- Dynamic plugin loading and unloading
- Plugin metadata management
- Command routing to appropriate plugins
- Plugin dependency resolution
- Plugin health monitoring
"""

import os
import sys
import importlib
import importlib.util
import inspect
import logging
import json
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from abc import ABC, abstractmethod
from pathlib import Path
import threading
import time


@dataclass
class PluginMetadata:
    """Metadata structure for plugins."""
    name: str
    description: str
    version: str
    author: str
    trigger_words: List[str]
    dependencies: List[str]
    enabled: bool = True
    priority: int = 100  # Lower number = higher priority


class BasePlugin(ABC):
    """Base class that all JARVIS plugins must inherit from."""
    
    def __init__(self):
        self.logger = logging.getLogger(f"plugin.{self.__class__.__name__}")
        self.enabled = True
        self.last_used = None
        self.usage_count = 0
    
    @property
    @abstractmethod
    def metadata(self) -> PluginMetadata:
        """Return plugin metadata."""
        pass
    
    @abstractmethod
    def execute(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute plugin command.
        
        Args:
            command: The command to execute
            context: Additional context (user, time, etc.)
            
        Returns:
            Dict containing response, status, and any data
        """
        pass
    
    def initialize(self) -> bool:
        """
        Initialize the plugin.
        Called when plugin is loaded.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            self.logger.info(f"Initializing plugin {self.metadata.name}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize plugin {self.metadata.name}: {e}")
            return False
    
    def cleanup(self) -> bool:
        """
        Cleanup plugin resources.
        Called when plugin is unloaded.
        
        Returns:
            True if cleanup successful, False otherwise
        """
        try:
            self.logger.info(f"Cleaning up plugin {self.metadata.name}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to cleanup plugin {self.metadata.name}: {e}")
            return False
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check plugin health.
        
        Returns:
            Dict containing health status and metrics
        """
        return {
            "status": "healthy" if self.enabled else "disabled",
            "last_used": self.last_used,
            "usage_count": self.usage_count,
            "uptime": time.time() - getattr(self, '_start_time', time.time())
        }


class PluginLoader:
    """Advanced plugin loader and manager for JARVIS."""
    
    def __init__(self, plugins_dir: str = "plugins"):
        self.logger = logging.getLogger(__name__)
        self.plugins_dir = Path(plugins_dir)
        self.plugins: Dict[str, BasePlugin] = {}
        self.plugin_modules: Dict[str, Any] = {}
        self.command_map: Dict[str, str] = {}  # command -> plugin_name
        self.metadata_cache: Dict[str, PluginMetadata] = {}
        self.plugin_stats: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.RLock()
        
    def discover_plugins(self) -> List[str]:
        """Discover all plugin files in the plugins directory."""
        try:
            plugin_files = []
            
            # Ensure plugins directory exists
            if not self.plugins_dir.exists():
                self.plugins_dir.mkdir(parents=True, exist_ok=True)
                self.logger.info(f"Created plugins directory: {self.plugins_dir}")
                return plugin_files
            
            # Find all Python files in plugins directory
            for file_path in self.plugins_dir.glob("*.py"):
                if file_path.name != "__init__.py" and not file_path.name.startswith("_"):
                    plugin_files.append(file_path.stem)
            
            self.logger.info(f"Discovered {len(plugin_files)} potential plugins: {plugin_files}")
            return plugin_files
            
        except Exception as e:
            self.logger.error(f"Error discovering plugins: {e}")
            return []
    
    def load_plugin(self, plugin_name: str) -> bool:
        """Load a single plugin by name."""
        try:
            with self.lock:
                if plugin_name in self.plugins:
                    self.logger.warning(f"Plugin {plugin_name} is already loaded")
                    return True
                
                plugin_path = self.plugins_dir / f"{plugin_name}.py"
                if not plugin_path.exists():
                    self.logger.error(f"Plugin file not found: {plugin_path}")
                    return False
                
                # Load the module
                spec = importlib.util.spec_from_file_location(plugin_name, plugin_path)
                if spec is None or spec.loader is None:
                    self.logger.error(f"Could not load spec for plugin {plugin_name}")
                    return False
                
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                self.plugin_modules[plugin_name] = module
                
                # Find plugin class (should inherit from BasePlugin)
                plugin_class = None
                for name, obj in inspect.getmembers(module):
                    if (inspect.isclass(obj) and 
                        issubclass(obj, BasePlugin) and 
                        obj != BasePlugin):
                        plugin_class = obj
                        break
                
                if plugin_class is None:
                    self.logger.error(f"No valid plugin class found in {plugin_name}")
                    return False
                
                # Instantiate and initialize plugin
                plugin_instance = plugin_class()
                plugin_instance._start_time = time.time()
                
                # Validate metadata
                metadata = plugin_instance.metadata
                if not isinstance(metadata, PluginMetadata):
                    self.logger.error(f"Invalid metadata in plugin {plugin_name}")
                    return False
                
                # Initialize plugin
                if not plugin_instance.initialize():
                    self.logger.error(f"Failed to initialize plugin {plugin_name}")
                    return False
                
                # Register plugin
                self.plugins[plugin_name] = plugin_instance
                self.metadata_cache[plugin_name] = metadata
                self.plugin_stats[plugin_name] = {
                    "loaded_at": time.time(),
                    "commands_executed": 0,
                    "errors": 0,
                    "last_command": None
                }
                
                # Register trigger words
                for trigger_word in metadata.trigger_words:
                    self.command_map[trigger_word.lower()] = plugin_name
                
                self.logger.info(f"Successfully loaded plugin: {plugin_name} v{metadata.version}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error loading plugin {plugin_name}: {e}")
            return False
    
    def unload_plugin(self, plugin_name: str) -> bool:
        """Unload a single plugin by name."""
        try:
            with self.lock:
                if plugin_name not in self.plugins:
                    self.logger.warning(f"Plugin {plugin_name} is not loaded")
                    return False
                
                plugin = self.plugins[plugin_name]
                
                # Cleanup plugin
                plugin.cleanup()
                
                # Remove from command map
                metadata = self.metadata_cache[plugin_name]
                for trigger_word in metadata.trigger_words:
                    self.command_map.pop(trigger_word.lower(), None)
                
                # Remove from registries
                self.plugins.pop(plugin_name, None)
                self.metadata_cache.pop(plugin_name, None)
                self.plugin_modules.pop(plugin_name, None)
                self.plugin_stats.pop(plugin_name, None)
                
                self.logger.info(f"Successfully unloaded plugin: {plugin_name}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error unloading plugin {plugin_name}: {e}")
            return False
    
    def load_all_plugins(self) -> int:
        """Load all discovered plugins."""
        plugin_files = self.discover_plugins()
        loaded_count = 0
        
        for plugin_name in plugin_files:
            if self.load_plugin(plugin_name):
                loaded_count += 1
        
        self.logger.info(f"Loaded {loaded_count} out of {len(plugin_files)} discovered plugins")
        return loaded_count
    
    def reload_plugin(self, plugin_name: str) -> bool:
        """Reload a plugin (unload and load again)."""
        if self.unload_plugin(plugin_name):
            return self.load_plugin(plugin_name)
        return False
    
    def get_plugin_for_command(self, command: str) -> Optional[BasePlugin]:
        """Find the appropriate plugin for a given command."""
        command_lower = command.lower()
        
        # Direct trigger word match
        if command_lower in self.command_map:
            plugin_name = self.command_map[command_lower]
            return self.plugins.get(plugin_name)
        
        # Partial match with trigger words
        for trigger_word, plugin_name in self.command_map.items():
            if trigger_word in command_lower:
                return self.plugins.get(plugin_name)
        
        return None
    
    def execute_command(self, command: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute a command using the appropriate plugin."""
        if context is None:
            context = {}
        
        try:
            plugin = self.get_plugin_for_command(command)
            
            if plugin is None:
                return {
                    "status": "error",
                    "message": "No plugin found for this command",
                    "suggestions": self.get_command_suggestions()
                }
            
            if not plugin.enabled:
                return {
                    "status": "error",
                    "message": f"Plugin {plugin.metadata.name} is disabled"
                }
            
            # Update plugin stats
            plugin_name = plugin.metadata.name
            self.plugin_stats[plugin_name]["commands_executed"] += 1
            self.plugin_stats[plugin_name]["last_command"] = command
            plugin.usage_count += 1
            plugin.last_used = time.time()
            
            # Execute command
            result = plugin.execute(command, context)
            
            # Validate result format
            if not isinstance(result, dict):
                result = {"status": "success", "data": result}
            
            if "status" not in result:
                result["status"] = "success"
            
            result["plugin"] = plugin_name
            result["execution_time"] = time.time()
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error executing command '{command}': {e}")
            
            # Update error stats
            if plugin:
                plugin_name = plugin.metadata.name
                self.plugin_stats[plugin_name]["errors"] += 1
            
            return {
                "status": "error",
                "message": f"Error executing command: {str(e)}",
                "plugin": plugin.metadata.name if plugin else None
            }
    
    def get_command_suggestions(self) -> List[str]:
        """Get list of available commands from all plugins."""
        suggestions = []
        for plugin_name, plugin in self.plugins.items():
            if plugin.enabled:
                suggestions.extend(plugin.metadata.trigger_words)
        return sorted(list(set(suggestions)))
    
    def list_plugins(self) -> List[Dict[str, Any]]:
        """List all loaded plugins with their metadata."""
        plugins_list = []
        
        for plugin_name, plugin in self.plugins.items():
            metadata = plugin.metadata
            stats = self.plugin_stats.get(plugin_name, {})
            health = plugin.health_check()
            
            plugin_info = {
                "name": metadata.name,
                "description": metadata.description,
                "version": metadata.version,
                "author": metadata.author,
                "enabled": plugin.enabled,
                "trigger_words": metadata.trigger_words,
                "priority": metadata.priority,
                "stats": stats,
                "health": health
            }
            plugins_list.append(plugin_info)
        
        # Sort by priority
        plugins_list.sort(key=lambda x: x["priority"])
        return plugins_list
    
    def enable_plugin(self, plugin_name: str) -> bool:
        """Enable a plugin."""
        if plugin_name in self.plugins:
            self.plugins[plugin_name].enabled = True
            self.logger.info(f"Enabled plugin: {plugin_name}")
            return True
        return False
    
    def disable_plugin(self, plugin_name: str) -> bool:
        """Disable a plugin."""
        if plugin_name in self.plugins:
            self.plugins[plugin_name].enabled = False
            self.logger.info(f"Disabled plugin: {plugin_name}")
            return True
        return False
    
    def get_plugin_stats(self, plugin_name: str = None) -> Dict[str, Any]:
        """Get statistics for a specific plugin or all plugins."""
        if plugin_name:
            if plugin_name in self.plugin_stats:
                return self.plugin_stats[plugin_name]
            return {}
        
        return self.plugin_stats
    
    def save_plugin_config(self, config_file: str = "plugins_config.json") -> bool:
        """Save plugin configuration to file."""
        try:
            config = {
                "enabled_plugins": [name for name, plugin in self.plugins.items() if plugin.enabled],
                "plugin_priorities": {name: plugin.metadata.priority for name, plugin in self.plugins.items()},
                "last_saved": time.time()
            }
            
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            self.logger.info(f"Plugin configuration saved to {config_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving plugin config: {e}")
            return False
    
    def load_plugin_config(self, config_file: str = "plugins_config.json") -> bool:
        """Load plugin configuration from file."""
        try:
            if not os.path.exists(config_file):
                return True
            
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            # Apply configuration
            enabled_plugins = config.get("enabled_plugins", [])
            for plugin_name in self.plugins:
                if plugin_name in enabled_plugins:
                    self.enable_plugin(plugin_name)
                else:
                    self.disable_plugin(plugin_name)
            
            priorities = config.get("plugin_priorities", {})
            for plugin_name, priority in priorities.items():
                if plugin_name in self.plugins:
                    self.plugins[plugin_name].metadata.priority = priority
            
            self.logger.info(f"Plugin configuration loaded from {config_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading plugin config: {e}")
            return False
    
    def cleanup_all_plugins(self) -> int:
        """Cleanup all loaded plugins."""
        cleanup_count = 0
        for plugin_name in list(self.plugins.keys()):
            if self.unload_plugin(plugin_name):
                cleanup_count += 1
        
        self.logger.info(f"Cleaned up {cleanup_count} plugins")
        return cleanup_count


# Global plugin loader instance
plugin_loader = None


def get_plugin_loader() -> PluginLoader:
    """Get the global plugin loader instance."""
    global plugin_loader
    if plugin_loader is None:
        plugin_loader = PluginLoader()
    return plugin_loader


def initialize_plugins() -> int:
    """Initialize all plugins."""
    loader = get_plugin_loader()
    loader.load_plugin_config()
    return loader.load_all_plugins()


def cleanup_plugins() -> int:
    """Cleanup all plugins."""
    loader = get_plugin_loader()
    return loader.cleanup_all_plugins()


def execute_plugin_command(command: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """Execute a command using the plugin system."""
    loader = get_plugin_loader()
    return loader.execute_command(command, context)


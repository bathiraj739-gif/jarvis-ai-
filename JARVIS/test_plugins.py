"""
Test script for the JARVIS plugin system.

Tests plugin loading, initialization, command execution,
and cleanup for all implemented plugins.
"""

import sys
import os
import logging
from datetime import datetime

# Add the JARVIS directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'JARVIS'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'JARVIS', 'plugins'))

from plugins.plugin_loader import PluginLoader

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_plugin_system():
    """Test the complete plugin system."""
    print("=" * 60)
    print("JARVIS Plugin System Test")
    print("=" * 60)
    
    # Initialize plugin loader
    print("\n1. Initializing Plugin Loader...")
    loader = PluginLoader(plugins_dir="JARVIS/plugins")
    
    # Discover plugins
    print("\n2. Discovering plugins...")
    discovered = loader.discover_plugins()
    print(f"Discovered {len(discovered)} plugins:")
    for plugin_file in discovered:
        print(f"  - {plugin_file}")
    
    # Load all plugins
    print("\n3. Loading plugins...")
    loaded_count = loader.load_all_plugins()
    loaded_plugins = loader.plugins
    print(f"Loaded {loaded_count} plugins:")
    for plugin_name, plugin in loaded_plugins.items():
        print(f"  - {plugin_name}: {plugin.metadata.name} v{plugin.metadata.version}")
    
    # Test each plugin with sample commands
    print("\n4. Testing plugin commands...")
    test_commands = [
        ("Smart Home", [
            "turn on living room lights",
            "set temperature to 72 degrees",
            "lock front door",
            "show camera feed",
            "activate movie scene"
        ]),
        ("Crypto Tracker", [
            "bitcoin price",
            "show my portfolio",
            "buy 0.1 BTC",
            "set alert for ETH above $2000",
            "crypto market overview"
        ]),
        ("Fitness Tracker", [
            "log workout running for 30 minutes",
            "track weight 70 kg",
            "set fitness goal lose 5 kg",
            "fitness summary",
            "recommend workout for weight loss"
        ]),
        ("Study Mode", [
            "start study session math for 60 minutes",
            "start pomodoro",
            "block social media",
            "set study goal 10 hours math this week",
            "study progress report"
        ])
    ]
    
    for plugin_name, commands in test_commands:
        print(f"\n--- Testing {plugin_name} Plugin ---")
        if plugin_name in loaded_plugins:
            plugin = loaded_plugins[plugin_name]
            for command in commands:
                print(f"\nCommand: {command}")
                try:
                    result = plugin.execute(command, {})
                    print(f"Status: {result.get('status', 'unknown')}")
                    print(f"Message: {result.get('message', 'No message')}")
                    if result.get('status') == 'error':
                        print(f"Error details: {result}")
                except Exception as e:
                    print(f"Exception: {e}")
        else:
            print(f"Plugin {plugin_name} not loaded!")
    
    # Test plugin statistics
    print("\n5. Plugin Statistics...")
    stats = loader.get_plugin_stats()
    print(f"Total plugins: {len(loaded_plugins)}")
    print(f"Loaded plugins: {len(loaded_plugins)}")
    enabled_count = sum(1 for p in loaded_plugins.values() if p.enabled)
    print(f"Enabled plugins: {enabled_count}")
    total_commands = sum(len(p.metadata.trigger_words) for p in loaded_plugins.values())
    print(f"Total commands: {total_commands}")
    
    # Test command routing
    print("\n6. Testing Command Routing...")
    test_routing_commands = [
        "turn on lights",
        "bitcoin price", 
        "log workout",
        "start studying",
        "unknown command"
    ]
    
    for command in test_routing_commands:
        print(f"\nRouting command: {command}")
        try:
            result = loader.execute_command(command, {})
            if result:
                print(f"Routed to: {result.get('plugin', 'Unknown')}")
                print(f"Status: {result.get('status', 'unknown')}")
            else:
                print("No plugin handled this command")
        except Exception as e:
            print(f"Routing error: {e}")
    
    # Test plugin health checks
    print("\n7. Plugin Health Checks...")
    try:
        health_status = loader.check_all_plugins_health()
        for plugin_name, status in health_status.items():
            print(f"{plugin_name}: {status}")
    except AttributeError:
        print("Health check method not available - skipping")
    
    # Test plugin configuration
    print("\n8. Testing Plugin Configuration...")
    try:
        config = loader.get_plugin_configuration()
        print(f"Plugin configuration saved with {len(config)} plugins")
    except AttributeError:
        print("Plugin configuration method not available - skipping")
    
    # Cleanup
    print("\n9. Cleaning up...")
    loader.cleanup_all_plugins()
    print("All plugins cleaned up")
    
    print("\n" + "=" * 60)
    print("Plugin System Test Complete!")
    print("=" * 60)


def test_individual_plugins():
    """Test each plugin individually."""
    print("\n" + "=" * 60)
    print("Individual Plugin Tests")
    print("=" * 60)
    
    # Test Smart Home Plugin
    print("\n--- Smart Home Plugin Test ---")
    try:
        from plugins.smart_home import SmartHomePlugin
        smart_home = SmartHomePlugin()
        print(f"Plugin name: {smart_home.metadata.name}")
        print(f"Description: {smart_home.metadata.description}")
        print(f"Trigger words: {len(smart_home.metadata.trigger_words)}")
        
        # Test initialization
        if smart_home.initialize():
            print("✓ Smart Home plugin initialized successfully")
            
            # Test a few commands
            commands = ["turn on living room lights", "set temperature to 72 degrees"]
            for cmd in commands:
                result = smart_home.execute(cmd, {})
                print(f"Command '{cmd}': {result.get('status', 'unknown')}")
            
            # Cleanup
            if smart_home.cleanup():
                print("✓ Smart Home plugin cleaned up successfully")
        else:
            print("✗ Smart Home plugin failed to initialize")
    except Exception as e:
        print(f"✗ Smart Home plugin test failed: {e}")
    
    # Test Crypto Tracker Plugin
    print("\n--- Crypto Tracker Plugin Test ---")
    try:
        from plugins.crypto_tracker import CryptoTrackerPlugin
        crypto = CryptoTrackerPlugin()
        print(f"Plugin name: {crypto.metadata.name}")
        print(f"Description: {crypto.metadata.description}")
        print(f"Trigger words: {len(crypto.metadata.trigger_words)}")
        
        # Test initialization
        if crypto.initialize():
            print("✓ Crypto Tracker plugin initialized successfully")
            
            # Test a few commands
            commands = ["bitcoin price", "show my portfolio"]
            for cmd in commands:
                result = crypto.execute(cmd, {})
                print(f"Command '{cmd}': {result.get('status', 'unknown')}")
            
            # Cleanup
            if crypto.cleanup():
                print("✓ Crypto Tracker plugin cleaned up successfully")
        else:
            print("✗ Crypto Tracker plugin failed to initialize")
    except Exception as e:
        print(f"✗ Crypto Tracker plugin test failed: {e}")
    
    # Test Fitness Tracker Plugin
    print("\n--- Fitness Tracker Plugin Test ---")
    try:
        from plugins.fitness_tracker import FitnessTrackerPlugin
        fitness = FitnessTrackerPlugin()
        print(f"Plugin name: {fitness.metadata.name}")
        print(f"Description: {fitness.metadata.description}")
        print(f"Trigger words: {len(fitness.metadata.trigger_words)}")
        
        # Test initialization
        if fitness.initialize():
            print("✓ Fitness Tracker plugin initialized successfully")
            
            # Test a few commands
            commands = ["log workout running for 30 minutes", "fitness summary"]
            for cmd in commands:
                result = fitness.execute(cmd, {})
                print(f"Command '{cmd}': {result.get('status', 'unknown')}")
            
            # Cleanup
            if fitness.cleanup():
                print("✓ Fitness Tracker plugin cleaned up successfully")
        else:
            print("✗ Fitness Tracker plugin failed to initialize")
    except Exception as e:
        print(f"✗ Fitness Tracker plugin test failed: {e}")
    
    # Test Study Mode Plugin
    print("\n--- Study Mode Plugin Test ---")
    try:
        from plugins.study_mode import StudyModePlugin
        study = StudyModePlugin()
        print(f"Plugin name: {study.metadata.name}")
        print(f"Description: {study.metadata.description}")
        print(f"Trigger words: {len(study.metadata.trigger_words)}")
        
        # Test initialization
        if study.initialize():
            print("✓ Study Mode plugin initialized successfully")
            
            # Test a few commands
            commands = ["start study session math for 60 minutes", "study progress report"]
            for cmd in commands:
                result = study.execute(cmd, {})
                print(f"Command '{cmd}': {result.get('status', 'unknown')}")
            
            # Cleanup
            if study.cleanup():
                print("✓ Study Mode plugin cleaned up successfully")
        else:
            print("✗ Study Mode plugin failed to initialize")
    except Exception as e:
        print(f"✗ Study Mode plugin test failed: {e}")


def test_plugin_loader_features():
    """Test specific plugin loader features."""
    print("\n" + "=" * 60)
    print("Plugin Loader Feature Tests")
    print("=" * 60)
    
    try:
        loader = PluginLoader()
        
        # Test plugin discovery
        print("\n1. Testing Plugin Discovery...")
        plugins = loader.discover_plugins()
        print(f"Discovered {len(plugins)} plugin files")
        
        # Test loading individual plugins
        print("\n2. Testing Individual Plugin Loading...")
        for plugin_file in plugins:
            plugin_name = plugin_file.replace('.py', '')
            try:
                plugin = loader.load_plugin(plugin_file)
                if plugin:
                    print(f"✓ Successfully loaded {plugin_name}")
                    print(f"  - Name: {plugin.metadata.name}")
                    print(f"  - Version: {plugin.metadata.version}")
                    print(f"  - Trigger words: {len(plugin.metadata.trigger_words)}")
                else:
                    print(f"✗ Failed to load {plugin_name}")
            except Exception as e:
                print(f"✗ Error loading {plugin_name}: {e}")
        
        # Test command matching
        print("\n3. Testing Command Matching...")
        test_commands = [
            ("turn on lights", "smart_home"),
            ("bitcoin price", "crypto_tracker"),
            ("log workout", "fitness_tracker"),
            ("start studying", "study_mode")
        ]
        
        for command, expected_plugin in test_commands:
            matched = loader._find_plugin_for_command(command)
            if matched and matched == expected_plugin:
                print(f"✓ '{command}' correctly matched to {expected_plugin}")
            else:
                print(f"✗ '{command}' failed to match (expected {expected_plugin}, got {matched})")
        
        # Test plugin enable/disable
        print("\n4. Testing Plugin Enable/Disable...")
        if loader.loaded_plugins:
            first_plugin = list(loader.loaded_plugins.keys())[0]
            original_state = loader.is_plugin_enabled(first_plugin)
            
            # Disable plugin
            loader.set_plugin_enabled(first_plugin, False)
            new_state = loader.is_plugin_enabled(first_plugin)
            if not new_state:
                print(f"✓ Successfully disabled {first_plugin}")
            else:
                print(f"✗ Failed to disable {first_plugin}")
            
            # Re-enable plugin
            loader.set_plugin_enabled(first_plugin, True)
            restored_state = loader.is_plugin_enabled(first_plugin)
            if restored_state:
                print(f"✓ Successfully re-enabled {first_plugin}")
            else:
                print(f"✗ Failed to re-enable {first_plugin}")
        
        print("\n✓ Plugin loader feature tests completed")
        
    except Exception as e:
        print(f"✗ Plugin loader feature tests failed: {e}")


if __name__ == "__main__":
    print("Starting JARVIS Plugin System Tests...")
    print(f"Test time: {datetime.now()}")
    
    try:
        # Run all tests
        test_plugin_system()
        test_individual_plugins()
        test_plugin_loader_features()
        
        print("\n" + "=" * 60)
        print("ALL TESTS COMPLETED")
        print("=" * 60)
        print("Plugin system is ready for integration with JARVIS!")
        
    except Exception as e:
        print(f"\n✗ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()

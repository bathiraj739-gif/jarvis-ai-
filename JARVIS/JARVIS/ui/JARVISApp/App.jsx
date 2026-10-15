// JARVIS Main App Component
// Navigation structure connecting all 5 screens

import React, { useEffect, useState } from "react";
import {
  NavigationContainer,
  DefaultTheme as NavigationDefaultTheme,
} from "@react-navigation/native";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";

// Import screens
import HomeScreen from "./screens/HomeScreen";
import MemoryScreen from "./screens/MemoryScreen";
import AutomationScreen from "./screens/AutomationScreen";
import PluginScreen from "./screens/PluginScreen";
import SettingsScreen from "./screens/SettingsScreen";

// Import WebSocket hook
import { useWebSocket } from "./hooks/useWebSocket";

const Tab = createBottomTabNavigator();
const Stack = createNativeStackNavigator();

// Custom navigation theme
const NavigationTheme = {
  ...NavigationDefaultTheme,
  colors: {
    ...NavigationDefaultTheme.colors,
    background: "transparent",
    card: "rgba(255, 255, 255, 0.05)",
    primary: "#9370DB",
    text: "#fff",
    border: "rgba(255, 255, 255, 0.1)",
    notification: "#FF6B6B",
  },
  dark: true,
};

// Main Tab Navigator
const MainTabNavigator = () => {
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        tabBarIcon: ({ focused, color, size }) => {
          let iconName;
          let iconSize = focused ? 26 : 22;

          switch (route.name) {
            case "Home":
              iconName = focused ? "home" : "home-outline";
              break;
            case "Memory":
              iconName = focused ? "time" : "time-outline";
              break;
            case "Automation":
              iconName = focused ? "calendar" : "calendar-outline";
              break;
            case "Plugins":
              iconName = focused ? "extension-puzzle" : "extension-puzzle-outline";
              break;
            case "Settings":
              iconName = focused ? "settings" : "settings-outline";
              break;
            default:
              iconName = "help-outline";
          }

          return <Ionicons name={iconName} size={iconSize} color={color} />;
        },
        tabBarActiveTintColor: "#00f2ff",
        tabBarInactiveTintColor: "#9CA3AF",
        tabBarShowLabel: true,
        tabBarStyle: {
          backgroundColor: "#030a16",
          borderTopColor: "rgba(0, 242, 255, 0.2)",
          borderTopWidth: 1,
          height: 85,
          paddingBottom: 20,
          paddingTop: 10,
        },
        tabBarLabelStyle: {
          fontSize: 12,
          fontWeight: "500",
          marginTop: 4,
        },
        headerStyle: {
          backgroundColor: "transparent",
          borderBottomWidth: 0,
          elevation: 0,
          shadowOpacity: 0,
        },
        headerTintColor: "#fff",
        headerTitleStyle: {
          fontWeight: "bold",
          fontSize: 20,
        },
      })}
    >
      <Tab.Screen
        name="Home"
        component={HomeScreen}
        options={{
          title: "JARVIS",
          header: () => null, // HomeScreen has its own header
        }}
      />
      <Tab.Screen
        name="Memory"
        component={MemoryScreen}
        options={{
          title: "Memory",
          header: () => null, // MemoryScreen has its own header
        }}
      />
      <Tab.Screen
        name="Automation"
        component={AutomationScreen}
        options={{
          title: "Automation",
          header: () => null, // AutomationScreen has its own header
        }}
      />
      <Tab.Screen
        name="Plugins"
        component={PluginScreen}
        options={{
          title: "Plugins",
          header: () => null, // PluginScreen has its own header
        }}
      />
      <Tab.Screen
        name="Settings"
        component={SettingsScreen}
        options={{
          title: "Settings",
          header: () => null, // SettingsScreen has its own header
        }}
      />
    </Tab.Navigator>
  );
};

// App Container with background
const AppContainer = ({ children }) => {
  return (
    <LinearGradient
      colors={["#030a16", "#05162a", "#030a16"]}
      style={{ flex: 1 }}
    >
      {children}
    </LinearGradient>
  );
};

// Main App Component
const App = () => {
  const [isReady, setIsReady] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState("disconnected");

  // Global WebSocket connection for app-wide notifications
  const { isConnected, connectionStatus: wsStatus } = useWebSocket({
    onMessage: (message) => {
      try {
        const data = JSON.parse(message);
        
        // Handle app-wide messages
        switch (data.type) {
          case "app_notification":
            // Handle global notifications
            console.log("App notification:", data.data);
            break;
          case "system_alert":
            // Handle system alerts
            console.log("System alert:", data.data);
            break;
          case "connection_status":
            setConnectionStatus(data.data.status);
            break;
          default:
            // Other messages are handled by individual screens
            break;
        }
      } catch (error) {
        console.error("Error parsing app WebSocket message:", error);
      }
    },
    onConnect: () => {
      console.log("App connected to WebSocket");
      setConnectionStatus("connected");
    },
    onDisconnect: () => {
      console.log("App disconnected from WebSocket");
      setConnectionStatus("disconnected");
    },
  });

  useEffect(() => {
    // Initialize app
    const initializeApp = async () => {
      try {
        // Add any app initialization logic here
        console.log("Initializing JARVIS app...");
        
        // Simulate initialization delay
        await new Promise(resolve => setTimeout(resolve, 1000));
        
        setIsReady(true);
      } catch (error) {
        console.error("Error initializing app:", error);
        setIsReady(true); // Still show app even if initialization fails
      }
    };

    initializeApp();
  }, []);

  if (!isReady) {
    return (
      <AppContainer>
        <View style={styles.loadingContainer}>
          <Ionicons name="hardware-chip-outline" size={64} color="#00f2ff" />
          <Text style={styles.loadingText}>JARVIS MK-II</Text>
          <Text style={styles.loadingSubtext}>SYSTEM INITIALIZATION...</Text>
        </View>
      </AppContainer>
    );
  }

  return (
    <AppContainer>
      <NavigationContainer theme={NavigationTheme}>
        <Stack.Navigator
          screenOptions={{
            headerStyle: {
              backgroundColor: "transparent",
              borderBottomWidth: 0,
              elevation: 0,
              shadowOpacity: 0,
            },
            headerTintColor: "#fff",
            headerTitleStyle: {
              fontWeight: "bold",
            },
          }}
        >
          <Stack.Screen
            name="MainTabs"
            component={MainTabNavigator}
            options={{ headerShown: false }}
          />
        </Stack.Navigator>
      </NavigationContainer>
      
      {/* Connection Status Indicator */}
      <View style={styles.connectionIndicator}>
        <View
          style={[
            styles.connectionDot,
            { backgroundColor: connectionStatus === "connected" ? "#4CAF50" : "#F44336" }
          ]}
        />
      </View>
    </AppContainer>
  );
};

const styles = {
  loadingContainer: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
  },
  loadingText: {
    fontSize: 32,
    fontWeight: "bold",
    color: "#fff",
    marginTop: 20,
  },
  loadingSubtext: {
    fontSize: 16,
    color: "#9CA3AF",
    marginTop: 8,
  },
  connectionIndicator: {
    position: "absolute",
    top: 60,
    right: 20,
    width: 12,
    height: 12,
  },
  connectionDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
  },
};

export default App;

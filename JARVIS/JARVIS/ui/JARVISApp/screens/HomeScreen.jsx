// JARVIS React Native Home Screen
// Animated JARVIS avatar, voice waveform, mood indicator

import React, { useState, useEffect, useRef } from "react";
import {
  View,
  Text,
  StyleSheet,
  Animated,
  TouchableOpacity,
  Dimensions,
  ScrollView,
  Alert,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";
import VoiceWaveform from "../components/VoiceWaveform";
import JarvisAvatar from "../components/JarvisAvatar";
import MoodIndicator from "../components/MoodIndicator";
import CommandInput from "../components/CommandInput";
import StatusCard from "../components/StatusCard";
import { useWebSocket } from "../hooks/useWebSocket";
import { useVoiceRecognition } from "../hooks/useVoiceRecognition";

const { width, height } = Dimensions.get("window");

const HomeScreen = ({ navigation }) => {
  const [isListening, setIsListening] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [currentMood, setCurrentMood] = useState("neutral");
  const [lastCommand, setLastCommand] = useState("");
  const [jarvisResponse, setJarvisResponse] = useState("");
  const [connectionStatus, setConnectionStatus] = useState("disconnected");
  const [systemStatus, setSystemStatus] = useState({
    cpu: 0,
    memory: 0,
    temperature: 0,
    uptime: 0,
  });

  // Animation values
  const avatarScale = useRef(new Animated.Value(1)).current;
  const pulseAnimation = useRef(new Animated.Value(1)).current;
  const slideAnimation = useRef(new Animated.Value(0)).current;

  // WebSocket connection
  const { sendMessage, isConnected } = useWebSocket({
    onMessage: (message) => {
      handleWebSocketMessage(message);
    },
    onConnect: () => {
      setConnectionStatus("connected");
    },
    onDisconnect: () => {
      setConnectionStatus("disconnected");
    },
  });

  // Voice recognition
  const {
    startListening,
    stopListening,
    isRecording,
    transcript,
    confidence,
  } = useVoiceRecognition({
    onResult: (text) => {
      handleVoiceCommand(text);
    },
    onError: (error) => {
      console.error("Voice recognition error:", error);
      setIsListening(false);
    },
  });

  // Initialize animations
  useEffect(() => {
    startPulseAnimation();
    startSlideAnimation();
  }, []);

  // Update connection status
  useEffect(() => {
    setConnectionStatus(isConnected ? "connected" : "disconnected");
  }, [isConnected]);

  const startPulseAnimation = () => {
    Animated.loop(
      Animated.sequence([
        Animated.timing(pulseAnimation, {
          toValue: 1.1,
          duration: 2000,
          useNativeDriver: true,
        }),
        Animated.timing(pulseAnimation, {
          toValue: 1,
          duration: 2000,
          useNativeDriver: true,
        }),
      ])
    ).start();
  };

  const startSlideAnimation = () => {
    Animated.timing(slideAnimation, {
      toValue: 1,
      duration: 1000,
      useNativeDriver: true,
    }).start();
  };

  const handleWebSocketMessage = (message) => {
    try {
      const data = JSON.parse(message);
      
      switch (data.type) {
        case "text_response":
          setJarvisResponse(data.data.text);
          setIsProcessing(false);
          animateAvatar();
          break;
        case "status_update":
          if (data.data.status === "processing") {
            setIsProcessing(true);
          } else if (data.data.status === "ready") {
            setIsProcessing(false);
          }
          break;
        case "mood_update":
          setCurrentMood(data.data.mood);
          break;
        case "system_status":
          setSystemStatus(data.data);
          break;
        default:
          console.log("Unknown message type:", data.type);
      }
    } catch (error) {
      console.error("Error parsing WebSocket message:", error);
    }
  };

  const handleVoiceCommand = (command) => {
    if (!command.trim()) return;

    setLastCommand(command);
    setIsProcessing(true);
    setJarvisResponse("");

    // Send command to backend
    sendMessage({
      type: "command",
      data: {
        command: command,
        user_id: "mobile_user",
        timestamp: new Date().toISOString(),
      },
    });
  };

  const handleTextCommand = (command) => {
    if (!command.trim()) return;

    setLastCommand(command);
    setIsProcessing(true);
    setJarvisResponse("");

    // Send command to backend
    sendMessage({
      type: "command",
      data: {
        command: command,
        user_id: "mobile_user",
        timestamp: new Date().toISOString(),
      },
    });
  };

  const animateAvatar = () => {
    Animated.sequence([
      Animated.timing(avatarScale, {
        toValue: 1.2,
        duration: 200,
        useNativeDriver: true,
      }),
      Animated.timing(avatarScale, {
        toValue: 1,
        duration: 200,
        useNativeDriver: true,
      }),
    ]).start();
  };

  const toggleVoiceListening = () => {
    if (isListening) {
      stopListening();
      setIsListening(false);
    } else {
      startListening();
      setIsListening(true);
    }
  };

  const getStatusColor = () => {
    switch (connectionStatus) {
      case "connected":
        return "#4CAF50";
      case "connecting":
        return "#FF9800";
      default:
        return "#F44336";
    }
  };

  const getMoodColor = () => {
    switch (currentMood) {
      case "happy":
        return "#FFD700";
      case "thinking":
        return "#87CEEB";
      case "concerned":
        return "#FF6B6B";
      case "excited":
        return "#FF69B4";
      default:
        return "#00f2ff";
    }
  };

  return (
    <LinearGradient
      colors={["#030a16", "#05162a", "#030a16"]}
      style={styles.container}
    >
      {/* Header */}
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <Text style={styles.title}>JARVIS</Text>
          <View style={styles.statusContainer}>
            <View
              style={[
                styles.statusDot,
                { backgroundColor: getStatusColor() },
              ]}
            />
            <Text style={styles.statusText}>
              {connectionStatus.charAt(0).toUpperCase() + connectionStatus.slice(1)}
            </Text>
          </View>
        </View>
        <TouchableOpacity
          style={styles.settingsButton}
          onPress={() => navigation.navigate("Settings")}
        >
          <Ionicons name="settings-outline" size={24} color="#fff" />
        </TouchableOpacity>
      </View>

      {/* Main Content */}
      <ScrollView
        style={styles.content}
        contentContainerStyle={{ paddingBottom: 100 }}
        showsVerticalScrollIndicator={false}
      >
        {/* JARVIS Avatar Section */}
        <Animated.View
          style={[
            styles.avatarSection,
            {
              transform: [
                { scale: avatarScale },
                { translateY: slideAnimation.interpolate({
                  inputRange: [0, 1],
                  outputRange: [50, 0],
                }) },
              ],
            },
          ]}
        >
          <Animated.View
            style={[
              styles.avatarContainer,
              {
                transform: [{ scale: pulseAnimation }],
              },
            ]}
          >
            <JarvisAvatar
              mood={currentMood}
              isProcessing={isProcessing}
              size={120}
            />
          </Animated.View>
          
          <MoodIndicator mood={currentMood} />
          
          <Text style={styles.moodText}>
            {currentMood.charAt(0).toUpperCase() + currentMood.slice(1)}
          </Text>
        </Animated.View>

        {/* Voice Waveform */}
        {(isListening || isRecording) && (
          <View style={styles.waveformContainer}>
            <VoiceWaveform
              isActive={isRecording}
              color={getMoodColor()}
              height={60}
            />
            <Text style={styles.listeningText}>
              {isRecording ? "Listening..." : "Processing..."}
            </Text>
          </View>
        )}

        {/* System Status Cards */}
        <View style={styles.statusCards}>
          <StatusCard
            title="CPU Usage"
            value={`${systemStatus.cpu}%`}
            icon="hardware-chip-outline"
            color="#4CAF50"
          />
          <StatusCard
            title="Memory"
            value={`${systemStatus.memory}%`}
            icon="memory-outline"
            color="#2196F3"
          />
          <StatusCard
            title="Temperature"
            value={`${systemStatus.temperature}°C`}
            icon="thermometer-outline"
            color="#FF9800"
          />
        </View>

        {/* Last Command */}
        {lastCommand && (
          <View style={styles.commandSection}>
            <Text style={styles.commandLabel}>Last Command:</Text>
            <View style={styles.commandBubble}>
              <Text style={styles.commandText}>{lastCommand}</Text>
            </View>
          </View>
        )}

        {/* JARVIS Response */}
        {jarvisResponse && (
          <View style={styles.responseSection}>
            <Text style={styles.responseLabel}>JARVIS Response:</Text>
            <View style={styles.responseBubble}>
              <Text style={styles.responseText}>{jarvisResponse}</Text>
            </View>
          </View>
        )}
      </ScrollView>

      {/* Bottom Controls */}
      <View style={styles.bottomControls}>
        <View style={styles.inputContainer}>
          <CommandInput
            onSubmit={handleTextCommand}
            placeholder="Ask JARVIS anything..."
            disabled={isProcessing}
          />
        </View>
        
        <View style={styles.voiceControls}>
          <TouchableOpacity
            style={[
              styles.voiceButton,
              {
                backgroundColor: isListening ? "#F44336" : getMoodColor(),
                transform: [{ scale: isRecording ? 1.1 : 1 }],
              },
            ]}
            onPress={toggleVoiceListening}
            disabled={isProcessing}
          >
            <Ionicons
              name={isListening ? "mic-off" : "mic"}
              size={24}
              color="#fff"
            />
          </TouchableOpacity>
          
          <TouchableOpacity
            style={styles.actionButton}
            onPress={() => navigation.navigate("Memory")}
          >
            <Ionicons name="time-outline" size={24} color="#fff" />
          </TouchableOpacity>
          
          <TouchableOpacity
            style={styles.actionButton}
            onPress={() => navigation.navigate("Automation")}
          >
            <Ionicons name="calendar-outline" size={24} color="#fff" />
          </TouchableOpacity>
        </View>
      </View>
    </LinearGradient>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#050816",
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 20,
    paddingTop: 60,
    paddingBottom: 20,
  },
  headerLeft: {
    flexDirection: "column",
    alignItems: "flex-start",
  },
  title: {
    fontSize: 32,
    fontWeight: "bold",
    color: "#fff",
    marginBottom: 8,
  },
  statusContainer: {
    flexDirection: "row",
    alignItems: "center",
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    marginRight: 8,
  },
  statusText: {
    fontSize: 12,
    color: "#9CA3AF",
    textTransform: "uppercase",
  },
  settingsButton: {
    padding: 8,
    borderRadius: 20,
    backgroundColor: "rgba(255, 255, 255, 0.1)",
  },
  content: {
    flex: 1,
    paddingHorizontal: 20,
  },
  avatarSection: {
    alignItems: "center",
    marginVertical: 30,
  },
  avatarContainer: {
    marginBottom: 20,
  },
  moodText: {
    fontSize: 16,
    color: "#9CA3AF",
    marginTop: 10,
    textTransform: "capitalize",
  },
  waveformContainer: {
    alignItems: "center",
    marginVertical: 20,
  },
  listeningText: {
    fontSize: 14,
    color: "#9CA3AF",
    marginTop: 10,
  },
  statusCards: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginVertical: 20,
  },
  commandSection: {
    marginVertical: 20,
  },
  commandLabel: {
    fontSize: 14,
    color: "#9CA3AF",
    marginBottom: 10,
  },
  commandBubble: {
    backgroundColor: "rgba(255, 255, 255, 0.1)",
    borderRadius: 20,
    padding: 15,
    borderLeftWidth: 3,
    borderLeftColor: "#4CAF50",
  },
  commandText: {
    fontSize: 16,
    color: "#fff",
    lineHeight: 22,
  },
  responseSection: {
    marginVertical: 20,
  },
  responseLabel: {
    fontSize: 14,
    color: "#9CA3AF",
    marginBottom: 10,
  },
  responseBubble: {
    backgroundColor: "rgba(0, 242, 255, 0.1)",
    borderRadius: 20,
    padding: 15,
    borderLeftWidth: 3,
    borderLeftColor: "#00f2ff",
  },
  responseText: {
    fontSize: 16,
    color: "#fff",
    lineHeight: 22,
  },
  bottomControls: {
    position: "absolute",
    bottom: 0,
    left: 0,
    right: 0,
    backgroundColor: "rgba(5, 8, 22, 0.9)",
    borderTopWidth: 1,
    borderTopColor: "rgba(255, 255, 255, 0.1)",
    paddingBottom: 20,
  },
  inputContainer: {
    paddingHorizontal: 20,
    paddingTop: 15,
  },
  voiceControls: {
    flexDirection: "row",
    justifyContent: "center",
    alignItems: "center",
    paddingHorizontal: 20,
    paddingTop: 15,
    gap: 15,
  },
  voiceButton: {
    width: 60,
    height: 60,
    borderRadius: 30,
    justifyContent: "center",
    alignItems: "center",
    elevation: 5,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.3,
    shadowRadius: 4,
  },
  actionButton: {
    width: 50,
    height: 50,
    borderRadius: 25,
    backgroundColor: "rgba(255, 255, 255, 0.1)",
    justifyContent: "center",
    alignItems: "center",
  },
});

export default HomeScreen;


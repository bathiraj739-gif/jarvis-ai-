// JARVIS React Native Settings Screen
// API keys, voice selection, language, security, notifications

import React, { useState, useEffect, useCallback } from "react";
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  Switch,
  TextInput,
  Modal,
  Picker,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";
import { useWebSocket } from "../hooks/useWebSocket";
import SettingsItem from "../components/SettingsItem";
import SettingsSection from "../components/SettingsSection";
import ApiKeyModal from "../components/ApiKeyModal";
import VoiceSelectionModal from "../components/VoiceSelectionModal";

const SettingsScreen = ({ navigation }) => {
  const [settings, setSettings] = useState({
    apiKeys: {
      groq: "",
      elevenlabs: "",
      porcupine: "",
      weather: "",
      news: "",
    },
    voice: {
      selectedVoice: "rachel",
      language: "en",
      speed: 1.0,
      pitch: 1.0,
    },
    security: {
      voiceAuthEnabled: false,
      sessionTimeout: 30,
      biometricAuth: false,
    },
    notifications: {
      pushEnabled: true,
      soundEnabled: true,
      vibrationEnabled: true,
      commandResponses: true,
      systemAlerts: true,
    },
    general: {
      theme: "dark",
      autoStart: false,
      debugMode: false,
    },
  });

  const [showApiKeyModal, setShowApiKeyModal] = useState(false);
  const [selectedApiKey, setSelectedApiKey] = useState("");
  const [showVoiceModal, setShowVoiceModal] = useState(false);
  const [availableVoices, setAvailableVoices] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  const { sendMessage, isConnected } = useWebSocket({
    onMessage: handleWebSocketMessage,
  });

  function handleWebSocketMessage(message) {
    try {
      const data = JSON.parse(message);
      
      switch (data.type) {
        case "settings_loaded":
          setSettings(data.data.settings || settings);
          break;
        case "settings_saved":
          console.log("Settings saved successfully");
          break;
        case "api_keys_updated":
          setSettings(prev => ({

            ...prev,
            apiKeys: { ...prev.apiKeys, ...data.data.apiKeys }
          }));
          break;
        case "voice_settings_updated":
          setSettings(prev => ({

            ...prev,
            voice: { ...prev.voice, ...data.data.voice }
          }));
          break;
        case "security_settings_updated":
          setSettings(prev => ({

            ...prev,
            security: { ...prev.security, ...data.data.security }
          }));
          break;
        case "notification_settings_updated":
          setSettings(prev => ({

            ...prev,
            notifications: { ...prev.notifications, ...data.data.notifications }
          }));
          break;
        case "voices_list":
          setAvailableVoices(data.data.voices || []);
          break;
        default:
          console.log("Unknown message type:", data.type);
      }
    } catch (error) {
      console.error("Error parsing WebSocket message:", error);
    }
  }

  const loadSettings = useCallback(() => {
    sendMessage({
      type: "settings_load",
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  const loadVoices = useCallback(() => {
    sendMessage({
      type: "voices_list",
      data: {
        provider: "elevenlabs",
      },
    });
  }, [sendMessage]);

  useEffect(() => {
    if (isConnected) {
      loadSettings();
      loadVoices();
    }
  }, [isConnected, loadSettings, loadVoices]);

  const saveSettings = useCallback((category, updatedSettings) => {
    sendMessage({
      type: "settings_save",
      data: {
        user_id: "mobile_user",
        category,
        settings: updatedSettings,
      },
    });
  }, [sendMessage]);

  const handleApiKeyPress = (key) => {
    setSelectedApiKey(key);
    setShowApiKeyModal(true);
  };

  const handleApiKeySave = (key, value) => {
    const updatedApiKeys = { ...settings.apiKeys, [key]: value };
    setSettings(prev => ({

      ...prev,
      apiKeys: updatedApiKeys
    }));
    saveSettings("apiKeys", updatedApiKeys);
    setShowApiKeyModal(false);
  };

  const handleVoiceSelection = () => {
    setShowVoiceModal(true);
  };

  const handleVoiceSave = (voiceSettings) => {
    const updatedVoice = { ...settings.voice, ...voiceSettings };
    setSettings(prev => ({

      ...prev,
      voice: updatedVoice
    }));
    saveSettings("voice", updatedVoice);
    setShowVoiceModal(false);
  };

  const handleSecurityToggle = (setting, value) => {
    const updatedSecurity = { ...settings.security, [setting]: value };
    setSettings(prev => ({

      ...prev,
      security: updatedSecurity
    }));
    saveSettings("security", updatedSecurity);
  };

  const handleNotificationToggle = (setting, value) => {
    const updatedNotifications = { ...settings.notifications, [setting]: value };
    setSettings(prev => ({

      ...prev,
      notifications: updatedNotifications
    }));
    saveSettings("notifications", updatedNotifications);
  };

  const handleGeneralToggle = (setting, value) => {
    const updatedGeneral = { ...settings.general, [setting]: value };
    setSettings(prev => ({

      ...prev,
      general: updatedGeneral
    }));
    saveSettings("general", updatedGeneral);
  };

  const getApiKeyStatus = (key) => {
    const value = settings.apiKeys[key];
    if (!value) return "not_set";
    return value.startsWith("sk-") ? "configured" : "invalid";
  };

  const getApiKeyIcon = (key) => {
    const icons = {
      groq: "chatbubble-ellipses-outline",
      elevenlabs: "mic-outline",
      porcupine: "ear-outline",
      weather: "cloud-outline",
      news: "newspaper-outline",
    };
    return icons[key] || "key-outline";
  };

  const getApiKeyColor = (key) => {
    const status = getApiKeyStatus(key);
    switch (status) {
      case "configured":
        return "#4CAF50";
      case "invalid":
        return "#F44336";
      default:
        return "#9CA3AF";
    }
  };

  const getSelectedVoiceName = () => {
    const voice = availableVoices.find(v => v.voice_id === settings.voice.selectedVoice);
    return voice ? voice.name : "Rachel";
  };

  const renderApiKeysSection = () => {
    return (
      <SettingsSection title="API Keys" icon="key-outline">
        {Object.keys(settings.apiKeys).map(key => (
          <SettingsItem
            key={key}
            title={key.charAt(0).toUpperCase() + key.slice(1)}
            subtitle={getApiKeyStatus(key) === "configured" ? "Configured" : "Not configured"}
            icon={getApiKeyIcon(key)}
            iconColor={getApiKeyColor(key)}
            onPress={() => handleApiKeyPress(key)}
            showArrow={true}
          />
        ))}
      </SettingsSection>
    );
  };

  const renderVoiceSection = () => {
    return (
      <SettingsSection title="Voice Settings" icon="mic-outline">
        <SettingsItem
          title="Voice Selection"
          subtitle={getSelectedVoiceName()}
          icon="person-outline"
          onPress={handleVoiceSelection}
          showArrow={true}
        />
        
        <SettingsItem
          title="Language"
          subtitle={settings.voice.language === "ta" ? "Tamil" : "English"}
          icon="language-outline"
          onPress={() => Alert.alert("Language", "Language selection coming soon!")}
          showArrow={true}
        />
        
        <SettingsItem
          title="Speech Speed"
          subtitle={`${settings.voice.speed}x`}
          icon="speedometer-outline"
          onPress={() => Alert.alert("Speech Speed", "Speed adjustment coming soon!")}
          showArrow={true}
        />
      </SettingsSection>
    );
  };

  const renderSecuritySection = () => {
    return (
      <SettingsSection title="Security" icon="shield-outline">
        <SettingsItem
          title="Voice Authentication"
          subtitle="Enable voice biometric security"
          icon="finger-print-outline"
          toggle={settings.security.voiceAuthEnabled}
          onToggle={(value) => handleSecurityToggle("voiceAuthEnabled", value)}
        />
        
        <SettingsItem
          title="Session Timeout"
          subtitle={`${settings.security.sessionTimeout} minutes`}
          icon="time-outline"
          onPress={() => Alert.alert("Session Timeout", "Session timeout adjustment coming soon!")}
          showArrow={true}
        />
        
        <SettingsItem
          title="Biometric Authentication"
          subtitle="Use fingerprint or face unlock"
          icon="lock-closed-outline"
          toggle={settings.security.biometricAuth}
          onToggle={(value) => handleSecurityToggle("biometricAuth", value)}
        />
      </SettingsSection>
    );
  };

  const renderNotificationsSection = () => {
    return (
      <SettingsSection title="Notifications" icon="notifications-outline">
        <SettingsItem
          title="Push Notifications"
          subtitle="Receive push notifications"
          icon="notifications-outline"
          toggle={settings.notifications.pushEnabled}
          onToggle={(value) => handleNotificationToggle("pushEnabled", value)}
        />
        
        <SettingsItem
          title="Sound Effects"
          subtitle="Play notification sounds"
          icon="volume-high-outline"
          toggle={settings.notifications.soundEnabled}
          onToggle={(value) => handleNotificationToggle("soundEnabled", value)}
        />
        
        <SettingsItem
          title="Vibration"
          subtitle="Vibrate on notifications"
          icon="phone-portrait-outline"
          toggle={settings.notifications.vibrationEnabled}
          onToggle={(value) => handleNotificationToggle("vibrationEnabled", value)}
        />
        
        <SettingsItem
          title="Command Responses"
          subtitle="Notify for command responses"
          icon="chatbubble-outline"
          toggle={settings.notifications.commandResponses}
          onToggle={(value) => handleNotificationToggle("commandResponses", value)}
        />
        
        <SettingsItem
          title="System Alerts"
          subtitle="System status notifications"
          icon="warning-outline"
          toggle={settings.notifications.systemAlerts}
          onToggle={(value) => handleNotificationToggle("systemAlerts", value)}
        />
      </SettingsSection>
    );
  };

  const renderGeneralSection = () => {
    return (
      <SettingsSection title="General" icon="settings-outline">
        <SettingsItem
          title="Theme"
          subtitle={settings.general.theme.charAt(0).toUpperCase() + settings.general.theme.slice(1)}
          icon="color-palette-outline"
          onPress={() => Alert.alert("Theme", "Theme selection coming soon!")}
          showArrow={true}
        />
        
        <SettingsItem
          title="Auto Start"
          subtitle="Start JARVIS on device boot"
          icon="power-outline"
          toggle={settings.general.autoStart}
          onToggle={(value) => handleGeneralToggle("autoStart", value)}
        />
        
        <SettingsItem
          title="Debug Mode"
          subtitle="Enable debug logging"
          icon="bug-outline"
          toggle={settings.general.debugMode}
          onToggle={(value) => handleGeneralToggle("debugMode", value)}
        />
        
        <SettingsItem
          title="About"
          subtitle="JARVIS v1.0.0"
          icon="information-circle-outline"
          onPress={() => Alert.alert("About", "JARVIS AI Assistant\nVersion 1.0.0\n 2024 JARVIS Team")}
          showArrow={true}
        />
      </SettingsSection>
    );
  };

  return (
    <LinearGradient
      colors={["#030a16", "#05162a", "#030a16"]}
      style={styles.container}
    >
      {/* Header */}
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <Text style={styles.title}>Settings</Text>
          <Text style={styles.subtitle}>Configure JARVIS preferences</Text>
        </View>
        <View style={styles.headerRight}>
          <TouchableOpacity
            style={styles.exportButton}
            onPress={() => Alert.alert("Export Settings", "Settings export coming soon!")}
          >
            <Ionicons name="download-outline" size={20} color="#00f2ff" />
          </TouchableOpacity>
        </View>
      </View>

      {/* Settings List */}
      <ScrollView
        style={styles.settingsList}
        contentContainerStyle={{ paddingBottom: 100 }}
        showsVerticalScrollIndicator={false}
      >
        {renderApiKeysSection()}
        {renderVoiceSection()}
        {renderSecuritySection()}
        {renderNotificationsSection()}
        {renderGeneralSection()}
      </ScrollView>

      {/* API Key Modal */}
      <Modal
        visible={showApiKeyModal}
        animationType="slide"
        presentationStyle="pageSheet"
        onRequestClose={() => setShowApiKeyModal(false)}
      >
        <ApiKeyModal
          apiKey={selectedApiKey}
          currentValue={settings.apiKeys[selectedApiKey]}
          onSave={(value) => handleApiKeySave(selectedApiKey, value)}
          onCancel={() => setShowApiKeyModal(false)}
        />
      </Modal>

      {/* Voice Selection Modal */}
      <Modal
        visible={showVoiceModal}
        animationType="slide"
        presentationStyle="pageSheet"
        onRequestClose={() => setShowVoiceModal(false)}
      >
        <VoiceSelectionModal
          voices={availableVoices}
          selectedVoice={settings.voice.selectedVoice}
          language={settings.voice.language}
          speed={settings.voice.speed}
          pitch={settings.voice.pitch}
          onSave={handleVoiceSave}
          onCancel={() => setShowVoiceModal(false)}
        />
      </Modal>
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
    flex: 1,
  },
  title: {
    fontSize: 32,
    fontWeight: "bold",
    color: "#fff",
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
    color: "#9CA3AF",
  },
  headerRight: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  exportButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: "rgba(0, 242, 255, 0.2)",
    justifyContent: "center",
    alignItems: "center",
  },
  settingsList: {
    flex: 1,
    paddingHorizontal: 20,
  },
});

export default SettingsScreen;

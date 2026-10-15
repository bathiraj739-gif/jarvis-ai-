// JARVIS API Key Modal Component
// Modal for configuring API keys

import React, { useState } from "react";
import {
  View,
  Text,
  StyleSheet,
  TextInput,
  TouchableOpacity,
  Alert,
  Modal,
  ScrollView,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";

const ApiKeyModal = ({ apiKey, currentValue, onSave, onCancel }) => {
  const [value, setValue] = useState(currentValue || "");
  const [showPassword, setShowPassword] = useState(false);
  const [isValid, setIsValid] = useState(false);

  const getApiKeyInfo = (key) => {
    const info = {
      groq: {
        name: "Groq API Key",
        description: "For AI chat completion and reasoning",
        placeholder: "sk-...",
        pattern: /^sk-/,
        help: "Get your API key from console.groq.com",
      },
      elevenlabs: {
        name: "ElevenLabs API Key",
        description: "For text-to-speech voice synthesis",
        placeholder: "sk-...",
        pattern: /^sk-/,
        help: "Get your API key from elevenlabs.io",
      },
      porcupine: {
        name: "Porcupine API Key",
        description: "For wake word detection",
        placeholder: "Your Porcupine key",
        pattern: /^.{20,}$/,
        help: "Get your API key from picovoice.ai",
      },
      weather: {
        name: "Weather API Key",
        description: "For weather information",
        placeholder: "Your weather API key",
        pattern: /^.{10,}$/,
        help: "Get your API key from openweathermap.org",
      },
      news: {
        name: "News API Key",
        description: "For news and current events",
        placeholder: "Your news API key",
        pattern: /^.{10,}$/,
        help: "Get your API key from newsapi.org",
      },
    };
    return info[key] || info.groq;
  };

  const validateApiKey = (keyValue, key) => {
    const info = getApiKeyInfo(key);
    return info.pattern.test(keyValue);
  };

  const handleSave = () => {
    if (!value.trim()) {
      // Allow empty values (removing the key)
      onSave(apiKey, "");
      return;
    }

    if (!validateApiKey(value, apiKey)) {
      Alert.alert("Invalid API Key", "Please enter a valid API key for this service.");
      return;
    }

    onSave(apiKey, value.trim());
  };

  const handleRemove = () => {
    Alert.alert(
      "Remove API Key",
      "Are you sure you want to remove this API key?",
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Remove",
          style: "destructive",
          onPress: () => onSave(apiKey, ""),
        },
      ]
    );
  };

  const info = getApiKeyInfo(apiKey);

  React.useEffect(() => {
    setIsValid(validateApiKey(value, apiKey));
  }, [value, apiKey]);

  return (
    <Modal
      visible={true}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={onCancel}
    >
      <LinearGradient
        colors={["#050816", "#1a1f3a", "#0f172a"]}
        style={styles.container}
      >
        {/* Header */}
        <View style={styles.header}>
          <TouchableOpacity style={styles.cancelButton} onPress={onCancel}>
            <Ionicons name="close" size={24} color="#9CA3AF" />
          </TouchableOpacity>
          <Text style={styles.title}>{info.name}</Text>
          <TouchableOpacity style={styles.saveButton} onPress={handleSave}>
            <Ionicons name="checkmark" size={24} color="#9370DB" />
          </TouchableOpacity>
        </View>

        <ScrollView
          style={styles.content}
          contentContainerStyle={{ paddingBottom: 40 }}
          showsVerticalScrollIndicator={false}
        >
          {/* Description */}
          <View style={styles.descriptionContainer}>
            <Text style={styles.description}>{info.description}</Text>
          </View>

          {/* API Key Input */}
          <View style={styles.inputContainer}>
            <Text style={styles.inputLabel}>API Key</Text>
            <View style={styles.inputWrapper}>
              <TextInput
                style={styles.input}
                value={value}
                onChangeText={setValue}
                placeholder={info.placeholder}
                placeholderTextColor="#9CA3AF"
                secureTextEntry={!showPassword}
                autoCapitalize="none"
                autoCorrect={false}
                multiline={false}
              />
              <TouchableOpacity
                style={styles.visibilityButton}
                onPress={() => setShowPassword(!showPassword)}
              >
                <Ionicons
                  name={showPassword ? "eye-off" : "eye"}
                  size={20}
                  color="#9CA3AF"
                />
              </TouchableOpacity>
            </View>
            {value && (
              <Text style={[styles.validationText, { color: isValid ? "#4CAF50" : "#F44336" }]}>
                {isValid ? "✓ Valid API key format" : "✗ Invalid API key format"}
              </Text>
            )}
          </View>

          {/* Help Information */}
          <View style={styles.helpContainer}>
            <View style={styles.helpHeader}>
              <Ionicons name="information-circle-outline" size={20} color="#9370DB" />
              <Text style={styles.helpTitle}>How to get your API key</Text>
            </View>
            <Text style={styles.helpText}>{info.help}</Text>
          </View>

          {/* Security Note */}
          <View style={styles.securityContainer}>
            <View style={styles.securityHeader}>
              <Ionicons name="shield-checkmark-outline" size={20} color="#4CAF50" />
              <Text style={styles.securityTitle}>Security</Text>
            </View>
            <Text style={styles.securityText}>
              Your API keys are encrypted and stored securely on your device. They are only sent to the respective services when needed.
            </Text>
          </View>

          {/* Remove Button */}
          {currentValue && (
            <TouchableOpacity style={styles.removeButton} onPress={handleRemove}>
              <Ionicons name="trash-outline" size={20} color="#F44336" />
              <Text style={styles.removeButtonText}>Remove API Key</Text>
            </TouchableOpacity>
          )}
        </ScrollView>
      </LinearGradient>
    </Modal>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 20,
    paddingTop: 60,
    paddingBottom: 20,
    borderBottomWidth: 1,
    borderBottomColor: "rgba(255, 255, 255, 0.1)",
  },
  cancelButton: {
    padding: 8,
  },
  title: {
    fontSize: 20,
    fontWeight: "bold",
    color: "#fff",
  },
  saveButton: {
    padding: 8,
  },
  content: {
    flex: 1,
    paddingHorizontal: 20,
  },
  descriptionContainer: {
    marginBottom: 32,
  },
  description: {
    fontSize: 16,
    color: "#9CA3AF",
    lineHeight: 24,
  },
  inputContainer: {
    marginBottom: 24,
  },
  inputLabel: {
    fontSize: 16,
    fontWeight: "500",
    color: "#fff",
    marginBottom: 12,
  },
  inputWrapper: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  input: {
    flex: 1,
    padding: 16,
    color: "#fff",
    fontSize: 16,
  },
  visibilityButton: {
    padding: 16,
  },
  validationText: {
    fontSize: 12,
    marginTop: 8,
  },
  helpContainer: {
    backgroundColor: "rgba(147, 112, 219, 0.1)",
    borderRadius: 12,
    padding: 16,
    marginBottom: 24,
    borderWidth: 1,
    borderColor: "rgba(147, 112, 219, 0.3)",
  },
  helpHeader: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 8,
  },
  helpTitle: {
    fontSize: 16,
    fontWeight: "600",
    color: "#9370DB",
    marginLeft: 8,
  },
  helpText: {
    fontSize: 14,
    color: "#9CA3AF",
    lineHeight: 20,
  },
  securityContainer: {
    backgroundColor: "rgba(76, 175, 80, 0.1)",
    borderRadius: 12,
    padding: 16,
    marginBottom: 24,
    borderWidth: 1,
    borderColor: "rgba(76, 175, 80, 0.3)",
  },
  securityHeader: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 8,
  },
  securityTitle: {
    fontSize: 16,
    fontWeight: "600",
    color: "#4CAF50",
    marginLeft: 8,
  },
  securityText: {
    fontSize: 14,
    color: "#9CA3AF",
    lineHeight: 20,
  },
  removeButton: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "rgba(244, 67, 54, 0.1)",
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: "rgba(244, 67, 54, 0.3)",
  },
  removeButtonText: {
    fontSize: 16,
    fontWeight: "600",
    color: "#F44336",
    marginLeft: 8,
  },
});

export default ApiKeyModal;

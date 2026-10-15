// JARVIS Command Input Component
// Custom text input for JARVIS commands with voice integration

import React, { useState, useRef } from "react";
import {
  View,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  Animated,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";

const CommandInput = ({
  onSubmit,
  placeholder = "Ask JARVIS anything...",
  disabled = false,
  showVoiceButton = true,
  onVoicePress,
}) => {
  const [text, setText] = useState("");
  const [isFocused, setIsFocused] = useState(false);
  const inputRef = useRef(null);
  
  const focusAnimation = useRef(new Animated.Value(0)).current;

  const handleSubmit = () => {
    if (text.trim() && onSubmit) {
      onSubmit(text.trim());
      setText("");
    }
  };

  const handleFocus = () => {
    setIsFocused(true);
    Animated.timing(focusAnimation, {
      toValue: 1,
      duration: 200,
      useNativeDriver: false,
    }).start();
  };

  const handleBlur = () => {
    setIsFocused(false);
    Animated.timing(focusAnimation, {
      toValue: 0,
      duration: 200,
      useNativeDriver: false,
    }).start();
  };

  const borderColor = focusAnimation.interpolate({
    inputRange: [0, 1],
    outputRange: ["rgba(147, 112, 219, 0.3)", "rgba(147, 112, 219, 0.8)"],
  });

  const backgroundColor = focusAnimation.interpolate({
    inputRange: [0, 1],
    outputRange: ["rgba(255, 255, 255, 0.05)", "rgba(255, 255, 255, 0.1)"],
  });

  return (
    <View style={styles.container}>
      <Animated.View
        style={[
          styles.inputContainer,
          {
            borderColor,
            backgroundColor,
            opacity: disabled ? 0.5 : 1,
          },
        ]}
      >
        <TextInput
          ref={inputRef}
          style={styles.textInput}
          value={text}
          onChangeText={setText}
          onSubmitEditing={handleSubmit}
          onFocus={handleFocus}
          onBlur={handleBlur}
          placeholder={placeholder}
          placeholderTextColor="#9CA3AF"
          multiline={false}
          maxLength={500}
          editable={!disabled}
          returnKeyType="send"
        />
        
        {text.trim() && (
          <TouchableOpacity
            style={[styles.sendButton, { opacity: disabled ? 0.5 : 1 }]}
            onPress={handleSubmit}
            disabled={disabled}
          >
            <Ionicons name="send" size={20} color="#9370DB" />
          </TouchableOpacity>
        )}
      </Animated.View>
      
      {showVoiceButton && !text && onVoicePress && (
        <TouchableOpacity
          style={[styles.voiceButton, { opacity: disabled ? 0.5 : 1 }]}
          onPress={onVoicePress}
          disabled={disabled}
        >
          <Ionicons name="mic" size={20} color="#9CA3AF" />
        </TouchableOpacity>
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  inputContainer: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    borderWidth: 1,
    borderRadius: 25,
    paddingHorizontal: 15,
    paddingVertical: 12,
    minHeight: 50,
  },
  textInput: {
    flex: 1,
    color: "#fff",
    fontSize: 16,
    padding: 0,
  },
  sendButton: {
    padding: 8,
    borderRadius: 15,
    backgroundColor: "rgba(147, 112, 219, 0.2)",
  },
  voiceButton: {
    width: 50,
    height: 50,
    borderRadius: 25,
    backgroundColor: "rgba(255, 255, 255, 0.1)",
    justifyContent: "center",
    alignItems: "center",
  },
});

export default CommandInput;

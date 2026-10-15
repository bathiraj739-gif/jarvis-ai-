// JARVIS Memory Search Component
// Search input for memories with real-time filtering

import React, { useState, useEffect } from "react";
import {
  View,
  TextInput,
  StyleSheet,
  Animated,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";

const MemorySearch = ({ value, onChangeText, placeholder = "Search memories..." }) => {
  const [isFocused, setIsFocused] = useState(false);
  const focusAnimation = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    Animated.timing(focusAnimation, {
      toValue: isFocused ? 1 : 0,
      duration: 200,
      useNativeDriver: false,
    }).start();
  }, [isFocused]);

  const borderColor = focusAnimation.interpolate({
    inputRange: [0, 1],
    outputRange: ["rgba(147, 112, 219, 0.3)", "rgba(147, 112, 219, 0.8)"],
  });

  const backgroundColor = focusAnimation.interpolate({
    inputRange: [0, 1],
    outputRange: ["rgba(255, 255, 255, 0.05)", "rgba(255, 255, 255, 0.1)"],
  });

  const iconScale = focusAnimation.interpolate({
    inputRange: [0, 1],
    outputRange: [1, 1.1],
  });

  return (
    <Animated.View
      style={[
        styles.container,
        {
          borderColor,
          backgroundColor,
        },
      ]}
    >
      <Animated.View style={[styles.iconContainer, { transform: [{ scale: iconScale }] }]}>
        <Ionicons name="search" size={20} color="#9CA3AF" />
      </Animated.View>
      
      <TextInput
        style={styles.input}
        value={value}
        onChangeText={onChangeText}
        onFocus={() => setIsFocused(true)}
        onBlur={() => setIsFocused(false)}
        placeholder={placeholder}
        placeholderTextColor="#9CA3AF"
        multiline={false}
        maxLength={100}
        returnKeyType="search"
        clearButtonMode="while-editing"
      />
      
      {value.length > 0 && (
        <TouchableOpacity
          style={styles.clearButton}
          onPress={() => onChangeText("")}
        >
          <Ionicons name="close-circle" size={18} color="#9CA3AF" />
        </TouchableOpacity>
      )}
    </Animated.View>
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    borderWidth: 1,
    borderRadius: 25,
    paddingHorizontal: 16,
    paddingVertical: 12,
    minHeight: 50,
  },
  iconContainer: {
    marginRight: 12,
  },
  input: {
    flex: 1,
    color: "#fff",
    fontSize: 16,
    padding: 0,
  },
  clearButton: {
    padding: 4,
    marginLeft: 8,
  },
});

export default MemorySearch;

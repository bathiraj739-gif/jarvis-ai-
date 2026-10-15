// JARVIS Mood Indicator Component
// Visual mood indicator with animations

import React, { useEffect, useRef } from "react";
import {
  View,
  Text,
  StyleSheet,
  Animated,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";

const MoodIndicator = ({ mood = "neutral", size = "medium", showLabel = true }) => {
  const pulseAnimation = useRef(new Animated.Value(1)).current;
  const glowAnimation = useRef(new Animated.Value(0.3)).current;

  useEffect(() => {
    // Pulse animation
    const pulseSequence = Animated.loop(
      Animated.sequence([
        Animated.timing(pulseAnimation, {
          toValue: 1.2,
          duration: 2000,
          useNativeDriver: true,
        }),
        Animated.timing(pulseAnimation, {
          toValue: 1,
          duration: 2000,
          useNativeDriver: true,
        }),
      ])
    );
    pulseSequence.start();
    return () => pulseSequence.stop();
  }, []);

  useEffect(() => {
    // Glow animation
    const glowSequence = Animated.loop(
      Animated.sequence([
        Animated.timing(glowAnimation, {
          toValue: 0.8,
          duration: 1500,
          useNativeDriver: true,
        }),
        Animated.timing(glowAnimation, {
          toValue: 0.3,
          duration: 1500,
          useNativeDriver: true,
        }),
      ])
    );
    glowSequence.start();
    return () => glowSequence.stop();
  }, []);

  const getMoodInfo = () => {
    switch (mood) {
      case "happy":
        return {
          color: "#FFD700",
          icon: "😊",
          label: "Happy",
          description: "Feeling cheerful and positive",
        };
      case "thinking":
        return {
          color: "#87CEEB",
          icon: "🤔",
          label: "Thinking",
          description: "Processing information",
        };
      case "concerned":
        return {
          color: "#FF6B6B",
          icon: "😟",
          label: "Concerned",
          description: "Worried about something",
        };
      case "excited":
        return {
          color: "#FF69B4",
          icon: "🤩",
          label: "Excited",
          description: "Feeling enthusiastic",
        };
      case "processing":
        return {
          color: "#FF9800",
          icon: "⚡",
          label: "Processing",
          description: "Working on your request",
        };
      case "sleeping":
        return {
          color: "#9CA3AF",
          icon: "😴",
          label: "Sleeping",
          description: "In standby mode",
        };
      default:
        return {
          color: "#9370DB",
          icon: "😐",
          label: "Neutral",
          description: "Ready to assist",
        };
    }
  };

  const getSizeStyles = () => {
    switch (size) {
      case "small":
        return {
          container: styles.smallContainer,
          indicator: styles.smallIndicator,
          icon: styles.smallIcon,
          label: styles.smallLabel,
        };
      case "large":
        return {
          container: styles.largeContainer,
          indicator: styles.largeIndicator,
          icon: styles.largeIcon,
          label: styles.largeLabel,
        };
      default:
        return {
          container: styles.mediumContainer,
          indicator: styles.mediumIndicator,
          icon: styles.mediumIcon,
          label: styles.mediumLabel,
        };
    }
  };

  const moodInfo = getMoodInfo();
  const sizeStyles = getSizeStyles();

  return (
    <View style={[styles.container, sizeStyles.container]}>
      <Animated.View
        style={[
          styles.indicator,
          sizeStyles.indicator,
          {
            transform: [{ scale: pulseAnimation }],
          },
        ]}
      >
        {/* Glow effect */}
        <Animated.View
          style={[
            styles.glow,
            {
              opacity: glowAnimation,
              backgroundColor: moodInfo.color,
            },
          ]}
        />

        {/* Main indicator */}
        <LinearGradient
          colors={[moodInfo.color, `${moodInfo.color}88`]}
          style={styles.gradient}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 1 }}
        />

        {/* Mood icon */}
        <Text style={[styles.icon, sizeStyles.icon]}>{moodInfo.icon}</Text>
      </Animated.View>

      {showLabel && (
        <View style={styles.textContainer}>
          <Text style={[styles.label, sizeStyles.label]}>{moodInfo.label}</Text>
        </View>
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  indicator: {
    position: "relative",
    justifyContent: "center",
    alignItems: "center",
    borderRadius: 20,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.3,
    shadowRadius: 4,
    elevation: 4,
  },
  glow: {
    position: "absolute",
    width: "100%",
    height: "100%",
    borderRadius: 20,
    blurRadius: 8,
  },
  gradient: {
    position: "absolute",
    width: "100%",
    height: "100%",
    borderRadius: 20,
  },
  icon: {
    fontSize: 16,
    textAlign: "center",
    lineHeight: 20,
  },
  textContainer: {
    flexDirection: "column",
  },
  label: {
    fontSize: 12,
    fontWeight: "600",
    color: "#fff",
  },

  // Small size styles
  smallContainer: {
    gap: 6,
  },
  smallIndicator: {
    width: 24,
    height: 24,
    borderRadius: 12,
  },
  smallIcon: {
    fontSize: 12,
    lineHeight: 16,
  },
  smallLabel: {
    fontSize: 10,
  },

  // Medium size styles
  mediumContainer: {
    gap: 8,
  },
  mediumIndicator: {
    width: 32,
    height: 32,
    borderRadius: 16,
  },
  mediumIcon: {
    fontSize: 16,
    lineHeight: 20,
  },
  mediumLabel: {
    fontSize: 12,
  },

  // Large size styles
  largeContainer: {
    gap: 10,
  },
  largeIndicator: {
    width: 40,
    height: 40,
    borderRadius: 20,
  },
  largeIcon: {
    fontSize: 20,
    lineHeight: 24,
  },
  largeLabel: {
    fontSize: 14,
  },
});

export default MoodIndicator;


// JARVIS Status Indicator Component
// Visual status indicator with animation

import React, { useEffect, useRef } from "react";
import { View, Animated, StyleSheet } from "react-native";

const StatusIndicator = ({ 
  isActive = false, 
  color = "#9370DB", 
  size = "medium",
  showPulse = true,
}) => {
  const pulseAnimation = useRef(new Animated.Value(1)).current;
  const scaleAnimation = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    if (isActive && showPulse) {
      // Start pulse animation
      const pulseSequence = Animated.loop(
        Animated.sequence([
          Animated.timing(pulseAnimation, {
            toValue: 1.3,
            duration: 1000,
            useNativeDriver: true,
          }),
          Animated.timing(pulseAnimation, {
            toValue: 1,
            duration: 1000,
            useNativeDriver: true,
          }),
        ])
      );
      pulseSequence.start();

      return () => pulseSequence.stop();
    } else {
      // Reset animations
      Animated.timing(pulseAnimation, {
        toValue: 1,
        duration: 200,
        useNativeDriver: true,
      }).start();
    }
  }, [isActive, showPulse]);

  const getSizeStyles = () => {
    switch (size) {
      case "small":
        return {
          container: styles.smallContainer,
          dot: styles.smallDot,
          pulse: styles.smallPulse,
        };
      case "large":
        return {
          container: styles.largeContainer,
          dot: styles.largeDot,
          pulse: styles.largePulse,
        };
      default:
        return {
          container: styles.mediumContainer,
          dot: styles.mediumDot,
          pulse: styles.mediumPulse,
        };
    }
  };

  const sizeStyles = getSizeStyles();

  return (
    <View style={[styles.container, sizeStyles.container]}>
      {/* Pulse effect */}
      {isActive && showPulse && (
        <Animated.View
          style={[
            styles.pulse,
            sizeStyles.pulse,
            {
              backgroundColor: color,
              opacity: pulseAnimation.interpolate({
                inputRange: [1, 1.3],
                outputRange: [0.3, 0],
              }),
              transform: [{ scale: pulseAnimation }],
            },
          ]}
        />
      )}
      
      {/* Main dot */}
      <View
        style={[
          styles.dot,
          sizeStyles.dot,
          {
            backgroundColor: isActive ? color : "rgba(255, 255, 255, 0.2)",
            transform: [{ scale: scaleAnimation }],
          },
        ]}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    justifyContent: "center",
    alignItems: "center",
  },
  dot: {
    borderRadius: 999,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.2,
    shadowRadius: 2,
    elevation: 2,
  },
  pulse: {
    position: "absolute",
    borderRadius: 999,
  },
  // Small size styles
  smallContainer: {
    width: 16,
    height: 16,
  },
  smallDot: {
    width: 8,
    height: 8,
  },
  smallPulse: {
    width: 16,
    height: 16,
  },
  // Medium size styles
  mediumContainer: {
    width: 24,
    height: 24,
  },
  mediumDot: {
    width: 12,
    height: 12,
  },
  mediumPulse: {
    width: 24,
    height: 24,
  },
  // Large size styles
  largeContainer: {
    width: 32,
    height: 32,
  },
  largeDot: {
    width: 16,
    height: 16,
  },
  largePulse: {
    width: 32,
    height: 32,
  },
});

export default StatusIndicator;

// JARVIS Status Card Component
// Display system status information

import React from "react";
import { View, Text, StyleSheet } from "react-native";
import { Ionicons } from "@expo/vector-icons";

const StatusCard = ({
  title,
  value,
  icon,
  color = "#9370DB",
  size = "medium",
  trend = null,
}) => {
  const getSizeStyles = () => {
    switch (size) {
      case "small":
        return {
          container: styles.smallContainer,
          title: styles.smallTitle,
          value: styles.smallValue,
          icon: 16,
        };
      case "large":
        return {
          container: styles.largeContainer,
          title: styles.largeTitle,
          value: styles.largeValue,
          icon: 24,
        };
      default:
        return {
          container: styles.mediumContainer,
          title: styles.mediumTitle,
          value: styles.mediumValue,
          icon: 20,
        };
    }
  };

  const sizeStyles = getSizeStyles();

  const getTrendIcon = () => {
    if (!trend) return null;
    
    return (
      <Ionicons
        name={trend > 0 ? "trending-up" : "trending-down"}
        size={12}
        color={trend > 0 ? "#4CAF50" : "#F44336"}
      />
    );
  };

  return (
    <View style={[styles.container, sizeStyles.container]}>
      <View style={styles.header}>
        <Ionicons
          name={icon}
          size={sizeStyles.icon}
          color={color}
          style={styles.icon}
        />
        <Text style={[styles.title, sizeStyles.title]}>{title}</Text>
      </View>
      
      <View style={styles.valueContainer}>
        <Text style={[styles.value, sizeStyles.value, { color }]}>
          {value}
        </Text>
        {getTrendIcon()}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 15,
    padding: 15,
    alignItems: "center",
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  header: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 8,
  },
  icon: {
    marginRight: 8,
  },
  title: {
    color: "#9CA3AF",
    fontSize: 12,
    fontWeight: "500",
  },
  valueContainer: {
    flexDirection: "row",
    alignItems: "center",
    gap: 5,
  },
  value: {
    fontWeight: "bold",
  },
  // Small size styles
  smallContainer: {
    padding: 10,
    minWidth: 80,
  },
  smallTitle: {
    fontSize: 10,
  },
  smallValue: {
    fontSize: 14,
  },
  // Medium size styles
  mediumContainer: {
    padding: 15,
    minWidth: 100,
  },
  mediumTitle: {
    fontSize: 12,
  },
  mediumValue: {
    fontSize: 18,
  },
  // Large size styles
  largeContainer: {
    padding: 20,
    minWidth: 120,
  },
  largeTitle: {
    fontSize: 14,
  },
  largeValue: {
    fontSize: 22,
  },
});

export default StatusCard;

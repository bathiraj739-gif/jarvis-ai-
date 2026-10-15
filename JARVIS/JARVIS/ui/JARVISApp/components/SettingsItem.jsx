// JARVIS Settings Item Component
// Individual setting item with toggle or navigation

import React from "react";
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Switch,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";

const SettingsItem = ({
  title,
  subtitle,
  icon,
  iconColor = "#9CA3AF",
  onPress,
  toggle,
  onToggle,
  showArrow = false,
}) => {
  const handleToggle = (value) => {
    onToggle?.(value);
  };

  return (
    <TouchableOpacity style={styles.container} onPress={onPress} disabled={toggle !== undefined}>
      <View style={styles.content}>
        <View style={styles.leftContent}>
          <View style={[styles.iconContainer, { backgroundColor: `${iconColor}20` }]}>
            <Ionicons name={icon} size={20} color={iconColor} />
          </View>
          <View style={styles.textContainer}>
            <Text style={styles.title}>{title}</Text>
            {subtitle && <Text style={styles.subtitle}>{subtitle}</Text>}
          </View>
        </View>
        
        <View style={styles.rightContent}>
          {toggle !== undefined ? (
            <Switch
              value={toggle}
              onValueChange={handleToggle}
              trackColor={{ false: "#9CA3AF", true: "#9370DB" }}
              thumbColor="#fff"
            />
          ) : showArrow ? (
            <Ionicons name="chevron-forward" size={20} color="#9CA3AF" />
          ) : null}
        </View>
      </View>
    </TouchableOpacity>
  );
};

const styles = StyleSheet.create({
  container: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    padding: 16,
    marginBottom: 8,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  content: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  leftContent: {
    flexDirection: "row",
    alignItems: "center",
    flex: 1,
  },
  iconContainer: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
    marginRight: 16,
  },
  textContainer: {
    flex: 1,
  },
  title: {
    fontSize: 16,
    fontWeight: "500",
    color: "#fff",
    marginBottom: 2,
  },
  subtitle: {
    fontSize: 14,
    color: "#9CA3AF",
  },
  rightContent: {
    alignItems: "center",
  },
});

export default SettingsItem;

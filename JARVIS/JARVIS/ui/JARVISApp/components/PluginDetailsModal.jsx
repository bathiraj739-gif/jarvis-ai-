// JARVIS Plugin Details Modal Component
// Display detailed plugin information

import React from "react";
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Modal,
  Switch,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";

const PluginDetailsModal = ({ plugin, onClose }) => {
  if (!plugin) return null;

  const getPluginIcon = (category) => {
    const icons = {
      "smart-home": "home-outline",
      "crypto": "trending-up-outline",
      "fitness": "fitness-outline",
      "study": "book-outline",
      "productivity": "checkmark-circle-outline",
      "entertainment": "play-circle-outline",
      "security": "shield-outline",
      "utility": "build-outline",
      "default": "extension-puzzle-outline",
    };
    return icons[category] || icons.default;
  };

  const getCategoryColor = (category) => {
    const colors = {
      "smart-home": "#4CAF50",
      "crypto": "#FFD700",
      "fitness": "#FF6B6B",
      "study": "#2196F3",
      "productivity": "#9C27B0",
      "entertainment": "#FF9800",
      "security": "#F44336",
      "utility": "#607D8B",
      "default": "#9370DB",
    };
    return colors[category] || colors.default;
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "enabled":
        return "#4CAF50";
      case "disabled":
        return "#F44336";
      case "error":
        return "#FF9800";
      default:
        return "#9CA3AF";
    }
  };

  return (
    <Modal
      visible={true}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={onClose}
    >
      <LinearGradient
        colors={["#050816", "#1a1f3a", "#0f172a"]}
        style={styles.container}
      >
        {/* Header */}
        <View style={styles.header}>
          <TouchableOpacity style={styles.closeButton} onPress={onClose}>
            <Ionicons name="close" size={24} color="#9CA3AF" />
          </TouchableOpacity>
          <Text style={styles.title}>Plugin Details</Text>
          <View style={styles.placeholder} />
        </View>

        <ScrollView
          style={styles.content}
          contentContainerStyle={{ paddingBottom: 40 }}
          showsVerticalScrollIndicator={false}
        >
          {/* Plugin Header */}
          <View style={styles.pluginHeader}>
            <View style={[styles.pluginIcon, { backgroundColor: getCategoryColor(plugin.category) + "20" }]}>
              <Ionicons
                name={getPluginIcon(plugin.category)}
                size={32}
                color={getCategoryColor(plugin.category)}
              />
            </View>
            <View style={styles.pluginInfo}>
              <Text style={styles.pluginName}>{plugin.name}</Text>
              <Text style={styles.pluginCategory}>
                {plugin.category?.replace("-", " ").charAt(0).toUpperCase() + plugin.category?.replace("-", " ").slice(1) || "General"}
              </Text>
              <View style={styles.pluginStatus}>
                <View style={[styles.statusDot, { backgroundColor: getStatusColor(plugin.status) }]} />
                <Text style={[styles.statusText, { color: getStatusColor(plugin.status) }]}>
                  {plugin.status?.charAt(0).toUpperCase() + plugin.status?.slice(1) || "Unknown"}
                </Text>
              </View>
            </View>
          </View>

          {/* Description */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Description</Text>
            <Text style={styles.description}>
              {plugin.description || "No description available for this plugin."}
            </Text>
          </View>

          {/* Author & Version */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Information</Text>
            <View style={styles.infoGrid}>
              <View style={styles.infoItem}>
                <Text style={styles.infoLabel}>Author</Text>
                <Text style={styles.infoValue}>{plugin.author || "Unknown"}</Text>
              </View>
              <View style={styles.infoItem}>
                <Text style={styles.infoLabel}>Version</Text>
                <Text style={styles.infoValue}>{plugin.version || "1.0.0"}</Text>
              </View>
              <View style={styles.infoItem}>
                <Text style={styles.infoLabel}>Type</Text>
                <Text style={styles.infoValue}>{plugin.type || "user"}</Text>
              </View>
              <View style={styles.infoItem}>
                <Text style={styles.infoLabel}>License</Text>
                <Text style={styles.infoValue}>{plugin.license || "MIT"}</Text>
              </View>
            </View>
          </View>

          {/* Capabilities */}
          {plugin.capabilities && plugin.capabilities.length > 0 && (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Capabilities</Text>
              <View style={styles.capabilitiesContainer}>
                {plugin.capabilities.map((capability, index) => (
                  <View key={index} style={styles.capabilityItem}>
                    <Ionicons name="checkmark-circle" size={16} color="#4CAF50" />
                    <Text style={styles.capabilityText}>{capability}</Text>
                  </View>
                ))}
              </View>
            </View>
          )}

          {/* Configuration */}
          {plugin.config_schema && (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Configuration</Text>
              <Text style={styles.configDescription}>
                This plugin requires configuration to function properly.
              </Text>
              <TouchableOpacity style={styles.configureButton}>
                <Ionicons name="settings-outline" size={20} color="#fff" />
                <Text style={styles.configureButtonText}>Configure Plugin</Text>
              </TouchableOpacity>
            </View>
          )}

          {/* Statistics */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Statistics</Text>
            <View style={styles.statsGrid}>
              <View style={styles.statItem}>
                <Text style={styles.statNumber}>{plugin.usage_count || 0}</Text>
                <Text style={styles.statLabel}>Uses</Text>
              </View>
              <View style={styles.statItem}>
                <Text style={styles.statNumber}>{plugin.success_rate || 100}%</Text>
                <Text style={styles.statLabel}>Success Rate</Text>
              </View>
              <View style={styles.statItem}>
                <Text style={styles.statNumber}>{plugin.avg_response_time || 0}ms</Text>
                <Text style={styles.statLabel}>Avg Response</Text>
              </View>
            </View>
          </View>

          {/* Permissions */}
          {plugin.permissions && plugin.permissions.length > 0 && (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Permissions</Text>
              <View style={styles.permissionsContainer}>
                {plugin.permissions.map((permission, index) => (
                  <View key={index} style={styles.permissionItem}>
                    <Ionicons name="shield-outline" size={16} color="#FF9800" />
                    <Text style={styles.permissionText}>{permission}</Text>
                  </View>
                ))}
              </View>
            </View>
          )}

          {/* Actions */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Actions</Text>
            <View style={styles.actionsContainer}>
              <TouchableOpacity style={styles.actionButton}>
                <Ionicons name="refresh-outline" size={20} color="#9370DB" />
                <Text style={styles.actionButtonText}>Restart Plugin</Text>
              </TouchableOpacity>
              <TouchableOpacity style={styles.actionButton}>
                <Ionicons name="document-text-outline" size={20} color="#9370DB" />
                <Text style={styles.actionButtonText}>View Logs</Text>
              </TouchableOpacity>
              <TouchableOpacity style={styles.actionButton}>
                <Ionicons name="help-circle-outline" size={20} color="#9370DB" />
                <Text style={styles.actionButtonText}>Help & Support</Text>
              </TouchableOpacity>
            </View>
          </View>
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
  closeButton: {
    padding: 8,
  },
  title: {
    fontSize: 20,
    fontWeight: "bold",
    color: "#fff",
  },
  placeholder: {
    width: 40,
  },
  content: {
    flex: 1,
    paddingHorizontal: 20,
  },
  pluginHeader: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 32,
    padding: 20,
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 15,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  pluginIcon: {
    width: 64,
    height: 64,
    borderRadius: 32,
    justifyContent: "center",
    alignItems: "center",
    marginRight: 16,
  },
  pluginInfo: {
    flex: 1,
  },
  pluginName: {
    fontSize: 24,
    fontWeight: "bold",
    color: "#fff",
    marginBottom: 4,
  },
  pluginCategory: {
    fontSize: 14,
    color: "#9CA3AF",
    marginBottom: 8,
  },
  pluginStatus: {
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
    fontWeight: "500",
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: "600",
    color: "#fff",
    marginBottom: 12,
  },
  description: {
    fontSize: 16,
    color: "#9CA3AF",
    lineHeight: 24,
  },
  infoGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 16,
  },
  infoItem: {
    flex: 1,
    minWidth: "45%",
  },
  infoLabel: {
    fontSize: 12,
    color: "#9CA3AF",
    marginBottom: 4,
  },
  infoValue: {
    fontSize: 16,
    color: "#fff",
    fontWeight: "500",
  },
  capabilitiesContainer: {
    gap: 12,
  },
  capabilityItem: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  capabilityText: {
    fontSize: 14,
    color: "#fff",
  },
  configDescription: {
    fontSize: 14,
    color: "#9CA3AF",
    marginBottom: 16,
  },
  configureButton: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#9370DB",
    borderRadius: 12,
    padding: 16,
    gap: 8,
  },
  configureButtonText: {
    fontSize: 16,
    fontWeight: "600",
    color: "#fff",
  },
  statsGrid: {
    flexDirection: "row",
    justifyContent: "space-around",
  },
  statItem: {
    alignItems: "center",
  },
  statNumber: {
    fontSize: 24,
    fontWeight: "bold",
    color: "#9370DB",
    marginBottom: 4,
  },
  statLabel: {
    fontSize: 12,
    color: "#9CA3AF",
  },
  permissionsContainer: {
    gap: 8,
  },
  permissionItem: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  permissionText: {
    fontSize: 14,
    color: "#9CA3AF",
  },
  actionsContainer: {
    gap: 12,
  },
  actionButton: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "rgba(147, 112, 219, 0.1)",
    borderRadius: 12,
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: "rgba(147, 112, 219, 0.3)",
  },
  actionButtonText: {
    fontSize: 16,
    fontWeight: "500",
    color: "#9370DB",
  },
});

export default PluginDetailsModal;

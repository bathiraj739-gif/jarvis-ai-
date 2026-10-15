// JARVIS Plugin Card Component
// Display individual plugin information with controls

import React from "react";
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Switch,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";

const PluginCard = ({
  plugin,
  onToggle,
  onDetails,
  onConfigure,
  onUninstall,
  icon = "extension-puzzle-outline",
  color = "#9370DB",
}) => {
  const handlePress = () => {
    onDetails?.(plugin);
  };

  const handleToggle = () => {
    onToggle?.(plugin);
  };

  const handleConfigure = () => {
    onConfigure?.(plugin);
  };

  const handleUninstall = () => {
    onUninstall?.(plugin);
  };

  const getStatusColor = () => {
    if (!plugin.enabled) return "#9CA3AF";
    if (plugin.loaded) return "#4CAF50";
    return "#FF9800";
  };

  const getStatusText = () => {
    if (!plugin.enabled) return "Disabled";
    if (plugin.loaded) return "Active";
    return "Loading";
  };

  return (
    <TouchableOpacity style={styles.container} onPress={handlePress}>
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <View style={[styles.iconContainer, { backgroundColor: `${color}20` }]}>
            <Ionicons name={icon} size={24} color={color} />
          </View>
          <View style={styles.pluginInfo}>
            <Text style={styles.pluginName}>{plugin.name}</Text>
            <Text style={styles.pluginDescription}>
              {plugin.description?.substring(0, 60) + "..." || "No description"}
            </Text>
          </View>
        </View>
        
        <View style={styles.headerRight}>
          <View style={styles.statusContainer}>
            <View style={[styles.statusDot, { backgroundColor: getStatusColor() }]} />
            <Text style={[styles.statusText, { color: getStatusColor() }]}>
              {getStatusText()}
            </Text>
          </View>
          
          <Switch
            value={plugin.enabled}
            onValueChange={handleToggle}
            trackColor={{ false: "#9CA3AF", true: color }}
            thumbColor="#fff"
          />
        </View>
      </View>

      {/* Plugin Details */}
      <View style={styles.details}>
        <View style={styles.detailItem}>
          <Ionicons name="person-outline" size={16} color="#9CA3AF" />
          <Text style={styles.detailText}>{plugin.author || "Unknown"}</Text>
        </View>
        <View style={styles.detailItem}>
          <Ionicons name="code-outline" size={16} color="#9CA3AF" />
          <Text style={styles.detailText}>v{plugin.version || "1.0.0"}</Text>
        </View>
        <View style={styles.detailItem}>
          <Ionicons name="folder-outline" size={16} color="#9CA3AF" />
          <Text style={styles.detailText}>
            {plugin.category?.replace("-", " ") || "General"}
          </Text>
        </View>
      </View>

      {/* Plugin Stats */}
      {plugin.usage_count !== undefined && (
        <View style={styles.stats}>
          <View style={styles.statItem}>
            <Text style={styles.statNumber}>{plugin.usage_count}</Text>
            <Text style={styles.statLabel}>Uses</Text>
          </View>
          {plugin.success_rate !== undefined && (
            <View style={styles.statItem}>
              <Text style={styles.statNumber}>{plugin.success_rate}%</Text>
              <Text style={styles.statLabel}>Success</Text>
            </View>
          )}
        </View>
      )}

      {/* Actions */}
      <View style={styles.actions}>
        <TouchableOpacity
          style={[styles.actionButton, styles.configureButton]}
          onPress={handleConfigure}
          disabled={!plugin.enabled}
        >
          <Ionicons name="settings-outline" size={16} color="#9370DB" />
          <Text style={styles.actionButtonText}>Configure</Text>
        </TouchableOpacity>
        
        {plugin.type !== "system" && (
          <TouchableOpacity
            style={[styles.actionButton, styles.uninstallButton]}
            onPress={handleUninstall}
          >
            <Ionicons name="trash-outline" size={16} color="#F44336" />
            <Text style={[styles.actionButtonText, styles.uninstallButtonText]}>
              Uninstall
            </Text>
          </TouchableOpacity>
        )}
      </View>
    </TouchableOpacity>
  );
};

const styles = StyleSheet.create({
  container: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 15,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    marginBottom: 12,
  },
  headerLeft: {
    flex: 1,
    marginRight: 12,
  },
  iconContainer: {
    width: 48,
    height: 48,
    borderRadius: 24,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: 12,
  },
  pluginInfo: {
    flex: 1,
  },
  pluginName: {
    fontSize: 18,
    fontWeight: "600",
    color: "#fff",
    marginBottom: 4,
  },
  pluginDescription: {
    fontSize: 14,
    color: "#9CA3AF",
    lineHeight: 20,
  },
  headerRight: {
    alignItems: "flex-end",
    gap: 8,
  },
  statusContainer: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 4,
  },
  statusDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    marginRight: 6,
  },
  statusText: {
    fontSize: 12,
    fontWeight: "500",
  },
  details: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginBottom: 12,
  },
  detailItem: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  detailText: {
    fontSize: 12,
    color: "#9CA3AF",
  },
  stats: {
    flexDirection: "row",
    justifyContent: "space-around",
    marginBottom: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: "rgba(255, 255, 255, 0.1)",
  },
  statItem: {
    alignItems: "center",
  },
  statNumber: {
    fontSize: 16,
    fontWeight: "bold",
    color: "#9370DB",
    marginBottom: 2,
  },
  statLabel: {
    fontSize: 10,
    color: "#9CA3AF",
  },
  actions: {
    flexDirection: "row",
    justifyContent: "flex-end",
    gap: 12,
  },
  actionButton: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    gap: 6,
  },
  configureButton: {
    backgroundColor: "rgba(147, 112, 219, 0.2)",
  },
  actionButtonText: {
    fontSize: 12,
    fontWeight: "500",
    color: "#9370DB",
  },
  uninstallButton: {
    backgroundColor: "rgba(244, 67, 54, 0.1)",
  },
  uninstallButtonText: {
    color: "#F44336",
  },
});

export default PluginCard;

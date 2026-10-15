// JARVIS React Native Plugin Screen
// Installed plugins, enable/disable toggle functionality

import React, { useState, useEffect, useCallback } from "react";
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  RefreshControl,
  Switch,
  Modal,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";
import { useWebSocket } from "../hooks/useWebSocket";
import PluginCard from "../components/PluginCard";
import PluginDetailsModal from "../components/PluginDetailsModal";
import FilterChip from "../components/FilterChip";
import StatusIndicator from "../components/StatusIndicator";

const PluginScreen = ({ navigation }) => {
  const [plugins, setPlugins] = useState([]);
  const [filteredPlugins, setFilteredPlugins] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [selectedStatus, setSelectedStatus] = useState("all");
  const [isLoading, setIsLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [showDetailsModal, setShowDetailsModal] = useState(false);
  const [selectedPlugin, setSelectedPlugin] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [categories, setCategories] = useState([]);
  const [stats, setStats] = useState({
    totalPlugins: 0,
    enabledPlugins: 0,
    disabledPlugins: 0,
    systemPlugins: 0,
    userPlugins: 0,
  });

  const { sendMessage, isConnected } = useWebSocket({
    onMessage: handleWebSocketMessage,
  });

  function handleWebSocketMessage(message) {
    try {
      const data = JSON.parse(message);
      
      switch (data.type) {
        case "plugin_list":
          setPlugins(data.data.plugins || []);
          setFilteredPlugins(data.data.plugins || []);
          break;
        case "plugin_enabled":
          handlePluginStatusUpdate(data.data.plugin_id, true);
          break;
        case "plugin_disabled":
          handlePluginStatusUpdate(data.data.plugin_id, false);
          break;
        case "plugin_loaded":
          const loadedPlugin = data.data.plugin;
          setPlugins(prev => prev.map(p => 
            p.id === loadedPlugin.id ? { ...p, loaded: true, enabled: true } : p
          ));
          setFilteredPlugins(prev => prev.map(p => 
            p.id === loadedPlugin.id ? { ...p, loaded: true, enabled: true } : p
          ));
          break;
        case "plugin_unloaded":
          const unloadedPlugin = data.data.plugin;
          setPlugins(prev => prev.map(p => 
            p.id === unloadedPlugin.id ? { ...p, loaded: false, enabled: false } : p
          ));
          setFilteredPlugins(prev => prev.map(p => 
            p.id === unloadedPlugin.id ? { ...p, loaded: false, enabled: false } : p
          ));
          break;
        case "plugin_categories":
          setCategories(data.data.categories || []);
          break;
        case "plugin_stats":
          setStats(data.data.statistics || {});
          break;
        default:
          console.log("Unknown message type:", data.type);
      }
    } catch (error) {
      console.error("Error parsing WebSocket message:", error);
    }
  }

  const handlePluginStatusUpdate = (pluginId, enabled) => {
    setPlugins(prev => prev.map(plugin => 
      plugin.id === pluginId ? { ...plugin, enabled } : plugin
    ));
    setFilteredPlugins(prev => prev.map(plugin => 
      plugin.id === pluginId ? { ...plugin, enabled } : plugin
    ));
  };

  const loadPlugins = useCallback(() => {
    sendMessage({
      type: "plugin_list",
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  const loadCategories = useCallback(() => {
    sendMessage({
      type: "plugin_categories",
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  const loadStats = useCallback(() => {
    sendMessage({
      type: "plugin_stats",
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  useEffect(() => {
    if (isConnected) {
      loadPlugins();
      loadCategories();
      loadStats();
    }
  }, [isConnected, loadPlugins, loadCategories, loadStats]);

  useEffect(() => {
    filterPlugins();
  }, [plugins, selectedCategory, selectedStatus, searchQuery]);

  const filterPlugins = () => {
    let filtered = [...plugins];

    // Filter by search query
    if (searchQuery.trim()) {
      filtered = filtered.filter(plugin =>
        plugin.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        plugin.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
        plugin.author?.toLowerCase().includes(searchQuery.toLowerCase())
      );
    }

    // Filter by category
    if (selectedCategory !== "all") {
      filtered = filtered.filter(plugin => plugin.category === selectedCategory);
    }

    // Filter by status
    if (selectedStatus !== "all") {
      filtered = filtered.filter(plugin => {
        switch (selectedStatus) {
          case "enabled":
            return plugin.enabled;
          case "disabled":
            return !plugin.enabled;
          case "loaded":
            return plugin.loaded;
          case "system":
            return plugin.type === "system";
          case "user":
            return plugin.type === "user";
          default:
            return true;
        }
      });
    }

    setFilteredPlugins(filtered);
  };

  const handleRefresh = () => {
    setRefreshing(true);
    loadPlugins();
    loadCategories();
    loadStats();
    setTimeout(() => setRefreshing(false), 1000);
  };

  const handleCategorySelect = (category) => {
    setSelectedCategory(category);
  };

  const handleStatusSelect = (status) => {
    setSelectedStatus(status);
  };

  const handleTogglePlugin = (plugin) => {
    const action = plugin.enabled ? "disable" : "enable";
    
    Alert.alert(
      `${action.charAt(0).toUpperCase() + action.slice(1)} Plugin`,
      `Are you sure you want to ${action} "${plugin.name}"?`,
      [
        { text: "Cancel", style: "cancel" },
        {
          text: action.charAt(0).toUpperCase() + action.slice(1),
          style: action === "disable" ? "destructive" : "default",
          onPress: () => {
            sendMessage({
              type: `plugin_${action}`,
              data: {
                plugin_id: plugin.id,
                user_id: "mobile_user",
              },
            });
          },
        },
      ]
    );
  };

  const handlePluginDetails = (plugin) => {
    setSelectedPlugin(plugin);
    setShowDetailsModal(true);
  };

  const handleConfigurePlugin = (plugin) => {
    // Navigate to plugin configuration screen
    Alert.alert("Configure", `Configuration for ${plugin.name} coming soon!`);
  };

  const handleUninstallPlugin = (plugin) => {
    if (plugin.type === "system") {
      Alert.alert("Cannot Uninstall", "System plugins cannot be uninstalled.");
      return;
    }

    Alert.alert(
      "Uninstall Plugin",
      `Are you sure you want to uninstall "${plugin.name}"? This action cannot be undone.`,
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Uninstall",
          style: "destructive",
          onPress: () => {
            sendMessage({
              type: "plugin_uninstall",
              data: {
                plugin_id: plugin.id,
                user_id: "mobile_user",
              },
            });
          },
        },
      ]
    );
  };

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

  const renderCategoryChips = () => {
    const allCategories = ["all", ...categories];
    return (
      <ScrollView 
        horizontal 
        showsHorizontalScrollIndicator={false}
        style={styles.categoryChips}
      >
        {allCategories.map(category => (
          <FilterChip
            key={category}
            label={category === "all" ? "All" : category.replace("-", " ").charAt(0).toUpperCase() + category.replace("-", " ").slice(1)}
            selected={selectedCategory === category}
            onPress={() => handleCategorySelect(category)}
            color={category === "all" ? "#9370DB" : getCategoryColor(category)}
          />
        ))}
      </ScrollView>
    );
  };

  const renderStatusChips = () => {
    const statuses = ["all", "enabled", "disabled", "loaded", "system", "user"];
    return (
      <ScrollView 
        horizontal 
        showsHorizontalScrollIndicator={false}
        style={styles.statusChips}
      >
        {statuses.map(status => (
          <FilterChip
            key={status}
            label={status.charAt(0).toUpperCase() + status.slice(1)}
            selected={selectedStatus === status}
            onPress={() => handleStatusSelect(status)}
            color="#9370DB"
          />
        ))}
      </ScrollView>
    );
  };

  const renderStatsCards = () => {
    return (
      <View style={styles.statsContainer}>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.totalPlugins}</Text>
          <Text style={styles.statLabel}>Total</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.enabledPlugins}</Text>
          <Text style={styles.statLabel}>Enabled</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.systemPlugins}</Text>
          <Text style={styles.statLabel}>System</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.userPlugins}</Text>
          <Text style={styles.statLabel}>User</Text>
        </View>
      </View>
    );
  };

  return (
    <LinearGradient
      colors={["#050816", "#1a1f3a", "#0f172a"]}
      style={styles.container}
    >
      {/* Header */}
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <Text style={styles.title}>Plugins</Text>
          <Text style={styles.subtitle}>Extend JARVIS capabilities</Text>
        </View>
        <View style={styles.headerRight}>
          <View style={styles.connectionStatus}>
            <StatusIndicator 
              isActive={isConnected}
              color={isConnected ? "#4CAF50" : "#F44336"}
            />
          </View>
          <TouchableOpacity
            style={styles.addButton}
            onPress={() => Alert.alert("Install Plugin", "Plugin installation coming soon!")}
          >
            <Ionicons name="add" size={24} color="#fff" />
          </TouchableOpacity>
        </View>
      </View>

      {/* Search */}
      <View style={styles.searchContainer}>
        <TextInput
          style={styles.searchInput}
          value={searchQuery}
          onChangeText={setSearchQuery}
          placeholder="Search plugins..."
          placeholderTextColor="#9CA3AF"
        />
      </View>

      {/* Stats Cards */}
      {renderStatsCards()}

      {/* Category Filters */}
      {renderCategoryChips()}

      {/* Status Filters */}
      {renderStatusChips()}

      {/* Plugins List */}
      <ScrollView
        style={styles.pluginsList}
        contentContainerStyle={{ paddingBottom: 100 }}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={handleRefresh}
            tintColor="#9370DB"
          />
        }
        showsVerticalScrollIndicator={false}
      >
        {isLoading ? (
          <View style={styles.loadingContainer}>
            <Text style={styles.loadingText}>Loading plugins...</Text>
          </View>
        ) : filteredPlugins.length === 0 ? (
          <View style={styles.emptyContainer}>
            <Ionicons name="extension-puzzle-outline" size={64} color="#9CA3AF" />
            <Text style={styles.emptyText}>
              {searchQuery || selectedCategory !== "all" || selectedStatus !== "all"
                ? "No plugins found matching your filters"
                : "No plugins installed yet. Install your first plugin to extend JARVIS!"}
            </Text>
            {!searchQuery && selectedCategory === "all" && selectedStatus === "all" && (
              <TouchableOpacity 
                style={styles.emptyButton} 
                onPress={() => Alert.alert("Install Plugin", "Plugin installation coming soon!")}
              >
                <Text style={styles.emptyButtonText}>Browse Plugins</Text>
              </TouchableOpacity>
            )}
          </View>
        ) : (
          filteredPlugins.map((plugin, index) => (
            <PluginCard
              key={plugin.id || index}
              plugin={plugin}
              onToggle={handleTogglePlugin}
              onDetails={handlePluginDetails}
              onConfigure={handleConfigurePlugin}
              onUninstall={handleUninstallPlugin}
              icon={getPluginIcon(plugin.category)}
              color={getCategoryColor(plugin.category)}
            />
          ))
        )}
      </ScrollView>

      {/* Plugin Details Modal */}
      <Modal
        visible={showDetailsModal}
        animationType="slide"
        presentationStyle="pageSheet"
        onRequestClose={() => setShowDetailsModal(false)}
      >
        <PluginDetailsModal
          plugin={selectedPlugin}
          onClose={() => setShowDetailsModal(false)}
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
  connectionStatus: {
    padding: 8,
    borderRadius: 12,
    backgroundColor: "rgba(255, 255, 255, 0.1)",
  },
  addButton: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: "#9370DB",
    justifyContent: "center",
    alignItems: "center",
    elevation: 5,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.3,
    shadowRadius: 4,
  },
  searchContainer: {
    paddingHorizontal: 20,
    marginBottom: 20,
  },
  searchInput: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 25,
    paddingHorizontal: 16,
    paddingVertical: 12,
    color: "#fff",
    fontSize: 16,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  statsContainer: {
    flexDirection: "row",
    paddingHorizontal: 20,
    marginBottom: 20,
    gap: 10,
  },
  statCard: {
    flex: 1,
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    padding: 15,
    alignItems: "center",
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  statNumber: {
    fontSize: 24,
    fontWeight: "bold",
    color: "#fff",
    marginBottom: 4,
  },
  statLabel: {
    fontSize: 12,
    color: "#9CA3AF",
    textAlign: "center",
  },
  categoryChips: {
    paddingHorizontal: 20,
    marginBottom: 10,
  },
  statusChips: {
    paddingHorizontal: 20,
    marginBottom: 20,
  },
  pluginsList: {
    flex: 1,
    paddingHorizontal: 20,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    paddingTop: 100,
  },
  loadingText: {
    color: "#9CA3AF",
    fontSize: 16,
  },
  emptyContainer: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    paddingTop: 100,
    paddingHorizontal: 40,
  },
  emptyText: {
    color: "#9CA3AF",
    fontSize: 16,
    textAlign: "center",
    marginTop: 20,
    marginBottom: 30,
    lineHeight: 24,
  },
  emptyButton: {
    backgroundColor: "#9370DB",
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 25,
  },
  emptyButtonText: {
    color: "#fff",
    fontSize: 16,
    fontWeight: "600",
  },
});

export default PluginScreen;

// JARVIS Memory Card Component
// Display individual memory entries

import React from "react";
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Alert,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { formatDistanceToNow } from "date-fns";

const MemoryCard = ({ memory, onAction, categoryColor = "#9370DB" }) => {
  const handlePress = () => {
    // Show memory details or expand
    Alert.alert("Memory Details", memory.content);
  };

  const handleActionPress = (action) => {
    onAction?.(action, memory);
  };

  const formatTimestamp = (timestamp) => {
    try {
      const date = new Date(timestamp);
      return formatDistanceToNow(date, { addSuffix: true });
    } catch (error) {
      return "Unknown time";
    }
  };

  const getCategoryIcon = (category) => {
    const icons = {
      conversation: "chatbubble-outline",
      habit: "repeat-outline",
      reminder: "alarm-outline",
      note: "document-text-outline",
      idea: "bulb-outline",
      task: "checkbox-outline",
      default: "folder-outline",
    };
    return icons[category] || icons.default;
  };

  return (
    <TouchableOpacity style={styles.container} onPress={handlePress}>
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <View style={[styles.categoryIcon, { backgroundColor: categoryColor }]}>
            <Ionicons
              name={getCategoryIcon(memory.category)}
              size={16}
              color="#fff"
            />
          </View>
          <View style={styles.categoryInfo}>
            <Text style={styles.category}>
              {memory.category?.charAt(0).toUpperCase() + memory.category?.slice(1) || "General"}
            </Text>
            <Text style={styles.timestamp}>{formatTimestamp(memory.created_at)}</Text>
          </View>
        </View>
        <View style={styles.importance}>
          <View style={[styles.importanceDot, { opacity: memory.importance || 0.5 }]} />
        </View>
      </View>

      <Text style={styles.content} numberOfLines={3}>
        {memory.content}
      </Text>

      {memory.tags && memory.tags.length > 0 && (
        <View style={styles.tagsContainer}>
          {memory.tags.slice(0, 3).map((tag, index) => (
            <View key={index} style={styles.tag}>
              <Text style={styles.tagText}>#{tag}</Text>
            </View>
          ))}
          {memory.tags.length > 3 && (
            <Text style={styles.moreTagsText}>+{memory.tags.length - 3}</Text>
          )}
        </View>
      )}

      <View style={styles.actions}>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={() => handleActionPress("edit")}
        >
          <Ionicons name="create-outline" size={18} color="#9CA3AF" />
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={() => handleActionPress("share")}
        >
          <Ionicons name="share-outline" size={18} color="#9CA3AF" />
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={() => handleActionPress("delete")}
        >
          <Ionicons name="trash-outline" size={18} color="#F44336" />
        </TouchableOpacity>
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
    alignItems: "center",
    marginBottom: 12,
  },
  headerLeft: {
    flexDirection: "row",
    alignItems: "center",
    flex: 1,
  },
  categoryIcon: {
    width: 32,
    height: 32,
    borderRadius: 16,
    justifyContent: "center",
    alignItems: "center",
    marginRight: 12,
  },
  categoryInfo: {
    flex: 1,
  },
  category: {
    fontSize: 14,
    fontWeight: "600",
    color: "#fff",
    marginBottom: 2,
  },
  timestamp: {
    fontSize: 12,
    color: "#9CA3AF",
  },
  importance: {
    width: 8,
    height: 8,
  },
  importanceDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: "#FFD700",
  },
  content: {
    fontSize: 16,
    color: "#fff",
    lineHeight: 24,
    marginBottom: 12,
  },
  tagsContainer: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
    marginBottom: 12,
  },
  tag: {
    backgroundColor: "rgba(255, 255, 255, 0.1)",
    borderRadius: 12,
    paddingHorizontal: 8,
    paddingVertical: 4,
    marginRight: 6,
    marginBottom: 4,
  },
  tagText: {
    fontSize: 12,
    color: "#9CA3AF",
  },
  moreTagsText: {
    fontSize: 12,
    color: "#9CA3AF",
    marginLeft: 4,
  },
  actions: {
    flexDirection: "row",
    justifyContent: "flex-end",
    alignItems: "center",
    gap: 16,
  },
  actionButton: {
    padding: 8,
    borderRadius: 16,
    backgroundColor: "rgba(255, 255, 255, 0.05)",
  },
});

export default MemoryCard;

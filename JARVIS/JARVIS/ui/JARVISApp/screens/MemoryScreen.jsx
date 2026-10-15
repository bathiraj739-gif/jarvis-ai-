// JARVIS React Native Memory Screen
// Conversation history, habits, reminders

import React, { useState, useEffect, useCallback } from "react";
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  TextInput,
  Alert,
  RefreshControl,
  Modal,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";
import { useWebSocket } from "../hooks/useWebSocket";
import MemoryCard from "../components/MemoryCard";
import MemorySearch from "../components/MemorySearch";
import AddMemoryModal from "../components/AddMemoryModal";
import FilterChip from "../components/FilterChip";

const MemoryScreen = ({ navigation }) => {
  const [memories, setMemories] = useState([]);
  const [filteredMemories, setFilteredMemories] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [selectedTags, setSelectedTags] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingMemory, setEditingMemory] = useState(null);
  const [categories, setCategories] = useState([]);
  const [tags, setTags] = useState([]);
  const [stats, setStats] = useState({
    totalMemories: 0,
    categories: 0,
    tags: 0,
    recentMemories: 0,
  });

  const { sendMessage, isConnected } = useWebSocket({
    onMessage: handleWebSocketMessage,
  });

  function handleWebSocketMessage(message) {
    try {
      const data = JSON.parse(message);
      
      switch (data.type) {
        case "memory_list":
          setMemories(data.data.memories || []);
          setFilteredMemories(data.data.memories || []);
          break;
        case "memory_search":
          setFilteredMemories(data.data.results || []);
          break;
        case "memory_categories":
          setCategories(data.data.categories || []);
          break;
        case "memory_tags":
          setTags(data.data.tags || []);
          break;
        case "memory_stats":
          setStats(data.data.statistics || {});
          break;
        case "memory_created":
          const newMemory = data.data.memory;
          setMemories(prev => [newMemory, ...prev]);
          setFilteredMemories(prev => [newMemory, ...prev]);
          break;
        case "memory_updated":
          const updatedMemory = data.data.memory;
          setMemories(prev => prev.map(m => m.id === updatedMemory.id ? updatedMemory : m));
          setFilteredMemories(prev => prev.map(m => m.id === updatedMemory.id ? updatedMemory : m));
          break;
        case "memory_deleted":
          const deletedId = data.data.memory_id;
          setMemories(prev => prev.filter(m => m.id !== deletedId));
          setFilteredMemories(prev => prev.filter(m => m.id !== deletedId));
          break;
        default:
          console.log("Unknown message type:", data.type);
      }
    } catch (error) {
      console.error("Error parsing WebSocket message:", error);
    }
  }

  const loadMemories = useCallback(() => {
    sendMessage({
      type: "memory_list",
      data: {
        limit: 50,
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  const loadCategories = useCallback(() => {
    sendMessage({
      type: "memory_categories",
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  const loadTags = useCallback(() => {
    sendMessage({
      type: "memory_tags", 
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  const loadStats = useCallback(() => {
    sendMessage({
      type: "memory_stats",
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  useEffect(() => {
    if (isConnected) {
      loadMemories();
      loadCategories();
      loadTags();
      loadStats();
    }
  }, [isConnected, loadMemories, loadCategories, loadTags, loadStats]);

  useEffect(() => {
    filterMemories();
  }, [memories, searchQuery, selectedCategory, selectedTags]);

  const filterMemories = () => {
    let filtered = [...memories];

    // Filter by search query
    if (searchQuery.trim()) {
      filtered = filtered.filter(memory =>
        memory.content.toLowerCase().includes(searchQuery.toLowerCase()) ||
        memory.category?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        memory.tags?.some(tag => tag.toLowerCase().includes(searchQuery.toLowerCase()))
      );
    }

    // Filter by category
    if (selectedCategory !== "all") {
      filtered = filtered.filter(memory => memory.category === selectedCategory);
    }

    // Filter by tags
    if (selectedTags.length > 0) {
      filtered = filtered.filter(memory =>
        selectedTags.every(tag => memory.tags?.includes(tag))
      );
    }

    setFilteredMemories(filtered);
  };

  const handleRefresh = () => {
    setRefreshing(true);
    loadMemories();
    loadCategories();
    loadTags();
    loadStats();
    setTimeout(() => setRefreshing(false), 1000);
  };

  const handleSearch = (query) => {
    setSearchQuery(query);
  };

  const handleCategorySelect = (category) => {
    setSelectedCategory(category);
  };

  const handleTagToggle = (tag) => {
    setSelectedTags(prev => 
      prev.includes(tag) 
        ? prev.filter(t => t !== tag)
        : [...prev, tag]
    );
  };

  const handleAddMemory = () => {
    setEditingMemory(null);
    setShowAddModal(true);
  };

  const handleEditMemory = (memory) => {
    setEditingMemory(memory);
    setShowAddModal(true);
  };

  const handleDeleteMemory = (memory) => {
    Alert.alert(
      "Delete Memory",
      `Are you sure you want to delete this memory?\n\n"${memory.content.substring(0, 50)}..."`,
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Delete",
          style: "destructive",
          onPress: () => {
            sendMessage({
              type: "memory_delete",
              data: {
                memory_id: memory.id,
                user_id: "mobile_user",
              },
            });
          },
        },
      ]
    );
  };

  const handleSaveMemory = (memoryData) => {
    if (editingMemory) {
      // Update existing memory
      sendMessage({
        type: "memory_update",
        data: {
          memory_id: editingMemory.id,
          user_id: "mobile_user",
          ...memoryData,
        },
      });
    } else {
      // Create new memory
      sendMessage({
        type: "memory_store",
        data: {
          user_id: "mobile_user",
          ...memoryData,
        },
      });
    }
    setShowAddModal(false);
  };

  const handleMemoryAction = (action, memory) => {
    switch (action) {
      case "edit":
        handleEditMemory(memory);
        break;
      case "delete":
        handleDeleteMemory(memory);
        break;
      case "share":
        // Implement share functionality
        Alert.alert("Share", "Share functionality coming soon!");
        break;
      default:
        break;
    }
  };

  const getCategoryColor = (category) => {
    const colors = {
      conversation: "#4CAF50",
      habit: "#2196F3",
      reminder: "#FF9800",
      note: "#9C27B0",
      idea: "#00BCD4",
      task: "#F44336",
      default: "#9370DB",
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
            label={category === "all" ? "All" : category.charAt(0).toUpperCase() + category.slice(1)}
            selected={selectedCategory === category}
            onPress={() => handleCategorySelect(category)}
            color={category === "all" ? "#9370DB" : getCategoryColor(category)}
          />
        ))}
      </ScrollView>
    );
  };

  const renderTagChips = () => {
    return (
      <ScrollView 
        horizontal 
        showsHorizontalScrollIndicator={false}
        style={styles.tagChips}
      >
        {tags.slice(0, 10).map(tag => (
          <FilterChip
            key={tag}
            label={tag}
            selected={selectedTags.includes(tag)}
            onPress={() => handleTagToggle(tag)}
            color="#FF9800"
            size="small"
          />
        ))}
      </ScrollView>
    );
  };

  const renderStatsCards = () => {
    return (
      <View style={styles.statsContainer}>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.totalMemories}</Text>
          <Text style={styles.statLabel}>Total Memories</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.categories}</Text>
          <Text style={styles.statLabel}>Categories</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.tags}</Text>
          <Text style={styles.statLabel}>Tags</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.recentMemories}</Text>
          <Text style={styles.statLabel}>Recent</Text>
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
          <Text style={styles.title}>Memory</Text>
          <Text style={styles.subtitle}>Your digital brain</Text>
        </View>
        <View style={styles.headerRight}>
          <View style={styles.connectionStatus}>
            <View
              style={[
                styles.statusDot,
                { backgroundColor: isConnected ? "#4CAF50" : "#F44336" },
              ]}
            />
          </View>
          <TouchableOpacity
            style={styles.addButton}
            onPress={handleAddMemory}
          >
            <Ionicons name="add" size={24} color="#fff" />
          </TouchableOpacity>
        </View>
      </View>

      {/* Search */}
      <View style={styles.searchContainer}>
        <MemorySearch
          value={searchQuery}
          onChangeText={handleSearch}
          placeholder="Search memories..."
        />
      </View>

      {/* Stats Cards */}
      {renderStatsCards()}

      {/* Category Filters */}
      {renderCategoryChips()}

      {/* Tag Filters */}
      {tags.length > 0 && renderTagChips()}

      {/* Memories List */}
      <ScrollView
        style={styles.memoriesList}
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
            <Text style={styles.loadingText}>Loading memories...</Text>
          </View>
        ) : filteredMemories.length === 0 ? (
          <View style={styles.emptyContainer}>
            <Ionicons name="folder-outline" size={64} color="#9CA3AF" />
            <Text style={styles.emptyText}>
              {searchQuery || selectedCategory !== "all" || selectedTags.length > 0
                ? "No memories found matching your filters"
                : "No memories yet. Start by adding your first memory!"}
            </Text>
            {!searchQuery && selectedCategory === "all" && selectedTags.length === 0 && (
              <TouchableOpacity style={styles.emptyButton} onPress={handleAddMemory}>
                <Text style={styles.emptyButtonText}>Add Memory</Text>
              </TouchableOpacity>
            )}
          </View>
        ) : (
          filteredMemories.map((memory, index) => (
            <MemoryCard
              key={memory.id || index}
              memory={memory}
              onAction={handleMemoryAction}
              categoryColor={getCategoryColor(memory.category)}
            />
          ))
        )}
      </ScrollView>

      {/* Add/Edit Memory Modal */}
      <Modal
        visible={showAddModal}
        animationType="slide"
        presentationStyle="pageSheet"
        onRequestClose={() => setShowAddModal(false)}
      >
        <AddMemoryModal
          memory={editingMemory}
          categories={categories}
          tags={tags}
          onSave={handleSaveMemory}
          onCancel={() => setShowAddModal(false)}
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
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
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
  tagChips: {
    paddingHorizontal: 20,
    marginBottom: 20,
  },
  memoriesList: {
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

export default MemoryScreen;

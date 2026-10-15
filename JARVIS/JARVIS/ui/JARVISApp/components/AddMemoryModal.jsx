// JARVIS Add Memory Modal Component
// Modal for adding or editing memories

import React, { useState, useEffect } from "react";
import {
  View,
  Text,
  StyleSheet,
  TextInput,
  TouchableOpacity,
  ScrollView,
  Alert,
  Modal,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { LinearGradient } from "expo-linear-gradient";
import FilterChip from "./FilterChip";

const AddMemoryModal = ({ memory, categories, tags, onSave, onCancel }) => {
  const [content, setContent] = useState("");
  const [category, setCategory] = useState("general");
  const [selectedTags, setSelectedTags] = useState([]);
  const [importance, setImportance] = useState(0.5);
  const [customTag, setCustomTag] = useState("");
  const [showTagInput, setShowTagInput] = useState(false);

  useEffect(() => {
    if (memory) {
      setContent(memory.content || "");
      setCategory(memory.category || "general");
      setSelectedTags(memory.tags || []);
      setImportance(memory.importance || 0.5);
    }
  }, [memory]);

  const handleSave = () => {
    if (!content.trim()) {
      Alert.alert("Error", "Please enter memory content");
      return;
    }

    const memoryData = {
      content: content.trim(),
      category,
      tags: selectedTags,
      importance,
    };

    onSave(memoryData);
  };

  const handleTagToggle = (tag) => {
    setSelectedTags(prev =>
      prev.includes(tag)
        ? prev.filter(t => t !== tag)
        : [...prev, tag]
    );
  };

  const handleAddCustomTag = () => {
    if (customTag.trim() && !selectedTags.includes(customTag.trim())) {
      setSelectedTags(prev => [...prev, customTag.trim()]);
      setCustomTag("");
      setShowTagInput(false);
    }
  };

  const getCategoryColor = (cat) => {
    const colors = {
      conversation: "#4CAF50",
      habit: "#2196F3",
      reminder: "#FF9800",
      note: "#9C27B0",
      idea: "#00BCD4",
      task: "#F44336",
      general: "#9370DB",
    };
    return colors[cat] || colors.general;
  };

  return (
    <Modal
      visible={true}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={onCancel}
    >
      <LinearGradient
        colors={["#050816", "#1a1f3a", "#0f172a"]}
        style={styles.container}
      >
        {/* Header */}
        <View style={styles.header}>
          <TouchableOpacity style={styles.cancelButton} onPress={onCancel}>
            <Ionicons name="close" size={24} color="#9CA3AF" />
          </TouchableOpacity>
          <Text style={styles.title}>
            {memory ? "Edit Memory" : "Add Memory"}
          </Text>
          <TouchableOpacity style={styles.saveButton} onPress={handleSave}>
            <Ionicons name="checkmark" size={24} color="#9370DB" />
          </TouchableOpacity>
        </View>

        <ScrollView
          style={styles.content}
          contentContainerStyle={{ paddingBottom: 40 }}
          showsVerticalScrollIndicator={false}
        >
          {/* Content Input */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Content</Text>
            <TextInput
              style={styles.contentInput}
              value={content}
              onChangeText={setContent}
              placeholder="What do you want to remember?"
              placeholderTextColor="#9CA3AF"
              multiline
              maxLength={1000}
              textAlignVertical="top"
            />
            <Text style={styles.charCount}>{content.length}/1000</Text>
          </View>

          {/* Category Selection */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Category</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false}>
              {["general", "conversation", "habit", "reminder", "note", "idea", "task"].map(cat => (
                <FilterChip
                  key={cat}
                  label={cat.charAt(0).toUpperCase() + cat.slice(1)}
                  selected={category === cat}
                  onPress={() => setCategory(cat)}
                  color={getCategoryColor(cat)}
                />
              ))}
            </ScrollView>
          </View>

          {/* Tags */}
          <View style={styles.section}>
            <View style={styles.sectionHeader}>
              <Text style={styles.sectionTitle}>Tags</Text>
              <TouchableOpacity
                style={styles.addTagButton}
                onPress={() => setShowTagInput(!showTagInput)}
              >
                <Ionicons name="add" size={16} color="#9370DB" />
              </TouchableOpacity>
            </View>

            {showTagInput && (
              <View style={styles.tagInputContainer}>
                <TextInput
                  style={styles.tagInput}
                  value={customTag}
                  onChangeText={setCustomTag}
                  placeholder="Add custom tag..."
                  placeholderTextColor="#9CA3AF"
                  maxLength={20}
                  onSubmitEditing={handleAddCustomTag}
                />
                <TouchableOpacity
                  style={styles.addTagConfirmButton}
                  onPress={handleAddCustomTag}
                >
                  <Ionicons name="checkmark" size={16} color="#fff" />
                </TouchableOpacity>
              </View>
            )}

            <View style={styles.tagsContainer}>
              {selectedTags.map((tag, index) => (
                <View key={index} style={styles.selectedTag}>
                  <Text style={styles.selectedTagText}>#{tag}</Text>
                  <TouchableOpacity
                    style={styles.removeTagButton}
                    onPress={() => handleTagToggle(tag)}
                  >
                    <Ionicons name="close" size={12} color="#fff" />
                  </TouchableOpacity>
                </View>
              ))}
            </View>

            {tags.length > 0 && (
              <View style={styles.suggestedTags}>
                <Text style={styles.suggestedTagsTitle}>Suggested:</Text>
                <ScrollView horizontal showsHorizontalScrollIndicator={false}>
                  {tags.slice(0, 8).map(tag => (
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
              </View>
            )}
          </View>

          {/* Importance Slider */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Importance</Text>
            <View style={styles.importanceContainer}>
              <Text style={styles.importanceLabel}>Low</Text>
              <View style={styles.importanceSlider}>
                <TouchableOpacity
                  style={styles.importanceDot}
                  onPress={() => setImportance(0.2)}
                >
                  <View
                    style={[
                      styles.importanceDotInner,
                      { backgroundColor: importance >= 0.2 ? "#9370DB" : "rgba(255, 255, 255, 0.2)" }
                    ]}
                  />
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.importanceDot}
                  onPress={() => setImportance(0.4)}
                >
                  <View
                    style={[
                      styles.importanceDotInner,
                      { backgroundColor: importance >= 0.4 ? "#9370DB" : "rgba(255, 255, 255, 0.2)" }
                    ]}
                  />
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.importanceDot}
                  onPress={() => setImportance(0.6)}
                >
                  <View
                    style={[
                      styles.importanceDotInner,
                      { backgroundColor: importance >= 0.6 ? "#9370DB" : "rgba(255, 255, 255, 0.2)" }
                    ]}
                  />
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.importanceDot}
                  onPress={() => setImportance(0.8)}
                >
                  <View
                    style={[
                      styles.importanceDotInner,
                      { backgroundColor: importance >= 0.8 ? "#9370DB" : "rgba(255, 255, 255, 0.2)" }
                    ]}
                  />
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.importanceDot}
                  onPress={() => setImportance(1.0)}
                >
                  <View
                    style={[
                      styles.importanceDotInner,
                      { backgroundColor: importance >= 1.0 ? "#9370DB" : "rgba(255, 255, 255, 0.2)" }
                    ]}
                  />
                </TouchableOpacity>
              </View>
              <Text style={styles.importanceLabel}>High</Text>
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
  cancelButton: {
    padding: 8,
  },
  title: {
    fontSize: 20,
    fontWeight: "bold",
    color: "#fff",
  },
  saveButton: {
    padding: 8,
  },
  content: {
    flex: 1,
    paddingHorizontal: 20,
  },
  section: {
    marginTop: 24,
  },
  sectionHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 12,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: "600",
    color: "#fff",
    marginBottom: 12,
  },
  contentInput: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    padding: 16,
    color: "#fff",
    fontSize: 16,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
    minHeight: 120,
  },
  charCount: {
    fontSize: 12,
    color: "#9CA3AF",
    textAlign: "right",
    marginTop: 8,
  },
  addTagButton: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: "rgba(147, 112, 219, 0.2)",
    justifyContent: "center",
    alignItems: "center",
  },
  tagInputContainer: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    marginBottom: 12,
  },
  tagInput: {
    flex: 1,
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 8,
    color: "#fff",
    fontSize: 14,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  addTagConfirmButton: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: "#9370DB",
    justifyContent: "center",
    alignItems: "center",
  },
  tagsContainer: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
    marginBottom: 12,
  },
  selectedTag: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "#9370DB",
    borderRadius: 16,
    paddingHorizontal: 12,
    paddingVertical: 6,
    gap: 6,
  },
  selectedTagText: {
    color: "#fff",
    fontSize: 14,
    fontWeight: "500",
  },
  removeTagButton: {
    width: 16,
    height: 16,
    borderRadius: 8,
    backgroundColor: "rgba(255, 255, 255, 0.2)",
    justifyContent: "center",
    alignItems: "center",
  },
  suggestedTags: {
    marginTop: 8,
  },
  suggestedTagsTitle: {
    fontSize: 14,
    color: "#9CA3AF",
    marginBottom: 8,
  },
  importanceContainer: {
    alignItems: "center",
  },
  importanceLabel: {
    fontSize: 12,
    color: "#9CA3AF",
    marginBottom: 8,
  },
  importanceSlider: {
    flexDirection: "row",
    justifyContent: "space-between",
    width: "100%",
    paddingHorizontal: 20,
    marginVertical: 16,
  },
  importanceDot: {
    padding: 4,
  },
  importanceDotInner: {
    width: 16,
    height: 16,
    borderRadius: 8,
  },
});

export default AddMemoryModal;

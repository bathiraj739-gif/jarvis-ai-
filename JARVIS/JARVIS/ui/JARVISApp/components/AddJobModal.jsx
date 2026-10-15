// JARVIS Add Job Modal Component
// Modal for adding or editing scheduled jobs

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
  Picker,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { LinearGradient } from "expo-linear-gradient";

const AddJobModal = ({ job, onSave, onCancel }) => {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [triggerType, setTriggerType] = useState("interval");
  const [triggerConfig, setTriggerConfig] = useState({});
  const [actionType, setActionType] = useState("command");
  const [actionConfig, setActionConfig] = useState({});
  const [enabled, setEnabled] = useState(true);
  const [maxInstances, setMaxInstances] = useState(1);
  const [coalesce, setCoalesce] = useState(true);
  const [tags, setTags] = useState("");

  useEffect(() => {
    if (job) {
      setName(job.name || "");
      setDescription(job.description || "");
      setTriggerType(job.trigger_type || "interval");
      setTriggerConfig(job.trigger_config || {});
      setActionType(job.action_type || "command");
      setActionConfig(job.action_config || {});
      setEnabled(job.enabled !== undefined ? job.enabled : true);
      setMaxInstances(job.max_instances || 1);
      setCoalesce(job.coalesce !== undefined ? job.coalesce : true);
      setTags(job.tags?.join(", ") || "");
    } else {
      // Set default configs
      setTriggerConfig({ seconds: 3600 });
      setActionConfig({ command: "echo 'Hello from JARVIS job'" });
    }
  }, [job]);

  const handleSave = () => {
    if (!name.trim()) {
      Alert.alert("Error", "Please enter a job name");
      return;
    }

    const jobData = {
      name: name.trim(),
      description: description.trim(),
      trigger_type: triggerType,
      trigger_config: triggerConfig,
      action_type: actionType,
      action_config: actionConfig,
      enabled,
      max_instances,
      coalesce,
      tags: tags ? tags.split(",").map(tag => tag.trim()).filter(tag => tag) : [],
    };

    onSave(jobData);
  };

  const updateTriggerConfig = (key, value) => {
    setTriggerConfig(prev => ({ ...prev, [key]: value }));
  };

  const updateActionConfig = (key, value) => {
    setActionConfig(prev => ({ ...prev, [key]: value }));
  };

  const renderTriggerConfig = () => {
    switch (triggerType) {
      case "cron":
        return (
          <View style={styles.configSection}>
            <Text style={styles.configLabel}>Cron Expression</Text>
            <TextInput
              style={styles.configInput}
              value={triggerConfig.cron_expression || ""}
              onChangeText={(value) => updateTriggerConfig("cron_expression", value)}
              placeholder="0 0 * * * (hourly)"
              placeholderTextColor="#9CA3AF"
            />
            <Text style={styles.configHelp}>
              Examples: "0 0 * * *" (hourly), "0 9 * * 1" (Monday 9am)
            </Text>
          </View>
        );
      case "interval":
        return (
          <View style={styles.configSection}>
            <Text style={styles.configLabel}>Interval (seconds)</Text>
            <TextInput
              style={styles.configInput}
              value={String(triggerConfig.seconds || 3600)}
              onChangeText={(value) => updateTriggerConfig("seconds", parseInt(value) || 3600)}
              placeholder="3600"
              placeholderTextColor="#9CA3AF"
              keyboardType="numeric"
            />
            <Text style={styles.configHelp}>
              3600 = 1 hour, 86400 = 1 day
            </Text>
          </View>
        );
      case "date":
        return (
          <View style={styles.configSection}>
            <Text style={styles.configLabel}>Run Date</Text>
            <TextInput
              style={styles.configInput}
              value={triggerConfig.run_date || ""}
              onChangeText={(value) => updateTriggerConfig("run_date", value)}
              placeholder="2024-12-31T23:59:59"
              placeholderTextColor="#9CA3AF"
            />
            <Text style={styles.configHelp}>
              Format: YYYY-MM-DDTHH:MM:SS
            </Text>
          </View>
        );
      case "event":
        return (
          <View style={styles.configSection}>
            <Text style={styles.configLabel}>Event Name</Text>
            <TextInput
              style={styles.configInput}
              value={triggerConfig.event_name || ""}
              onChangeText={(value) => updateTriggerConfig("event_name", value)}
              placeholder="system_startup"
              placeholderTextColor="#9CA3AF"
            />
            <Text style={styles.configHelp}>
              Available: system_startup, user_login, time_trigger
            </Text>
          </View>
        );
      default:
        return null;
    }
  };

  const renderActionConfig = () => {
    switch (actionType) {
      case "command":
        return (
          <View style={styles.configSection}>
            <Text style={styles.configLabel}>Command</Text>
            <TextInput
              style={[styles.configInput, styles.configInputMultiline]}
              value={actionConfig.command || ""}
              onChangeText={(value) => updateActionConfig("command", value)}
              placeholder="echo 'Hello JARVIS'"
              placeholderTextColor="#9CA3AF"
              multiline
              textAlignVertical="top"
            />
          </View>
        );
      case "script":
        return (
          <View style={styles.configSection}>
            <Text style={styles.configLabel}>Script Path</Text>
            <TextInput
              style={styles.configInput}
              value={actionConfig.script_path || ""}
              onChangeText={(value) => updateActionConfig("script_path", value)}
              placeholder="/path/to/script.sh"
              placeholderTextColor="#9CA3AF"
            />
            <Text style={[styles.fieldLabel, { marginTop: 12 }]}>Arguments</Text>
            <TextInput
              style={styles.configInput}
              value={actionConfig.arguments || ""}
              onChangeText={(value) => updateActionConfig("arguments", value)}
              placeholder="--verbose --output=result.txt"
              placeholderTextColor="#9CA3AF"
            />
          </View>
        );
      case "webhook":
        return (
          <View style={styles.configSection}>
            <Text style={styles.configLabel}>Webhook URL</Text>
            <TextInput
              style={styles.configInput}
              value={actionConfig.url || ""}
              onChangeText={(value) => updateActionConfig("url", value)}
              placeholder="https://api.example.com/webhook"
              placeholderTextColor="#9CA3AF"
            />
            <Text style={[styles.fieldLabel, { marginTop: 12 }]}>Method</Text>
            <Picker
              selectedValue={actionConfig.method || "POST"}
              onValueChange={(value) => updateActionConfig("method", value)}
              style={styles.picker}
            >
              <Picker.Item label="GET" value="GET" />
              <Picker.Item label="POST" value="POST" />
              <Picker.Item label="PUT" value="PUT" />
              <Picker.Item label="DELETE" value="DELETE" />
            </Picker>
          </View>
        );
      case "plugin":
        return (
          <View style={styles.configSection}>
            <Text style={styles.configLabel}>Plugin Name</Text>
            <TextInput
              style={styles.configInput}
              value={actionConfig.plugin_name || ""}
              onChangeText={(value) => updateActionConfig("plugin_name", value)}
              placeholder="smart_home"
              placeholderTextColor="#9CA3AF"
            />
            <Text style={[styles.fieldLabel, { marginTop: 12 }]}>Plugin Action</Text>
            <TextInput
              style={styles.configInput}
              value={actionConfig.plugin_action || ""}
              onChangeText={(value) => updateActionConfig("plugin_action", value)}
              placeholder="toggle_lights"
              placeholderTextColor="#9CA3AF"
            />
          </View>
        );
      default:
        return null;
    }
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
            {job ? "Edit Job" : "Create Job"}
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
          {/* Basic Info */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Job Information</Text>
            <Text style={styles.fieldLabel}>Name *</Text>
            <TextInput
              style={styles.input}
              value={name}
              onChangeText={setName}
              placeholder="Enter job name"
              placeholderTextColor="#9CA3AF"
              maxLength={100}
            />
            
            <Text style={styles.fieldLabel}>Description</Text>
            <TextInput
              style={[styles.input, styles.inputMultiline]}
              value={description}
              onChangeText={setDescription}
              placeholder="Describe what this job does"
              placeholderTextColor="#9CA3AF"
              multiline
              maxLength={500}
            />
          </View>

          {/* Trigger Configuration */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Trigger</Text>
            <Text style={styles.fieldLabel}>Trigger Type</Text>
            <Picker
              selectedValue={triggerType}
              onValueChange={setTriggerType}
              style={styles.picker}
            >
              <Picker.Item label="Interval" value="interval" />
              <Picker.Item label="Cron" value="cron" />
              <Picker.Item label="Date" value="date" />
              <Picker.Item label="Event" value="event" />
            </Picker>
            
            {renderTriggerConfig()}
          </View>

          {/* Action Configuration */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Action</Text>
            <Text style={styles.fieldLabel}>Action Type</Text>
            <Picker
              selectedValue={actionType}
              onValueChange={setActionType}
              style={styles.picker}
            >
              <Picker.Item label="Command" value="command" />
              <Picker.Item label="Script" value="script" />
              <Picker.Item label="Webhook" value="webhook" />
              <Picker.Item label="Plugin" value="plugin" />
            </Picker>
            
            {renderActionConfig()}
          </View>

          {/* Advanced Settings */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Advanced Settings</Text>
            
            <View style={styles.settingRow}>
              <Text style={styles.settingLabel}>Enabled</Text>
              <View style={styles.switchContainer}>
                <Text style={styles.switchLabel}>
                  {enabled ? "On" : "Off"}
                </Text>
              </View>
            </View>
            
            <Text style={styles.fieldLabel}>Max Instances</Text>
            <TextInput
              style={styles.input}
              value={String(maxInstances)}
              onChangeText={(value) => setMaxInstances(parseInt(value) || 1)}
              placeholder="1"
              placeholderTextColor="#9CA3AF"
              keyboardType="numeric"
            />
            
            <Text style={styles.fieldLabel}>Tags</Text>
            <TextInput
              style={styles.input}
              value={tags}
              onChangeText={setTags}
              placeholder="automation, daily, backup"
              placeholderTextColor="#9CA3AF"
            />
            <Text style={styles.configHelp}>
              Separate tags with commas
            </Text>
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
  sectionTitle: {
    fontSize: 18,
    fontWeight: "600",
    color: "#fff",
    marginBottom: 16,
  },
  fieldLabel: {
    fontSize: 14,
    fontWeight: "500",
    color: "#fff",
    marginBottom: 8,
  },
  input: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    padding: 16,
    color: "#fff",
    fontSize: 16,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
    marginBottom: 12,
  },
  inputMultiline: {
    minHeight: 80,
    textAlignVertical: "top",
  },
  picker: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
    marginBottom: 16,
  },
  configSection: {
    marginBottom: 16,
  },
  configLabel: {
    fontSize: 14,
    fontWeight: "500",
    color: "#fff",
    marginBottom: 8,
  },
  configInput: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    padding: 16,
    color: "#fff",
    fontSize: 16,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
    marginBottom: 8,
  },
  configInputMultiline: {
    minHeight: 80,
    textAlignVertical: "top",
  },
  configHelp: {
    fontSize: 12,
    color: "#9CA3AF",
    marginBottom: 8,
  },
  settingRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 16,
  },
  settingLabel: {
    fontSize: 14,
    color: "#fff",
  },
  switchContainer: {
    flexDirection: "row",
    alignItems: "center",
  },
  switchLabel: {
    fontSize: 14,
    color: "#9CA3AF",
    marginLeft: 8,
  },
});

export default AddJobModal;

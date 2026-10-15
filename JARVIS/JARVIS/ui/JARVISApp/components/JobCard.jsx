// JARVIS Job Card Component
// Display individual scheduled job information

import React from "react";
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Switch,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { formatDistanceToNow } from "date-fns";

const JobCard = ({
  job,
  onToggle,
  onEdit,
  onDelete,
  onRun,
  statusColor = "#9370DB",
  triggerIcon = "time-outline",
  actionIcon = "terminal-outline",
}) => {
  const handlePress = () => {
    // Show job details or expand
    console.log("Job pressed:", job.name);
  };

  const handleToggle = () => {
    onToggle?.(job);
  };

  const handleEdit = () => {
    onEdit?.(job);
  };

  const handleDelete = () => {
    onDelete?.(job);
  };

  const handleRun = () => {
    onRun?.(job);
  };

  const formatNextRun = (nextRunTime) => {
    try {
      const date = new Date(nextRunTime);
      return formatDistanceToNow(date, { addSuffix: true });
    } catch (error) {
      return "Unknown";
    }
  };

  const getTriggerDescription = (triggerType, triggerConfig) => {
    switch (triggerType) {
      case "cron":
        return triggerConfig.cron_expression || "Cron schedule";
      case "interval":
        return `Every ${triggerConfig.seconds || 60}s`;
      case "date":
        return new Date(triggerConfig.run_date).toLocaleDateString();
      case "event":
        return triggerConfig.event_name || "Event trigger";
      default:
        return "Unknown trigger";
    }
  };

  const getActionDescription = (actionType, actionConfig) => {
    switch (actionType) {
      case "command":
        return actionConfig.command?.substring(0, 30) + "..." || "Command";
      case "script":
        return actionConfig.script_path || "Script";
      case "webhook":
        return actionConfig.url?.substring(0, 30) + "..." || "Webhook";
      case "plugin":
        return actionConfig.plugin_name || "Plugin";
      default:
        return "Unknown action";
    }
  };

  return (
    <TouchableOpacity style={styles.container} onPress={handlePress}>
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <View style={styles.jobInfo}>
            <Text style={styles.jobName}>{job.name}</Text>
            <Text style={styles.jobDescription}>{job.description}</Text>
          </View>
        </View>
        <Switch
          value={job.enabled}
          onValueChange={handleToggle}
          trackColor={{ false: "#9CA3AF", true: statusColor }}
          thumbColor="#fff"
        />
      </View>

      <View style={styles.details}>
        <View style={styles.detailItem}>
          <Ionicons name={triggerIcon} size={16} color="#9CA3AF" />
          <Text style={styles.detailText}>
            {getTriggerDescription(job.trigger_type, job.trigger_config)}
          </Text>
        </View>
        <View style={styles.detailItem}>
          <Ionicons name={actionIcon} size={16} color="#9CA3AF" />
          <Text style={styles.detailText}>
            {getActionDescription(job.action_type, job.action_config)}
          </Text>
        </View>
      </View>

      <View style={styles.status}>
        <View style={styles.statusItem}>
          <View style={[styles.statusDot, { backgroundColor: statusColor }]} />
          <Text style={styles.statusText}>
            {job.status?.charAt(0).toUpperCase() + job.status?.slice(1) || "Unknown"}
          </Text>
        </View>
        {job.next_run_time && (
          <Text style={styles.nextRun}>
            Next: {formatNextRun(job.next_run_time)}
          </Text>
        )}
      </View>

      {job.last_run && (
        <View style={styles.lastRun}>
          <Text style={styles.lastRunText}>
            Last run: {formatNextRun(job.last_run)}
            {job.last_run_success !== undefined && (
              <Text style={job.last_run_success ? styles.successText : styles.errorText}>
                {" "}
                {job.last_run_success ? "✓" : "✗"}
              </Text>
            )}
          </Text>
        </View>
      )}

      {job.tags && job.tags.length > 0 && (
        <View style={styles.tags}>
          {job.tags.slice(0, 3).map((tag, index) => (
            <View key={index} style={styles.tag}>
              <Text style={styles.tagText}>#{tag}</Text>
            </View>
          ))}
          {job.tags.length > 3 && (
            <Text style={styles.moreTagsText}>+{job.tags.length - 3}</Text>
          )}
        </View>
      )}

      <View style={styles.actions}>
        <TouchableOpacity
          style={[styles.actionButton, styles.runButton]}
          onPress={handleRun}
          disabled={!job.enabled}
        >
          <Ionicons name="play" size={16} color="#fff" />
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={handleEdit}
        >
          <Ionicons name="create-outline" size={16} color="#9CA3AF" />
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.actionButton}
          onPress={handleDelete}
        >
          <Ionicons name="trash-outline" size={16} color="#F44336" />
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
    alignItems: "flex-start",
    marginBottom: 12,
  },
  headerLeft: {
    flex: 1,
    marginRight: 12,
  },
  jobInfo: {
    flex: 1,
  },
  jobName: {
    fontSize: 18,
    fontWeight: "600",
    color: "#fff",
    marginBottom: 4,
  },
  jobDescription: {
    fontSize: 14,
    color: "#9CA3AF",
    lineHeight: 20,
  },
  details: {
    marginBottom: 12,
  },
  detailItem: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 6,
  },
  detailText: {
    fontSize: 14,
    color: "#9CA3AF",
    marginLeft: 8,
    flex: 1,
  },
  status: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 8,
  },
  statusItem: {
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
    color: "#9CA3AF",
    fontWeight: "500",
  },
  nextRun: {
    fontSize: 12,
    color: "#9CA3AF",
  },
  lastRun: {
    marginBottom: 8,
  },
  lastRunText: {
    fontSize: 12,
    color: "#9CA3AF",
  },
  successText: {
    color: "#4CAF50",
  },
  errorText: {
    color: "#F44336",
  },
  tags: {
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
    gap: 12,
  },
  actionButton: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    justifyContent: "center",
    alignItems: "center",
  },
  runButton: {
    backgroundColor: "#4CAF50",
  },
});

export default JobCard;

// JARVIS React Native Automation Screen
// Scheduled tasks list, add/edit/delete functionality

import React, { useState, useEffect, useCallback } from "react";
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  RefreshControl,
  Modal,
  Switch,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";
import { useWebSocket } from "../hooks/useWebSocket";
import JobCard from "../components/JobCard";
import AddJobModal from "../components/AddJobModal";
import FilterChip from "../components/FilterChip";
import StatusIndicator from "../components/StatusIndicator";

const AutomationScreen = ({ navigation }) => {
  const [jobs, setJobs] = useState([]);
  const [filteredJobs, setFilteredJobs] = useState([]);
  const [selectedStatus, setSelectedStatus] = useState("all");
  const [isLoading, setIsLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingJob, setEditingJob] = useState(null);
  const [schedulerStatus, setSchedulerStatus] = useState({
    running: false,
    totalJobs: 0,
    runningJobs: 0,
    nextRuns: [],
  });
  const [stats, setStats] = useState({
    totalJobs: 0,
    enabledJobs: 0,
    disabledJobs: 0,
    successfulRuns: 0,
    failedRuns: 0,
  });

  const { sendMessage, isConnected } = useWebSocket({
    onMessage: handleWebSocketMessage,
  });

  function handleWebSocketMessage(message) {
    try {
      const data = JSON.parse(message);
      
      switch (data.type) {
        case "job_list":
          setJobs(data.data.jobs || []);
          setFilteredJobs(data.data.jobs || []);
          break;
        case "job_created":
          const newJob = data.data.job;
          setJobs(prev => [newJob, ...prev]);
          setFilteredJobs(prev => [newJob, ...prev]);
          break;
        case "job_updated":
          const updatedJob = data.data.job;
          setJobs(prev => prev.map(j => j.id === updatedJob.id ? updatedJob : j));
          setFilteredJobs(prev => prev.map(j => j.id === updatedJob.id ? updatedJob : j));
          break;
        case "job_deleted":
          const deletedId = data.data.job_id;
          setJobs(prev => prev.filter(j => j.id !== deletedId));
          setFilteredJobs(prev => prev.filter(j => j.id !== deletedId));
          break;
        case "job_started":
          handleJobStatusUpdate(data.data.job_id, "running");
          break;
        case "job_stopped":
          handleJobStatusUpdate(data.data.job_id, "stopped");
          break;
        case "job_executed":
          handleJobExecution(data.data.job_id, data.data.success);
          break;
        case "scheduler_status":
          setSchedulerStatus(data.data.status || {});
          break;
        case "automation_stats":
          setStats(data.data.statistics || {});
          break;
        default:
          console.log("Unknown message type:", data.type);
      }
    } catch (error) {
      console.error("Error parsing WebSocket message:", error);
    }
  }

  const handleJobStatusUpdate = (jobId, status) => {
    setJobs(prev => prev.map(job => 
      job.id === jobId ? { ...job, status } : job
    ));
    setFilteredJobs(prev => prev.map(job => 
      job.id === jobId ? { ...job, status } : job
    ));
  };

  const handleJobExecution = (jobId, success) => {
    setJobs(prev => prev.map(job => 
      job.id === jobId ? { 
        ...job, 
        lastRun: new Date().toISOString(),
        lastRunSuccess: success 
      } : job
    ));
    setFilteredJobs(prev => prev.map(job => 
      job.id === jobId ? { 
        ...job, 
        lastRun: new Date().toISOString(),
        lastRunSuccess: success 
      } : job
    ));
  };

  const loadJobs = useCallback(() => {
    sendMessage({
      type: "job_list",
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  const loadSchedulerStatus = useCallback(() => {
    sendMessage({
      type: "scheduler_status",
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  const loadStats = useCallback(() => {
    sendMessage({
      type: "automation_stats",
      data: {
        user_id: "mobile_user",
      },
    });
  }, [sendMessage]);

  useEffect(() => {
    if (isConnected) {
      loadJobs();
      loadSchedulerStatus();
      loadStats();
    }
  }, [isConnected, loadJobs, loadSchedulerStatus, loadStats]);

  useEffect(() => {
    filterJobs();
  }, [jobs, selectedStatus]);

  const filterJobs = () => {
    let filtered = [...jobs];

    if (selectedStatus !== "all") {
      filtered = filtered.filter(job => {
        switch (selectedStatus) {
          case "enabled":
            return job.enabled;
          case "disabled":
            return !job.enabled;
          case "running":
            return job.status === "running";
          case "stopped":
            return job.status === "stopped";
          default:
            return true;
        }
      });
    }

    setFilteredJobs(filtered);
  };

  const handleRefresh = () => {
    setRefreshing(true);
    loadJobs();
    loadSchedulerStatus();
    loadStats();
    setTimeout(() => setRefreshing(false), 1000);
  };

  const handleStatusSelect = (status) => {
    setSelectedStatus(status);
  };

  const handleAddJob = () => {
    setEditingJob(null);
    setShowAddModal(true);
  };

  const handleEditJob = (job) => {
    setEditingJob(job);
    setShowAddModal(true);
  };

  const handleDeleteJob = (job) => {
    Alert.alert(
      "Delete Job",
      `Are you sure you want to delete "${job.name}"?`,
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Delete",
          style: "destructive",
          onPress: () => {
            sendMessage({
              type: "job_delete",
              data: {
                job_id: job.id,
                user_id: "mobile_user",
              },
            });
          },
        },
      ]
    );
  };

  const handleToggleJob = (job) => {
    const action = job.enabled ? "stop" : "start";
    sendMessage({
      type: `job_${action}`,
      data: {
        job_id: job.id,
        user_id: "mobile_user",
      },
    });
  };

  const handleRunJob = (job) => {
    sendMessage({
      type: "job_run",
      data: {
        job_id: job.id,
        user_id: "mobile_user",
      },
    });
  };

  const handleSaveJob = (jobData) => {
    if (editingJob) {
      // Update existing job
      sendMessage({
        type: "job_update",
        data: {
          job_id: editingJob.id,
          user_id: "mobile_user",
          ...jobData,
        },
      });
    } else {
      // Create new job
      sendMessage({
        type: "job_create",
        data: {
          user_id: "mobile_user",
          ...jobData,
        },
      });
    }
    setShowAddModal(false);
  };

  const handleSchedulerToggle = () => {
    const action = schedulerStatus.running ? "pause" : "resume";
    sendMessage({
      type: `scheduler_${action}`,
      data: {
        user_id: "mobile_user",
      },
    });
  };

  const getJobStatusColor = (status) => {
    switch (status) {
      case "running":
        return "#4CAF50";
      case "stopped":
        return "#F44336";
      case "paused":
        return "#FF9800";
      default:
        return "#9CA3AF";
    }
  };

  const getTriggerIcon = (triggerType) => {
    switch (triggerType) {
      case "cron":
        return "time-outline";
      case "interval":
        return "repeat-outline";
      case "date":
        return "calendar-outline";
      case "event":
        return "flash-outline";
      default:
        return "help-outline";
    }
  };

  const getActionIcon = (actionType) => {
    switch (actionType) {
      case "command":
        return "terminal-outline";
      case "script":
        return "code-outline";
      case "webhook":
        return "link-outline";
      case "plugin":
        return "extension-puzzle-outline";
      default:
        return "help-outline";
    }
  };

  const renderStatusChips = () => {
    const statuses = ["all", "enabled", "disabled", "running", "stopped"];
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
          <Text style={styles.statNumber}>{stats.totalJobs}</Text>
          <Text style={styles.statLabel}>Total Jobs</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.enabledJobs}</Text>
          <Text style={styles.statLabel}>Enabled</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.successfulRuns}</Text>
          <Text style={styles.statLabel}>Success</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.failedRuns}</Text>
          <Text style={styles.statLabel}>Failed</Text>
        </View>
      </View>
    );
  };

  const renderSchedulerStatus = () => {
    return (
      <View style={styles.schedulerStatus}>
        <View style={styles.schedulerHeader}>
          <Text style={styles.schedulerTitle}>Scheduler Status</Text>
          <Switch
            value={schedulerStatus.running}
            onValueChange={handleSchedulerToggle}
            trackColor={{ false: "#9CA3AF", true: "#4CAF50" }}
            thumbColor="#fff"
          />
        </View>
        <View style={styles.schedulerInfo}>
          <View style={styles.schedulerInfoItem}>
            <Ionicons name="list-outline" size={16} color="#9CA3AF" />
            <Text style={styles.schedulerInfoText}>
              {schedulerStatus.totalJobs || 0} Total Jobs
            </Text>
          </View>
          <View style={styles.schedulerInfoItem}>
            <Ionicons name="play-circle-outline" size={16} color="#4CAF50" />
            <Text style={styles.schedulerInfoText}>
              {schedulerStatus.runningJobs || 0} Running
            </Text>
          </View>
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
          <Text style={styles.title}>Automation</Text>
          <Text style={styles.subtitle}>Task scheduler & automation</Text>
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
            onPress={handleAddJob}
          >
            <Ionicons name="add" size={24} color="#fff" />
          </TouchableOpacity>
        </View>
      </View>

      {/* Scheduler Status */}
      {renderSchedulerStatus()}

      {/* Stats Cards */}
      {renderStatsCards()}

      {/* Status Filters */}
      {renderStatusChips()}

      {/* Jobs List */}
      <ScrollView
        style={styles.jobsList}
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
            <Text style={styles.loadingText}>Loading jobs...</Text>
          </View>
        ) : filteredJobs.length === 0 ? (
          <View style={styles.emptyContainer}>
            <Ionicons name="calendar-outline" size={64} color="#9CA3AF" />
            <Text style={styles.emptyText}>
              {selectedStatus !== "all"
                ? `No ${selectedStatus} jobs found`
                : "No jobs scheduled yet. Create your first automation!"}
            </Text>
            {selectedStatus === "all" && (
              <TouchableOpacity style={styles.emptyButton} onPress={handleAddJob}>
                <Text style={styles.emptyButtonText}>Create Job</Text>
              </TouchableOpacity>
            )}
          </View>
        ) : (
          filteredJobs.map((job, index) => (
            <JobCard
              key={job.id || index}
              job={job}
              onToggle={handleToggleJob}
              onEdit={handleEditJob}
              onDelete={handleDeleteJob}
              onRun={handleRunJob}
              statusColor={getJobStatusColor(job.status)}
              triggerIcon={getTriggerIcon(job.trigger_type)}
              actionIcon={getActionIcon(job.action_type)}
            />
          ))
        )}
      </ScrollView>

      {/* Add/Edit Job Modal */}
      <Modal
        visible={showAddModal}
        animationType="slide"
        presentationStyle="pageSheet"
        onRequestClose={() => setShowAddModal(false)}
      >
        <AddJobModal
          job={editingJob}
          onSave={handleSaveJob}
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
  schedulerStatus: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 15,
    padding: 16,
    marginHorizontal: 20,
    marginBottom: 20,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  schedulerHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 12,
  },
  schedulerTitle: {
    fontSize: 18,
    fontWeight: "600",
    color: "#fff",
  },
  schedulerInfo: {
    flexDirection: "row",
    justifyContent: "space-around",
  },
  schedulerInfoItem: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  schedulerInfoText: {
    fontSize: 14,
    color: "#9CA3AF",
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
  statusChips: {
    paddingHorizontal: 20,
    marginBottom: 20,
  },
  jobsList: {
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

export default AutomationScreen;

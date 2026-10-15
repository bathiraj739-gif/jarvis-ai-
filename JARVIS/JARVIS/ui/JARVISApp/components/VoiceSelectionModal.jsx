// JARVIS Voice Selection Modal Component
// Modal for selecting voice settings

import React, { useState, useEffect } from "react";
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  Modal,
  Slider,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";

const VoiceSelectionModal = ({
  voices,
  selectedVoice,
  language,
  speed,
  pitch,
  onSave,
  onCancel,
}) => {
  const [currentVoice, setCurrentVoice] = useState(selectedVoice);
  const [currentLanguage, setCurrentLanguage] = useState(language);
  const [currentSpeed, setCurrentSpeed] = useState(speed);
  const [currentPitch, setCurrentPitch] = useState(pitch);
  const [previewText, setPreviewText] = useState("Hello, I'm JARVIS. How can I help you today?");

  const languages = [
    { code: "en", name: "English" },
    { code: "ta", name: "Tamil" },
    { code: "es", name: "Spanish" },
    { code: "fr", name: "French" },
    { code: "de", name: "German" },
    { code: "it", name: "Italian" },
    { code: "pt", name: "Portuguese" },
    { code: "ru", name: "Russian" },
    { code: "ja", name: "Japanese" },
    { code: "ko", name: "Korean" },
    { code: "zh", name: "Chinese" },
  ];

  const sampleTexts = {
    en: "Hello, I'm JARVIS. How can I help you today?",
    ta: "வணக்கம், நான் ஜார்விஸ். இன்று உங்களுக்கு எப்படி உதவ முடியும்?",
    es: "Hola, soy JARVIS. ¿Cómo puedo ayudarte hoy?",
    fr: "Bonjour, je suis JARVIS. Comment puis-je vous aider aujourd'hui?",
    de: "Hallo, ich bin JARVIS. Wie kann ich Ihnen heute helfen?",
    it: "Ciao, sono JARVIS. Come posso aiutarti oggi?",
    pt: "Olá, sou JARVIS. Como posso ajudá-lo hoje?",
    ru: "Привет, я ДЖАРВИС. Чем я могу помочь вам сегодня?",
    ja: "こんにちは、私はジャーヴィスです。今日はどのようにお手伝いできますか？",
    ko: "안녕하세요, 저는 자비스입니다. 오늘 어떻게 도와드릴까요?",
    zh: "你好，我是贾维斯。今天我能如何帮助你？",
  };

  useEffect(() => {
    const text = sampleTexts[currentLanguage] || sampleTexts.en;
    setPreviewText(text);
  }, [currentLanguage]);

  const handleSave = () => {
    onSave({
      selectedVoice: currentVoice,
      language: currentLanguage,
      speed: currentSpeed,
      pitch: currentPitch,
    });
  };

  const handleVoiceSelect = (voiceId) => {
    setCurrentVoice(voiceId);
  };

  const handleLanguageSelect = (langCode) => {
    setCurrentLanguage(langCode);
  };

  const handlePreview = () => {
    // In a real app, this would trigger TTS preview
    console.log("Preview voice:", currentVoice, currentLanguage, currentSpeed, currentPitch);
  };

  const getVoiceGender = (voice) => {
    if (voice.name.toLowerCase().includes("female") || voice.name.toLowerCase().includes("woman")) {
      return "female";
    } else if (voice.name.toLowerCase().includes("male") || voice.name.toLowerCase().includes("man")) {
      return "male";
    }
    return "neutral";
  };

  const getVoiceGenderIcon = (gender) => {
    switch (gender) {
      case "female":
        return "woman-outline";
      case "male":
        return "man-outline";
      default:
        return "person-outline";
    }
  };

  const getVoiceGenderColor = (gender) => {
    switch (gender) {
      case "female":
        return "#FF69B4";
      case "male":
        return "#4169E1";
      default:
        return "#9370DB";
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
          <Text style={styles.title}>Voice Settings</Text>
          <TouchableOpacity style={styles.saveButton} onPress={handleSave}>
            <Ionicons name="checkmark" size={24} color="#9370DB" />
          </TouchableOpacity>
        </View>

        <ScrollView
          style={styles.content}
          contentContainerStyle={{ paddingBottom: 40 }}
          showsVerticalScrollIndicator={false}
        >
          {/* Voice Selection */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Select Voice</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false}>
              {voices.map((voice) => {
                const gender = getVoiceGender(voice);
                const isSelected = voice.voice_id === currentVoice;
                return (
                  <TouchableOpacity
                    key={voice.voice_id}
                    style={[
                      styles.voiceCard,
                      isSelected && styles.selectedVoiceCard,
                    ]}
                    onPress={() => handleVoiceSelect(voice.voice_id)}
                  >
                    <View style={[
                      styles.voiceIcon,
                      { backgroundColor: getVoiceGenderColor(gender) + "20" }
                    ]}>
                      <Ionicons
                        name={getVoiceGenderIcon(gender)}
                        size={24}
                        color={getVoiceGenderColor(gender)}
                      />
                    </View>
                    <Text style={[
                      styles.voiceName,
                      isSelected && styles.selectedVoiceName
                    ]}>
                      {voice.name}
                    </Text>
                    <Text style={styles.voiceAccent}>
                      {voice.accent}
                    </Text>
                    {isSelected && (
                      <View style={styles.selectedIndicator}>
                        <Ionicons name="checkmark-circle" size={20} color="#4CAF50" />
                      </View>
                    )}
                  </TouchableOpacity>
                );
              })}
            </ScrollView>
          </View>

          {/* Language Selection */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Language</Text>
            <View style={styles.languageGrid}>
              {languages.map((lang) => {
                const isSelected = lang.code === currentLanguage;
                return (
                  <TouchableOpacity
                    key={lang.code}
                    style={[
                      styles.languageCard,
                      isSelected && styles.selectedLanguageCard,
                    ]}
                    onPress={() => handleLanguageSelect(lang.code)}
                  >
                    <Text style={[
                      styles.languageName,
                      isSelected && styles.selectedLanguageName
                    ]}>
                      {lang.name}
                    </Text>
                    <Text style={styles.languageCode}>
                      {lang.code.toUpperCase()}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </View>
          </View>

          {/* Speech Speed */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Speech Speed</Text>
            <View style={styles.sliderContainer}>
              <Text style={styles.sliderLabel}>Slow</Text>
              <Slider
                style={styles.slider}
                minimumValue={0.5}
                maximumValue={2.0}
                value={currentSpeed}
                onValueChange={setCurrentSpeed}
                minimumTrackTintColor="#9370DB"
                maximumTrackTintColor="#9CA3AF"
                thumbStyle={{ backgroundColor: "#9370DB", width: 20, height: 20 }}
              />
              <Text style={styles.sliderLabel}>Fast</Text>
            </View>
            <Text style={styles.sliderValue}>{currentSpeed.toFixed(1)}x</Text>
          </View>

          {/* Speech Pitch */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Speech Pitch</Text>
            <View style={styles.sliderContainer}>
              <Text style={styles.sliderLabel}>Low</Text>
              <Slider
                style={styles.slider}
                minimumValue={0.5}
                maximumValue={1.5}
                value={currentPitch}
                onValueChange={setCurrentPitch}
                minimumTrackTintColor="#9370DB"
                maximumTrackTintColor="#9CA3AF"
                thumbStyle={{ backgroundColor: "#9370DB", width: 20, height: 20 }}
              />
              <Text style={styles.sliderLabel}>High</Text>
            </View>
            <Text style={styles.sliderValue}>{currentPitch.toFixed(1)}</Text>
          </View>

          {/* Preview */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Preview</Text>
            <View style={styles.previewContainer}>
              <Text style={styles.previewText}>{previewText}</Text>
              <TouchableOpacity style={styles.previewButton} onPress={handlePreview}>
                <Ionicons name="play-outline" size={20} color="#fff" />
                <Text style={styles.previewButtonText}>Preview</Text>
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
  voiceCard: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    padding: 16,
    marginRight: 12,
    width: 140,
    alignItems: "center",
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  selectedVoiceCard: {
    backgroundColor: "rgba(147, 112, 219, 0.2)",
    borderColor: "#9370DB",
  },
  voiceIcon: {
    width: 48,
    height: 48,
    borderRadius: 24,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: 12,
  },
  voiceName: {
    fontSize: 14,
    fontWeight: "600",
    color: "#fff",
    textAlign: "center",
    marginBottom: 4,
  },
  selectedVoiceName: {
    color: "#9370DB",
  },
  voiceAccent: {
    fontSize: 12,
    color: "#9CA3AF",
    textAlign: "center",
  },
  selectedIndicator: {
    position: "absolute",
    top: 8,
    right: 8,
  },
  languageGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 12,
  },
  languageCard: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    padding: 12,
    width: "45%",
    alignItems: "center",
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  selectedLanguageCard: {
    backgroundColor: "rgba(147, 112, 219, 0.2)",
    borderColor: "#9370DB",
  },
  languageName: {
    fontSize: 14,
    fontWeight: "500",
    color: "#fff",
    textAlign: "center",
    marginBottom: 4,
  },
  selectedLanguageName: {
    color: "#9370DB",
  },
  languageCode: {
    fontSize: 12,
    color: "#9CA3AF",
  },
  sliderContainer: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 8,
  },
  slider: {
    flex: 1,
    marginHorizontal: 16,
  },
  sliderLabel: {
    fontSize: 12,
    color: "#9CA3AF",
    width: 40,
    textAlign: "center",
  },
  sliderValue: {
    fontSize: 16,
    fontWeight: "500",
    color: "#9370DB",
    textAlign: "center",
  },
  previewContainer: {
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: "rgba(255, 255, 255, 0.1)",
  },
  previewText: {
    fontSize: 16,
    color: "#fff",
    lineHeight: 24,
    marginBottom: 16,
    fontStyle: "italic",
  },
  previewButton: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#9370DB",
    borderRadius: 8,
    padding: 12,
    gap: 8,
  },
  previewButtonText: {
    fontSize: 14,
    fontWeight: "600",
    color: "#fff",
  },
});

export default VoiceSelectionModal;

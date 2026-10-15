// JARVIS Voice Recognition Hook
// Manages voice recording and speech-to-text functionality

import { useState, useEffect, useRef, useCallback } from "react";
import { Audio } from "expo-av";
import * as FileSystem from "expo-file-system";
import { Platform } from "react-native";

export const useVoiceRecognition = ({
  onResult,
  onError,
  onPartialResult,
  onStart,
  onStop,
  language = "en-US",
  maxDuration = 30000, // 30 seconds max
}) => {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [confidence, setConfidence] = useState(0);
  const [duration, setDuration] = useState(0);
  const [hasPermission, setHasPermission] = useState(false);
  
  const recordingRef = useRef(null);
  const startTimeRef = useRef(null);
  const durationIntervalRef = useRef(null);

  // Check and request audio permissions
  useEffect(() => {
    (async () => {
      try {
        const { status } = await Audio.requestPermissionsAsync();
        setHasPermission(status === "granted");
        
        if (status === "granted") {
          await Audio.setAudioModeAsync({
            allowsRecordingIOS: true,
            playsInSilentModeIOS: true,
            shouldDuckAndroid: true,
            playThroughEarpieceAndroid: false,
          });
        }
      } catch (error) {
        console.error("Error setting up audio permissions:", error);
        setHasPermission(false);
      }
    })();
  }, []);

  const startDurationTimer = useCallback(() => {
    startTimeRef.current = Date.now();
    
    durationIntervalRef.current = setInterval(() => {
      if (startTimeRef.current) {
        const elapsed = Date.now() - startTimeRef.current;
        setDuration(elapsed);
        
        // Auto-stop if max duration reached
        if (elapsed >= maxDuration) {
          stopListening();
        }
      }
    }, 100);
  }, [maxDuration]);

  const stopDurationTimer = useCallback(() => {
    if (durationIntervalRef.current) {
      clearInterval(durationIntervalRef.current);
      durationIntervalRef.current = null;
    }
    startTimeRef.current = null;
    setDuration(0);
  }, []);

  const startListening = useCallback(async () => {
    if (!hasPermission) {
      onError?.({ 
        error: "Microphone permission not granted",
        code: "PERMISSION_DENIED"
      });
      return false;
    }

    try {
      setIsRecording(true);
      setIsProcessing(false);
      setTranscript("");
      setConfidence(0);
      
      onStart?.();

      // Create new recording
      const { recording } = await Audio.Recording.createAsync(
        Audio.RecordingOptionsPresets.HIGH_QUALITY
      );
      
      recordingRef.current = recording;
      await recording.startAsync();
      startDurationTimer();

      return true;
    } catch (error) {
      console.error("Error starting recording:", error);
      setIsRecording(false);
      onError?.({ 
        error: "Failed to start recording",
        code: "RECORDING_START_FAILED",
        details: error
      });
      return false;
    }
  }, [hasPermission, onError, onStart, startDurationTimer]);

  const stopListening = useCallback(async () => {
    if (!recordingRef.current) {
      return;
    }

    try {
      setIsRecording(false);
      stopDurationTimer();
      onStop?.();

      const recording = recordingRef.current;
      await recording.stopAndUnloadAsync();
      
      const uri = recording.getURI();
      recordingRef.current = null;

      if (uri) {
        setIsProcessing(true);
        await processAudioFile(uri);
      }
    } catch (error) {
      console.error("Error stopping recording:", error);
      setIsRecording(false);
      setIsProcessing(false);
      onError?.({ 
        error: "Failed to stop recording",
        code: "RECORDING_STOP_FAILED",
        details: error
      });
    }
  }, [onError, onStop, stopDurationTimer]);

  const processAudioFile = useCallback(async (audioUri) => {
    try {
      // Read audio file
      const audioInfo = await FileSystem.getInfoAsync(audioUri);
      
      if (!audioInfo.exists) {
        throw new Error("Audio file not found");
      }

      // For demo purposes, simulate speech recognition
      // In a real app, you would send this to a speech recognition service
      // like Google Speech-to-Text, Azure Speech, or similar
      
      const mockTranscription = await simulateSpeechRecognition(audioUri);
      
      setTranscript(mockTranscription.text);
      setConfidence(mockTranscription.confidence);
      setIsProcessing(false);
      
      onResult?.(mockTranscription.text, mockTranscription.confidence);
      
      // Clean up temporary file
      await FileSystem.deleteAsync(audioUri, { idempotent: true });
      
    } catch (error) {
      console.error("Error processing audio:", error);
      setIsProcessing(false);
      onError?.({ 
        error: "Failed to process audio",
        code: "AUDIO_PROCESSING_FAILED",
        details: error
      });
    }
  }, [onResult, onError]);

  // Mock speech recognition function
  // Replace with actual speech recognition service integration
  const simulateSpeechRecognition = useCallback(async (audioUri) => {
    // Simulate processing delay
    await new Promise(resolve => setTimeout(resolve, 1000 + Math.random() * 2000));
    
    const mockPhrases = [
      "Hello JARVIS, how are you today?",
      "What time is it?",
      "Tell me a joke",
      "What's the weather like?",
      "Play some music",
      "Set a reminder for tomorrow",
      "Turn on the lights",
      "What's my schedule today?",
      "Send a message to my friend",
      "Check my emails",
    ];
    
    const randomPhrase = mockPhrases[Math.floor(Math.random() * mockPhrases.length)];
    const randomConfidence = 0.7 + Math.random() * 0.3; // 0.7 to 1.0
    
    return {
      text: randomPhrase,
      confidence: randomConfidence,
    };
  }, []);

  const cancelListening = useCallback(() => {
    if (recordingRef.current) {
      try {
        recordingRef.current.stopAsync();
        recordingRef.current.unloadAsync();
      } catch (error) {
        console.error("Error canceling recording:", error);
      }
      recordingRef.current = null;
    }
    
    setIsRecording(false);
    setIsProcessing(false);
    stopDurationTimer();
  }, [stopDurationTimer]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      cancelListening();
    };
  }, [cancelListening]);

  return {
    isRecording,
    isProcessing,
    transcript,
    confidence,
    duration,
    hasPermission,
    startListening,
    stopListening,
    cancelListening,
  };
};

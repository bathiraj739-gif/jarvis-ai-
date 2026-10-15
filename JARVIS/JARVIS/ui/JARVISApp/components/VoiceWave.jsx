// Animated voice waveform component placeholder for JARVIS.
// Full implementation will be added in Step 16.

import React from "react";
import { View, StyleSheet } from "react-native";

const VoiceWave = () => {
  return <View style={styles.wave} />;
};

const styles = StyleSheet.create({
  wave: {
    width: "80%",
    height: 40,
    borderRadius: 20,
    backgroundColor: "#22c55e",
    opacity: 0.3,
  },
});

export default VoiceWave;


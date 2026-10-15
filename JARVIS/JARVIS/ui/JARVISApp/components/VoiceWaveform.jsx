// JARVIS Voice Waveform Component
// Animated waveform visualization for voice input

import React, { useEffect, useRef } from "react";
import { View, StyleSheet, Animated } from "react-native";

const VoiceWaveform = ({ isActive = false, color = "#9370DB", height = 60 }) => {
  const barWidth = 4;
  const barSpacing = 3;
  const barCount = 20;
  
  // Create animated values for each bar
  const animatedValues = useRef(
    Array(barCount)
      .fill(0)
      .map(() => new Animated.Value(0.3))
  ).current;

  useEffect(() => {
    if (isActive) {
      // Start animation when active
      const animations = animatedValues.map((value, index) => {
        return Animated.loop(
          Animated.sequence([
            Animated.timing(value, {
              toValue: Math.random() * 0.8 + 0.2,
              duration: 200 + Math.random() * 300,
              useNativeDriver: true,
            }),
            Animated.timing(value, {
              toValue: 0.3,
              duration: 200 + Math.random() * 300,
              useNativeDriver: true,
            }),
          ])
        );
      });
      
      animations.forEach(anim => anim.start());
      
      return () => {
        animations.forEach(anim => anim.stop());
      };
    } else {
      // Reset bars when inactive
      const resetAnimations = animatedValues.map(value =>
        Animated.timing(value, {
          toValue: 0.3,
          duration: 200,
          useNativeDriver: true,
        })
      );
      
      Animated.parallel(resetAnimations).start();
    }
  }, [isActive]);

  const renderBars = () => {
    return animatedValues.map((animatedValue, index) => (
      <Animated.View
        key={index}
        style={[
          styles.bar,
          {
            height: animatedValue.interpolate({
              inputRange: [0, 1],
              outputRange: [height * 0.3, height],
            }),
            backgroundColor: color,
            opacity: animatedValue.interpolate({
              inputRange: [0, 1],
              outputRange: [0.5, 1],
            }),
          },
        ]}
      />
    ));
  };

  return (
    <View style={[styles.container, { height }]}>
      {renderBars()}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
  },
  bar: {
    width: 4,
    marginHorizontal: 1.5,
    borderRadius: 2,
  },
});

export default VoiceWaveform;

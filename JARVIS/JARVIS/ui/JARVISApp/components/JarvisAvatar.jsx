import React, { useEffect, useRef } from "react";
import {
  View,
  Text,
  StyleSheet,
  Animated,
  Image,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import orbImg from "../assets/orb.png";

const JarvisAvatar = ({ mood = "neutral", isProcessing = false, size = 150 }) => {
  const pulseAnimation = useRef(new Animated.Value(1)).current;
  const rotationAnimation = useRef(new Animated.Value(0)).current;
  const innerRotationAnimation = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    // Pulse animation when processing or breathing
    const animatePulse = () => {
      Animated.loop(
        Animated.sequence([
          Animated.timing(pulseAnimation, {
            toValue: isProcessing ? 1.15 : 1.05,
            duration: isProcessing ? 800 : 2000,
            useNativeDriver: true,
          }),
          Animated.timing(pulseAnimation, {
            toValue: 1,
            duration: isProcessing ? 800 : 2000,
            useNativeDriver: true,
          }),
        ])
      ).start();
    };
    animatePulse();
  }, [isProcessing]);

  useEffect(() => {
    // Continuous rotation
    Animated.loop(
      Animated.timing(rotationAnimation, {
        toValue: 1,
        duration: 20000,
        useNativeDriver: true,
      })
    ).start();

    Animated.loop(
      Animated.timing(innerRotationAnimation, {
        toValue: 1,
        duration: 15000,
        useNativeDriver: true,
      })
    ).start();
  }, []);

  const spin = rotationAnimation.interpolate({
    inputRange: [0, 1],
    outputRange: ['0deg', '360deg'],
  });

  const reverseSpin = innerRotationAnimation.interpolate({
    inputRange: [0, 1],
    outputRange: ['360deg', '0deg'],
  });

  return (
    <View style={[styles.container, { width: size * 1.5, height: size * 1.5 }]}>
      {/* Outer Glow */}
      <View style={[styles.glow, { width: size * 1.2, height: size * 1.2, borderRadius: size * 0.6 }]} />
      
      {/* Rotating Ring 1 */}
      <Animated.View style={[
        styles.ring, 
        { 
          width: size * 1.4, 
          height: size * 1.4, 
          borderRadius: size * 0.7,
          borderColor: 'rgba(0, 242, 255, 0.4)',
          borderWidth: 2,
          borderStyle: 'dashed',
          transform: [{ rotate: spin }]
        }
      ]} />

      {/* Rotating Ring 2 */}
      <Animated.View style={[
        styles.ring, 
        { 
          width: size * 1.2, 
          height: size * 1.2, 
          borderRadius: size * 0.6,
          borderColor: 'rgba(0, 119, 255, 0.3)',
          borderWidth: 3,
          transform: [{ rotate: reverseSpin }]
        }
      ]} />

      {/* Core Orb Image */}
      <Animated.View style={{ 
        width: size, 
        height: size, 
        transform: [{ scale: pulseAnimation }] 
      }}>
        <Image 
          source={orbImg} 
          style={{ width: '100%', height: '100%', resizeMode: 'contain' }} 
        />
      </Animated.View>
      
      {isProcessing && (
        <View style={styles.processingOverlay}>
          <Text style={styles.processingText}>ANALYZING...</Text>
        </View>
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    justifyContent: "center",
    alignItems: "center",
    position: "relative",
  },
  glow: {
    position: "absolute",
    backgroundColor: '#00f2ff',
    opacity: 0.1,
    shadowColor: '#00f2ff',
    shadowOffset: { width: 0, height: 0 },
    shadowOpacity: 1,
    shadowRadius: 50,
    elevation: 20,
  },
  ring: {
    position: "absolute",
  },
  processingOverlay: {
    position: "absolute",
    bottom: -40,
  },
  processingText: {
    color: '#00f2ff',
    fontSize: 10,
    letterSpacing: 2,
    fontFamily: 'monospace',
    textShadowColor: '#00f2ff',
    textShadowRadius: 5,
  }
});

export default JarvisAvatar;

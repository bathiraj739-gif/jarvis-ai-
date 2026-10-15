// JARVIS Filter Chip Component
// Reusable filter chip for categories and tags

import React from "react";
import {
  TouchableOpacity,
  Text,
  StyleSheet,
  Animated,
} from "react-native";

const FilterChip = ({
  label,
  selected = false,
  onPress,
  color = "#9370DB",
  size = "medium",
}) => {
  const scaleAnimation = React.useRef(new Animated.Value(1)).current;

  React.useEffect(() => {
    Animated.spring(scaleAnimation, {
      toValue: selected ? 1.05 : 1,
      useNativeDriver: true,
      tension: 100,
      friction: 8,
    }).start();
  }, [selected]);

  const getSizeStyles = () => {
    switch (size) {
      case "small":
        return {
          container: styles.smallContainer,
          text: styles.smallText,
        };
      case "large":
        return {
          container: styles.largeContainer,
          text: styles.largeText,
        };
      default:
        return {
          container: styles.mediumContainer,
          text: styles.mediumText,
        };
    }
  };

  const sizeStyles = getSizeStyles();

  return (
    <Animated.View style={{ transform: [{ scale: scaleAnimation }] }}>
      <TouchableOpacity
        style={[
          styles.container,
          sizeStyles.container,
          {
            backgroundColor: selected ? color : "rgba(255, 255, 255, 0.1)",
            borderColor: selected ? color : "rgba(255, 255, 255, 0.2)",
            borderWidth: 1,
          },
        ]}
        onPress={onPress}
        activeOpacity={0.7}
      >
        <Text
          style={[
            styles.text,
            sizeStyles.text,
            {
              color: selected ? "#fff" : "#9CA3AF",
            },
          ]}
        >
          {label}
        </Text>
      </TouchableOpacity>
    </Animated.View>
  );
};

const styles = StyleSheet.create({
  container: {
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 8,
    marginRight: 8,
  },
  text: {
    fontWeight: "500",
    textAlign: "center",
  },
  // Small size styles
  smallContainer: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
  },
  smallText: {
    fontSize: 12,
  },
  // Medium size styles
  mediumContainer: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
  },
  mediumText: {
    fontSize: 14,
  },
  // Large size styles
  largeContainer: {
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 24,
  },
  largeText: {
    fontSize: 16,
  },
});

export default FilterChip;

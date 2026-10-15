// JARVIS WebSocket Hook
// Manages WebSocket connection to FastAPI backend

import { useState, useEffect, useRef, useCallback } from "react";

const WS_URL = "ws://127.0.0.1:8000/ws";
const RECONNECT_INTERVAL = 3000;
const MAX_RECONNECT_ATTEMPTS = 10;

export const useWebSocket = ({
  onMessage,
  onConnect,
  onDisconnect,
  onError,
  autoConnect = true,
}) => {
  const [isConnected, setIsConnected] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState("disconnected");
  const [reconnectAttempts, setReconnectAttempts] = useState(0);
  
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const messageQueueRef = useRef([]);
  const callbacksRef = useRef({
    onMessage,
    onConnect,
    onDisconnect,
    onError,
  });

  // Update callbacks when they change
  useEffect(() => {
    callbacksRef.current = { onMessage, onConnect, onDisconnect, onError };
  }, [onMessage, onConnect, onDisconnect, onError]);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    try {
      setConnectionStatus("connecting");
      wsRef.current = new WebSocket(WS_URL);

      wsRef.current.onopen = () => {
        setIsConnected(true);
        setConnectionStatus("connected");
        setReconnectAttempts(0);
        
        // Send queued messages
        messageQueueRef.current.forEach(message => {
          wsRef.current?.send(JSON.stringify(message));
        });
        messageQueueRef.current = [];
        
        callbacksRef.current.onConnect?.();
      };

      wsRef.current.onmessage = (event) => {
        try {
          const message = event.data;
          callbacksRef.current.onMessage?.(message);
        } catch (error) {
          console.error("Error processing WebSocket message:", error);
        }
      };

      wsRef.current.onclose = (event) => {
        setIsConnected(false);
        setConnectionStatus("disconnected");
        callbacksRef.current.onDisconnect?.(event);
        
        // Attempt reconnection if not a normal closure
        if (!event.wasClean && reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
          scheduleReconnect();
        }
      };

      wsRef.current.onerror = (error) => {
        setConnectionStatus("error");
        callbacksRef.current.onError?.(error);
      };

    } catch (error) {
      console.error("Error creating WebSocket connection:", error);
      setConnectionStatus("error");
      callbacksRef.current.onError?.(error);
    }
  }, [reconnectAttempts]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
    
    if (wsRef.current) {
      wsRef.current.close(1000, "Disconnected by user");
      wsRef.current = null;
    }
    
    setIsConnected(false);
    setConnectionStatus("disconnected");
    setReconnectAttempts(0);
  }, []);

  const scheduleReconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      return;
    }

    reconnectTimeoutRef.current = setTimeout(() => {
      setReconnectAttempts(prev => prev + 1);
      connect();
      reconnectTimeoutRef.current = null;
    }, RECONNECT_INTERVAL);
  }, [connect]);

  const sendMessage = useCallback((message) => {
    const messageToSend = {
      ...message,
      timestamp: new Date().toISOString(),
      message_id: `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
    };

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(JSON.stringify(messageToSend));
      } catch (error) {
        console.error("Error sending WebSocket message:", error);
      }
    } else {
      // Queue message for when connection is restored
      messageQueueRef.current.push(messageToSend);
      
      // Try to connect if not connected
      if (connectionStatus === "disconnected") {
        connect();
      }
    }
  }, [connectionStatus, connect]);

  const sendPing = useCallback(() => {
    sendMessage({
      type: "ping",
      data: { timestamp: new Date().toISOString() },
    });
  }, [sendMessage]);

  // Auto-connect on mount
  useEffect(() => {
    if (autoConnect) {
      connect();
    }

    return () => {
      disconnect();
    };
  }, [autoConnect, connect, disconnect]);

  // Periodic ping to keep connection alive
  useEffect(() => {
    if (!isConnected) return;

    const pingInterval = setInterval(() => {
      sendPing();
    }, 30000); // Ping every 30 seconds

    return () => clearInterval(pingInterval);
  }, [isConnected, sendPing]);

  return {
    isConnected,
    connectionStatus,
    reconnectAttempts,
    sendMessage,
    sendPing,
    connect,
    disconnect,
  };
};

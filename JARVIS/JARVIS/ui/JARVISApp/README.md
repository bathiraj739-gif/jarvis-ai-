# JARVIS Mobile Application

A comprehensive React Native mobile application for the JARVIS AI assistant, built with Expo and featuring real-time WebSocket connectivity to the FastAPI backend.

## Features

### 🏠 **Home Screen**
- Animated JARVIS avatar with mood indicators
- Real-time voice waveform visualization
- Voice recognition and text command input
- System status monitoring (CPU, Memory, Temperature)
- Command history and responses
- WebSocket real-time updates

### 🧠 **Memory Screen**
- Memory management with search and filtering
- Category and tag-based organization
- Add/edit/delete memory functionality
- Statistics dashboard
- Real-time synchronization

### ⚙️ **Automation Screen**
- Scheduled jobs management
- Multiple trigger types (cron, interval, date, event)
- Job execution monitoring
- Scheduler status control
- Statistics and filtering

### 🔌 **Plugin Screen**
- Plugin management with enable/disable toggles
- Category-based organization
- Plugin details and configuration
- Search and filtering
- Installation/uninstallation support

### ⚙️ **Settings Screen**
- **API Keys**: Configure Groq, ElevenLabs, Porcupine, Weather, News APIs
- **Voice Settings**: Voice selection, language (Tamil/English), speed, pitch
- **Security**: Voice authentication, session timeout, biometric auth
- **Notifications**: Push notifications, sound, vibration preferences
- **General**: Theme, auto-start, debug mode

## Technical Architecture

### 🔄 **Real-time Connectivity**
- WebSocket integration with FastAPI backend
- Live status updates and notifications
- Message queuing and automatic reconnection
- Authentication and security

### 🎨 **User Experience**
- Smooth animations and transitions
- Intuitive bottom tab navigation
- Responsive design for all screen sizes
- Dark theme with gradient backgrounds

### 📱 **Component Architecture**
- Reusable components for consistent UI
- Custom hooks for WebSocket and voice recognition
- Modal-based interactions
- Comprehensive error handling

## Installation & Setup

### Prerequisites
- Node.js 18+ 
- Expo CLI
- React Native development environment

### Setup Steps

1. **Install dependencies**
```bash
npm install
```

2. **Start development server**
```bash
npm start
```

3. **Run on device/simulator**
```bash
# Android
npm run android

# iOS  
npm run ios

# Web
npm run web
```

### Environment Configuration

Create a `.env` file in the root directory:

```env
# WebSocket Server
WS_URL=ws://127.0.0.1:8000/ws

# API Endpoints
API_BASE_URL=http://127.0.0.1:8000

# Development
DEV_MODE=true
```

## API Integration

### WebSocket Messages

The app communicates with the FastAPI backend via WebSocket using these message types:

#### Client to Server
- `command` - Send text or voice commands
- `auth_request` - Authentication requests
- `ping` - Connection health check

#### Server to Client
- `text_response` - Text responses from JARVIS
- `voice_response` - Voice response data
- `status_update` - System status updates
- `mood_update` - JARVIS mood changes
- `system_status` - System monitoring data

### REST API Endpoints

The app connects to these FastAPI endpoints:
- `/api/commands/*` - Command processing
- `/api/memory/*` - Memory management
- `/api/automation/*` - Job scheduling
- `/api/plugins/*` - Plugin management

## Component Structure

### Screens
- `HomeScreen.jsx` - Main interface with JARVIS interaction
- `MemoryScreen.jsx` - Memory management interface
- `AutomationScreen.jsx` - Job scheduling interface
- `PluginScreen.jsx` - Plugin management interface
- `SettingsScreen.jsx` - Configuration interface

### Components
- `VoiceWaveform.jsx` - Animated voice visualization
- `CommandInput.jsx` - Custom text input with voice
- `StatusCard.jsx` - System status display
- `MemoryCard.jsx` - Memory entry display
- `JobCard.jsx` - Scheduled job display
- `PluginCard.jsx` - Plugin management card
- `SettingsItem.jsx` - Settings list item
- `FilterChip.jsx` - Reusable filter component

### Modals
- `AddMemoryModal.jsx` - Memory creation/editing
- `AddJobModal.jsx` - Job creation/editing
- `PluginDetailsModal.jsx` - Plugin information
- `ApiKeyModal.jsx` - API key configuration
- `VoiceSelectionModal.jsx` - Voice settings

### Hooks
- `useWebSocket.js` - WebSocket connection management
- `useVoiceRecognition.js` - Voice input processing

## Navigation

The app uses React Navigation with:
- **Bottom Tab Navigator** - Main navigation between 5 screens
- **Custom Theme** - Dark theme matching JARVIS aesthetic
- **Gesture Handling** - Smooth transitions and interactions

## Security Features

### Authentication
- Voice biometrics integration
- Session management
- API key encryption
- Biometric authentication support

### Data Protection
- Encrypted local storage
- Secure WebSocket connections
- API key validation
- Input sanitization

## Performance Optimizations

### Rendering
- Efficient list rendering with FlatList
- Image optimization and caching
- Animation performance optimization
- Memory management

### Network
- WebSocket connection pooling
- Request deduplication
- Offline data caching
- Background sync

## Development

### Code Style
- ESLint configuration for consistency
- TypeScript support for type safety
- Component documentation
- Error boundary implementation

### Testing
- Jest unit testing setup
- Component testing with React Testing Library
- Integration testing for WebSocket
- E2E testing support

## Build & Deployment

### Development Build
```bash
# Development build
expo build:android --profile development
expo build:ios --profile development
```

### Production Build
```bash
# Production build
expo build:android --profile production
expo build:ios --profile production
```

### App Store Deployment
- iOS App Store configuration
- Google Play Store setup
- App signing and certificates
- Store listing optimization

## Troubleshooting

### Common Issues

1. **WebSocket Connection Failed**
   - Check FastAPI server is running
   - Verify WebSocket URL in environment
   - Check network connectivity

2. **Voice Recognition Not Working**
   - Verify microphone permissions
   - Check audio recording permissions
   - Ensure voice recognition service is available

3. **API Keys Not Saving**
   - Check secure storage permissions
   - Verify API key format validation
   - Check WebSocket connection status

### Debug Mode

Enable debug mode in Settings to:
- View detailed WebSocket logs
- Monitor API request/response
- Track performance metrics
- Enable developer options

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Submit pull request
5. Code review and merge

## License

MIT License - see LICENSE file for details

## Support

For support and questions:
- GitHub Issues
- Documentation Wiki
- Community Discord
- Email support

---

**JARVIS Mobile** - Your AI assistant in your pocket, powered by React Native and FastAPI.

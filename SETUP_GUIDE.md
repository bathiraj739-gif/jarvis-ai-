# JARVIS Multi-Device Setup Guide

## Overview
This guide walks you through setting up JARVIS to run across your PC (backend) and communicate with Android/React frontends.

---

## 1. Backend Setup (Python/FastAPI)

### Prerequisites
- Python 3.8+
- MySQL Server running locally
- Virtual environment (recommended)

### Steps

1. **Navigate to backend folder:**
   ```bash
   cd JARVIS/JARVIS
   ```

2. **Create virtual environment (first time only):**
   ```bash
   python -m venv .venv
   ```

3. **Activate virtual environment:**
   - Windows CMD:
     ```bash
     .venv\Scripts\activate.bat
     ```
   - Windows PowerShell:
     ```bash
     .venv\Scripts\Activate.ps1
     ```

4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Configure environment variables:**
   - Copy `.env.example` to `.env`
   - Open `.env` and update:
     - `DB_HOST`, `DB_USER`, `DB_PASSWORD` (for your MySQL setup)
     - `GROQ_API_KEY`, `ELEVENLABS_API_KEY` (get from their websites)

6. **Run the backend:**
   ```bash
   uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   
   The backend is now accessible at:
   - **Localhost:** `http://localhost:8000`
   - **LAN:** `http://YOUR_PC_IP:8000` (e.g., `http://192.168.1.10:8000`)

   To find your PC's IP:
   - Windows CMD: `ipconfig` → look for IPv4 Address (e.g., 192.168.1.x)

---

## 2. React Frontend Setup

### Prerequisites
- Node.js 16+
- npm or yarn

### Steps

1. **Navigate to frontend folder:**
   ```bash
   cd frountend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Configure environment:**
   - Create `.env.local` in the `frountend` folder:
     ```
     VITE_API_BASE_URL=http://localhost:8000
     ```
   - For phones on same WiFi, use your PC's LAN IP:
     ```
     VITE_API_BASE_URL=http://192.168.1.10:8000
     ```

4. **Run development server:**
   ```bash
   npm run dev
   ```

5. **Access the frontend:**
   - Locally: `http://localhost:5173`
   - From another device on LAN: `http://YOUR_PC_IP:5173`

---

## 3. Android App Setup

### Prerequisites
- Android Studio
- Android SDK 29+
- Virtual Device (Emulator) or Physical Device with USB Debug enabled

### Steps

1. **Open `JARVIS_Android_Native` in Android Studio**

2. **Configure API endpoint:**
   - Edit `JARVIS_Android_Native/MainActivity.kt`
   - Find `BASE_URL` in `RetrofitClient`:
     ```kotlin
     private const val BASE_URL = "http://10.0.2.2:8000/"  // Emulator
     // OR
     private const val BASE_URL = "http://192.168.1.10:8000/"  // Physical phone on WiFi
     ```
   - Update based on your setup (see "Finding Your PC IP" below)

3. **Build & Run:**
   - Connect emulator or device
   - Click "Run" in Android Studio

4. **Test the connection:**
   - Open the app
   - Type a message in the chat box and hit Send
   - If connected, JARVIS should respond

---

## Finding Your PC IP Address

### Windows

**Via Command Prompt:**
```bash
ipconfig
```
Look for "IPv4 Address" under your active network connection (e.g., `192.168.1.10`)

**Via PowerShell:**
```powershell
Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.InterfaceAlias -like "*Wi-Fi*"}
```

### Using IP Address

Once you have your IP (e.g., `192.168.1.10`):

| Client | URL |
|--------|-----|
| **Backend** | `uvicorn ... --host 0.0.0.0` (listens on all interfaces) |
| **React** (same WiFi) | `http://192.168.1.10:5173` |
| **Android Emulator** | `http://10.0.2.2:8000` (special alias for emulator) |
| **Android Phone** (same WiFi) | `http://192.168.1.10:8000` |

---

## Troubleshooting

### Backend won't start
- **MySQL not running?** → Start MySQL service
- **Port 8000 in use?** → Change port: `uvicorn backend.main:app --port 8001`
- **DB connection error?** → Check DB_HOST, DB_USER, DB_PASSWORD in `.env`

### Frontend can't connect to backend
- **Check `.env.local` API_BASE_URL** → Must be reachable from your device
- **Firewall blocking?** → Allow port 8000 in Windows Firewall
- **CORS error?** → Backend has `CORS(allow_origins=["*"])` enabled

### Android app can't reach backend
- **Emulator?** → Use `http://10.0.2.2:8000`
- **Physical phone?** → Use `http://YOUR_PC_IP:8000` and verify you're on same WiFi
- **Check backend logs** → Should see incoming requests

### "Error communicating with JARVIS backend"
- Backend might not be running
- API_BASE_URL is incorrect
- Check network connectivity (ping test)

---

## Quick Start (TL;DR)

1. **Terminal 1 - Backend:**
   ```bash
   cd JARVIS/JARVIS
   .venv\Scripts\activate.bat
   uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```

2. **Terminal 2 - Frontend:**
   ```bash
   cd frountend
   npm run dev
   ```

3. **Android:**
   - Update `BASE_URL` in MainActivity.kt
   - Run from Android Studio

4. **Access:**
   - React: `http://localhost:5173`
   - JARVIS: `http://localhost:8000/api/v1/health`

---

## Next Steps

- [ ] Add HTTPS support for external access
- [ ] Implement database authentication
- [ ] Add rate limiting
- [ ] Deploy backend to cloud (AWS/GCP/etc)
- [ ] Pre-download STT/TTS models

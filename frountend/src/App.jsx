import { useState, useEffect, useRef } from 'react'
import orbImg from './assets/orb.png'
import './index.css'

// Use environment variable for API base URL, fallback to localhost
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

function App() {
  const [messages, setMessages] = useState([
    { id: 1, sender: 'jarvis', text: 'Online and ready. How can I help you today?' }
  ])
  const [inputText, setInputText] = useState('')
  const [isRecording, setIsRecording] = useState(false)
  const [systemStats, setSystemStats] = useState({
    cpu: '02%',
    memory: '1.2GB/16GB',
    network: '80ms',
    dbStatus: 'pending'
  })
  const [isProcessing, setIsProcessing] = useState(false)
  const chatEndRef = useRef(null)
  const mediaRecorderRef = useRef(null)
  const mediaStreamRef = useRef(null)
  const audioChunksRef = useRef([])
  const isProcessingRef = useRef(false)
  const lastCommandRef = useRef({ text: '', time: 0 })

  // Text-to-speech for JARVIS responses
  const speakResponse = (text) => {
    if (!text || typeof window === 'undefined' || !window.speechSynthesis) return
    try {
      window.speechSynthesis.cancel()
      const clean = text.replace(/^[⚡🎤🔴⏹️⏳\s]+/, '')
      const utterance = new SpeechSynthesisUtterance(clean)
      utterance.rate = 1.05
      utterance.pitch = 1.0
      const voices = window.speechSynthesis.getVoices()
      const preferred = voices.find(v => v.lang && v.lang.startsWith('en') && (v.name.includes('David') || v.name.includes('Natural') || v.name.includes('Google') || v.name.includes('Desktop')))
      if (preferred) utterance.voice = preferred
      window.speechSynthesis.speak(utterance)
    } catch (err) {
      console.debug('Speech synthesis error:', err)
    }
  }

  // Prevent duplicate execution of identical rapid commands
  const isDuplicateCommand = (cmd) => {
    const now = Date.now()
    const normalized = (cmd || '').trim().toLowerCase()
    if (lastCommandRef.current.text === normalized && (now - lastCommandRef.current.time) < 2000) {
      return true
    }
    lastCommandRef.current = { text: normalized, time: now }
    return false
  }

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  useEffect(() => {
    // Check health status from backend
    const checkHealth = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/v1/health`)
        const data = await res.json()
        setSystemStats(prev => ({
          ...prev,
          dbStatus: data.database || 'offline'
        }))
      } catch (e) {
        setSystemStats(prev => ({ ...prev, dbStatus: 'offline' }))
      }
    }
    checkHealth()
    const interval = setInterval(checkHealth, 5000)
    return () => clearInterval(interval)
  }, [])

  // Safely release microphone hardware tracks
  const releaseMediaStream = () => {
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach(track => {
        try {
          track.stop()
        } catch (e) {
          // ignore track stop error
        }
      })
      mediaStreamRef.current = null
    }
  }

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        try {
          mediaRecorderRef.current.stop()
        } catch (e) {}
      }
      releaseMediaStream()
    }
  }, [])

  // Detect supported MediaRecorder MIME type & matching file extension
  const getSupportedMimeType = () => {
    if (typeof MediaRecorder === 'undefined') return null
    const candidates = [
      { mime: 'audio/webm;codecs=opus', ext: 'webm' },
      { mime: 'audio/webm', ext: 'webm' },
      { mime: 'audio/ogg;codecs=opus', ext: 'ogg' },
      { mime: 'audio/ogg', ext: 'ogg' },
      { mime: 'audio/mp4', ext: 'mp4' },
      { mime: 'audio/wav', ext: 'wav' }
    ]
    for (const c of candidates) {
      if (MediaRecorder.isTypeSupported(c.mime)) {
        return c
      }
    }
    return { mime: '', ext: 'webm' }
  }

  // Upload recorded audio directly to /api/v1/voice
  const handleVoiceUpload = async (audioBlob, ext) => {
    if (isProcessingRef.current) return
    isProcessingRef.current = true
    setIsProcessing(true)

    const tempMsgId = Date.now()
    setMessages(prev => [
      ...prev,
      { id: tempMsgId, sender: 'jarvis', text: '⚡ Transcribing audio & executing command...' }
    ])

    try {
      const formData = new FormData()
      formData.append('file', audioBlob, `voice_command.${ext}`)
      formData.append('user_id', 'default_user')

      const response = await fetch(`${API_BASE_URL}/api/v1/voice`, {
        method: 'POST',
        body: formData
      })

      if (!response.ok) {
        let errDetail = 'Failed to process voice command.'
        try {
          const errJson = await response.json()
          errDetail = errJson.detail || errJson.error || errDetail
        } catch (e) {
          errDetail = `HTTP ${response.status}: ${response.statusText}`
        }
        setMessages(prev => prev.map(m => m.id === tempMsgId ? {
          id: tempMsgId,
          sender: 'jarvis',
          text: `Voice processing error: ${errDetail}`
        } : m))
        return
      }

      const data = await response.json()
      if (data.status === 'error' || data.error) {
        setMessages(prev => prev.map(m => m.id === tempMsgId ? {
          id: tempMsgId,
          sender: 'jarvis',
          text: `Voice processing error: ${data.error}`
        } : m))
        return
      }

      const userText = data.text_transcribed || 'Voice command'
      const jarvisResponse = data.spoken_response || data.response || data.message || 'Command executed.'

      setMessages(prev => {
        const filtered = prev.filter(m => m.id !== tempMsgId)
        return [
          ...filtered,
          { id: Date.now(), sender: 'user', text: `🎤 ${userText}` },
          { id: Date.now() + 1, sender: 'jarvis', text: jarvisResponse }
        ]
      })
      speakResponse(jarvisResponse)
    } catch (error) {
      console.error('Error uploading voice command:', error)
      setMessages(prev => prev.map(m => m.id === tempMsgId ? {
        id: tempMsgId,
        sender: 'jarvis',
        text: 'Network or server error while transmitting voice command.'
      } : m))
    } finally {
      isProcessingRef.current = false
      setIsProcessing(false)
    }
  }

  const handleSend = async (e) => {
    if (e && e.preventDefault) e.preventDefault()
    const textToSend = inputText.trim()
    if (!textToSend) return

    if (isDuplicateCommand(textToSend)) {
      console.warn('Duplicate command skipped:', textToSend)
      return
    }

    const userMsg = { id: Date.now(), sender: 'user', text: textToSend }
    setMessages(prev => [...prev, userMsg])
    setInputText('')

    try {
      // 1. Try unified desktop execution endpoint
      const response = await fetch(`${API_BASE_URL}/api/v1/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command: textToSend, source: 'text', user_id: 'default_user' })
      })

      if (response.ok) {
        const data = await response.json()
        const reply = data.spoken_response || data.message || data.response || "Command executed."
        const jarvisMsg = { 
          id: Date.now() + 1, 
          sender: 'jarvis', 
          text: reply 
        }
        setMessages(prev => [...prev, jarvisMsg])
        speakResponse(reply)
        return
      }

      // 2. Fallback to /api/v1/chat endpoint
      const fallbackRes = await fetch(`${API_BASE_URL}/api/v1/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: textToSend, message: textToSend, user_id: 'default_user' })
      })

      if (!fallbackRes.ok) {
        console.error(`Backend returned HTTP error status: ${fallbackRes.status}`)
        let errorDetail = `HTTP ${fallbackRes.status}`
        try {
          const errData = await fallbackRes.json()
          errorDetail = errData.detail || errData.error || errorDetail
        } catch (_) {}
        setMessages(prev => [...prev, { 
          id: Date.now() + 1, 
          sender: 'jarvis', 
          text: `Neural core error (${errorDetail}). Please check backend service.` 
        }])
        return
      }

      const data = await fallbackRes.json()
      const reply = data.spoken_response || data.response || data.message || "I'm sorry, I couldn't process that request."
      const jarvisMsg = { 
        id: Date.now() + 1, 
        sender: 'jarvis', 
        text: reply 
      }
      setMessages(prev => [...prev, jarvisMsg])
      speakResponse(reply)
    } catch (error) {
      console.error('Network / connection error while contacting backend:', error)
      setMessages(prev => [...prev, { 
        id: Date.now() + 1, 
        sender: 'jarvis', 
        text: "Error communicating with the neural core. Please check backend connection." 
      }])
    }
  }

  const toggleRecording = async () => {
    if (isProcessing) return

    if (isRecording) {
      // User clicked again: stop recording which triggers recorder.onstop
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        try {
          mediaRecorderRef.current.stop()
        } catch (err) {
          console.error('Error stopping recorder:', err)
          releaseMediaStream()
          setIsRecording(false)
        }
      }
    } else {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === 'undefined') {
        setMessages(prev => [
          ...prev,
          {
            id: Date.now(),
            sender: 'jarvis',
            text: 'Audio recording (MediaRecorder) is not supported in this browser environment.'
          }
        ])
        return
      }

      const typeInfo = getSupportedMimeType()
      audioChunksRef.current = []

      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        mediaStreamRef.current = stream

        const options = typeInfo?.mime ? { mimeType: typeInfo.mime } : {}
        const recorder = new MediaRecorder(stream, options)
        mediaRecorderRef.current = recorder

        recorder.ondataavailable = (event) => {
          if (event.data && event.data.size > 0) {
            audioChunksRef.current.push(event.data)
          }
        }

        recorder.onstop = async () => {
          setIsRecording(false)
          releaseMediaStream()

          const chunks = audioChunksRef.current
          audioChunksRef.current = []

          if (!chunks.length) return

          const mime = recorder.mimeType || typeInfo?.mime || 'audio/webm'
          const ext = typeInfo?.ext || 'webm'
          const audioBlob = new Blob(chunks, { type: mime })

          if (audioBlob.size === 0) return

          await handleVoiceUpload(audioBlob, ext)
        }

        recorder.onerror = (event) => {
          console.error('MediaRecorder error:', event.error)
          setIsRecording(false)
          setIsProcessing(false)
          releaseMediaStream()
          setMessages(prev => [
            ...prev,
            { id: Date.now(), sender: 'jarvis', text: `Recording error: ${event.error?.message || 'Unknown recorder error'}` }
          ])
        }

        recorder.start()
        setIsRecording(true)
      } catch (err) {
        console.error('Microphone error:', err)
        setIsRecording(false)
        releaseMediaStream()
        let errorMsg = 'Failed to access microphone.'
        if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
          errorMsg = 'Microphone permission denied. Please allow microphone access in your browser settings.'
        } else if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
          errorMsg = 'No microphone device was detected on your system.'
        } else if (err.name === 'NotReadableError' || err.name === 'TrackStartError') {
          errorMsg = 'Microphone is currently unavailable or used by another application.'
        }
        setMessages(prev => [
          ...prev,
          { id: Date.now(), sender: 'jarvis', text: errorMsg }
        ])
      }
    }
  }

  return (
    <div className="jarvis-container">
      <header>
        <div className="logo-section">
          <h1>JARVIS MK-II</h1>
        </div>
        <div className="system-status">
          <div className="status-item">
            <div className="status-dot"></div>
            <span>CPU: {systemStats.cpu}</span>
          </div>
          <div className="status-item">
            <div className="status-dot"></div>
            <span>MEM: {systemStats.memory}</span>
          </div>
          <div className="status-item">
            <div className="status-dot"></div>
            <span>DB: {systemStats.dbStatus.toUpperCase()}</span>
          </div>
        </div>
      </header>

      <aside className="sidebar-left">
        <div className="panel">
          <h3>Neural Processors</h3>
          <p style={{fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: '#0077ff'}}>ACTIVE // SECTOR 01</p>
          <div style={{marginTop: '10px', height: '100px', width: '100%', background: 'rgba(0,0,0,0.5)', borderRadius: '4px', overflow: 'hidden'}}>
             <div style={{height: '100%', width: '60%', background: 'linear-gradient(90deg, transparent, var(--jarvis-accent))', animation: 'scan 2s linear infinite'}}></div>
          </div>
        </div>
        <div className="panel">
          <h3>System Core</h3>
          <p style={{fontSize: '0.75rem'}}>OS: V-JARVIS-PRO</p>
          <p style={{fontSize: '0.75rem'}}>UPTIME: 124:12:09</p>
          <p style={{fontSize: '0.75rem'}}>LOCATION: LOCALHOST</p>
        </div>
      </aside>

      <main className="main-content">
        <div className="orb-container">
          <div className="orb-ring ring-1"></div>
          <div className="orb-ring ring-2"></div>
          <img src={orbImg} alt="JARVIS core" className="orb-image" />
        </div>

        <div className="chat-window">
          {messages.map((msg) => (
            <div key={msg.id} className={`message ${msg.sender}`}>
              <div style={{fontSize: '0.65rem', marginBottom: '2px', opacity: 0.6, textTransform: 'uppercase'}}>
                {msg.sender === 'jarvis' ? 'A.I. Transmission' : 'User Auth'}
              </div>
              {msg.text}
            </div>
          ))}
          <div ref={chatEndRef} />
        </div>
      </main>

      <aside className="sidebar-right">
        <div className="panel">
          <h3>Active Memory</h3>
          <ul style={{listStyle: 'none', fontSize: '0.8rem'}}>
            <li>• Conversation Context</li>
            <li>• User Preferences</li>
            <li>• Local Environment</li>
          </ul>
        </div>
        <div className="panel" style={{flexGrow: 1}}>
          <h3>Logs</h3>
          <code style={{fontSize: '0.6rem', color: 'rgba(0, 242, 255, 0.5)'}}>
            [SYS] Initializing core...<br/>
            [SYS] DB Connected.<br/>
            [SYS] Awaiting input.
          </code>
        </div>
      </aside>

      <footer>
        <button 
          className={`voice-btn ${isRecording ? 'active' : ''} ${isProcessing ? 'processing' : ''}`} 
          onClick={toggleRecording}
          disabled={isProcessing}
          title={isProcessing ? "Processing voice command..." : isRecording ? "Click to stop recording & execute command" : "Click to speak voice command"}
        >
          <span style={{color: '#030a16', fontWeight: 'bold'}}>
            {isProcessing ? '⏳' : isRecording ? '⏹️' : '🎤'}
          </span>
        </button>
        <form className="input-wrapper" onSubmit={handleSend}>
          <input 
            type="text" 
            placeholder={
              isRecording 
                ? "🔴 RECORDING VOICE COMMAND... (Click stop to execute)" 
                : isProcessing 
                ? "⚡ TRANSCRIBING & EXECUTING VOICE COMMAND..." 
                : "ACCESS PROTOCOL / ENTER COMMAND..."
            } 
            value={inputText}
            disabled={isProcessing}
            onChange={(e) => setInputText(e.target.value)}
          />
        </form>
        <button 
          onClick={handleSend}
          disabled={isProcessing}
          style={{
            background: 'none', 
            border: 'none', 
            color: isProcessing ? 'rgba(0, 242, 255, 0.3)' : 'var(--jarvis-accent)', 
            cursor: isProcessing ? 'not-allowed' : 'pointer', 
            fontSize: '1.2rem'
          }}
        >
          ➤
        </button>
      </footer>
      
      <style>{`
        @keyframes scan {
          from { transform: translateX(-100%); }
          to { transform: translateX(200%); }
        }
        .voice-btn:disabled {
          cursor: not-allowed;
          opacity: 0.7;
        }
        .voice-btn.processing {
          background: #ffb703;
        }
      `}</style>
    </div>
  )
}

export default App

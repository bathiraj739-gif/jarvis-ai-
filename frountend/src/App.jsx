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
  const chatEndRef = useRef(null)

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

  const handleSend = async (e) => {
    if (e && e.preventDefault) e.preventDefault()
    if (!inputText.trim()) return

    const userMsg = { id: Date.now(), sender: 'user', text: inputText }
    setMessages(prev => [...prev, userMsg])
    setInputText('')

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: inputText, user_id: 'default_user' })
      })
      const data = await response.json()
      
      const jarvisMsg = { 
        id: Date.now() + 1, 
        sender: 'jarvis', 
        text: data.response || data.message || "I'm sorry, I couldn't process that request." 
      }
      setMessages(prev => [...prev, jarvisMsg])
    } catch (error) {
      console.error('Error:', error)
      setMessages(prev => [...prev, { 
        id: Date.now() + 1, 
        sender: 'jarvis', 
        text: "Error communicating with the neural core. Please check backend connection." 
      }])
    }
  }

  const toggleRecording = () => {
    setIsRecording(!isRecording)
    if (!isRecording) {
      // Mock voice start
      setMessages(prev => [...prev, { id: 'voice', sender: 'user', text: '...Listening...' }])
    } else {
      // Mock voice stop - you could implement real STT here
      setMessages(prev => prev.filter(m => m.id !== 'voice'))
      setInputText('Hello Jarvis') // Simulated result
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
        <button className={`voice-btn ${isRecording ? 'active' : ''}`} onClick={toggleRecording}>
          <span style={{color: '#030a16', fontWeight: 'bold'}}>🎤</span>
        </button>
        <form className="input-wrapper" onSubmit={handleSend}>
          <input 
            type="text" 
            placeholder="ACCESS PROTOCOL / ENTER COMMAND..." 
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
          />
        </form>
        <button 
          onClick={handleSend}
          style={{background: 'none', border: 'none', color: 'var(--jarvis-accent)', cursor: 'pointer', fontSize: '1.2rem'}}
        >
          ➤
        </button>
      </footer>
      
      <style>{`
        @keyframes scan {
          from { transform: translateX(-100%); }
          to { transform: translateX(200%); }
        }
      `}</style>
    </div>
  )
}

export default App

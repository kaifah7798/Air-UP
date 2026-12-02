// AI Chat Page – full-screen chat with the AIR-UP AI Assistant
import { useState, useRef, useEffect } from 'react'
import { Bot, Send, MessageCircle, ExternalLink, Loader, Info } from 'lucide-react'
import { chatApi } from '../services/api'
import { useAppStore } from '../context/store'
import type { ChatMessage } from '../types'

const EXAMPLE_QUESTIONS = [
  'Is it safe to go outside today?',
  'Why is PM2.5 dangerous?',
  'What does the AQI mean for my health?',
  'Should I wear a mask today?',
  'What will the AQI be like tomorrow?',
  'How can my school reduce pollution exposure?',
  'What can our community do to improve air quality?',
  'What are the WHO guidelines for PM2.5?',
]

export default function ChatPage() {
  const { selectedCity, preferences } = useAppStore()
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      content: `Hello! I'm the **AIR-UP AI Assistant**, powered by IBM Granite.\n\nI can answer your questions about:\n• Current air quality in ${selectedCity}\n• Health effects of air pollution\n• What you can do to stay safe\n• Community and policy recommendations\n\nWhat would you like to know?`,
      sources: [],
      created_at: new Date().toISOString(),
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId] = useState(() => crypto.randomUUID())
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async (text: string) => {
    if (!text.trim() || loading) return
    setMessages(prev => [...prev, {
      role: 'user', content: text, created_at: new Date().toISOString(),
    }])
    setInput('')
    setLoading(true)
    try {
      const res = await chatApi.sendMessage({
        message: text, session_id: sessionId, city: selectedCity,
      })
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: res.answer,
        sources: res.sources,
        created_at: res.generated_at,
      }])
    } catch {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'I encountered an error retrieving a response. Please check the backend connection and try again.',
        created_at: new Date().toISOString(),
      }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex flex-col h-full max-h-[calc(100vh-10rem)]">
      {/* Header */}
      <div className="flex items-center gap-3 mb-4">
        <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-teal-500 rounded-xl flex items-center justify-center">
          <Bot size={20} className="text-white" />
        </div>
        <div>
          <h1 className="text-xl font-bold text-gray-900">AIR-UP AI Assistant</h1>
          <div className="text-xs text-gray-500">Powered by IBM Granite · RAG Knowledge Base · {selectedCity}</div>
        </div>
      </div>

      {/* Disclaimer */}
      <div className="bg-blue-50 border border-blue-100 rounded-xl px-4 py-2 mb-4 flex items-center gap-2">
        <Info size={14} className="text-blue-500 flex-shrink-0" />
        <p className="text-xs text-blue-700">
          Answers are grounded in WHO guidelines, CPCB standards, and live AQI data.
          Not medical advice — consult a healthcare professional for health decisions.
        </p>
      </div>

      {/* Chat messages */}
      <div className="flex-1 overflow-y-auto space-y-4 mb-4 min-h-0">
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role === 'assistant' && (
              <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
                <Bot size={14} className="text-blue-600" />
              </div>
            )}
            <div className="max-w-2xl">
              <div className={msg.role === 'user' ? 'chat-user' : 'chat-assistant'}>
                <div style={{ whiteSpace: 'pre-wrap' }}>
                  {msg.content.replace(/\*\*(.*?)\*\*/g, '$1')}
                </div>
              </div>
              {msg.role === 'assistant' && msg.sources && msg.sources.length > 0 && (
                <div className="mt-2 space-y-1">
                  <div className="text-xs text-gray-400 font-medium">Sources:</div>
                  {msg.sources.map((s, j) => (
                    <div key={j} className="text-xs text-gray-500 flex items-center gap-1">
                      <ExternalLink size={10} />
                      {s.url ? (
                        <a href={s.url} target="_blank" rel="noopener noreferrer"
                           className="hover:text-blue-600 underline">
                          {s.source_name}
                        </a>
                      ) : s.source_name}
                      {s.published_date && <span className="text-gray-400">({s.published_date.slice(0,4)})</span>}
                    </div>
                  ))}
                </div>
              )}
              <div className="text-xs text-gray-400 mt-1">
                {new Date(msg.created_at).toLocaleTimeString()}
              </div>
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex gap-3 justify-start">
            <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
              <Bot size={14} className="text-blue-600" />
            </div>
            <div className="chat-assistant flex items-center gap-2">
              <Loader size={14} className="animate-spin text-blue-500" />
              <span className="text-gray-400 text-sm">Thinking with IBM Granite...</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Example questions */}
      {messages.length <= 1 && (
        <div className="mb-4">
          <div className="text-xs text-gray-400 font-medium mb-2">Try asking:</div>
          <div className="flex flex-wrap gap-2">
            {EXAMPLE_QUESTIONS.map((q, i) => (
              <button
                key={i}
                onClick={() => sendMessage(q)}
                className="text-xs bg-gray-50 hover:bg-blue-50 hover:text-blue-700 text-gray-600 px-3 py-1.5 rounded-full border border-gray-200 hover:border-blue-200 transition-all"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="flex gap-3">
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && sendMessage(input)}
          placeholder="Ask about air quality, health, or what you can do..."
          className="input flex-1"
          disabled={loading}
        />
        <button
          onClick={() => sendMessage(input)}
          disabled={!input.trim() || loading}
          className="btn-primary px-4"
        >
          <Send size={16} />
        </button>
      </div>
    </div>
  )
}

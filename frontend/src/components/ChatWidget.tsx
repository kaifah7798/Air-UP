// Chat Widget – floating AI assistant
import { useState, useRef, useEffect } from 'react'
import { X, Send, Bot, User, ExternalLink, Loader } from 'lucide-react'
import { chatApi } from '../services/api'
import type { ChatMessage } from '../types'

interface Props {
  city: string
  onClose: () => void
}

const QUICK_QUESTIONS = [
  'Is it safe to go outside today?',
  'What does the AQI mean?',
  'Why is PM2.5 dangerous?',
  'Should I wear a mask?',
  "What will the AQI be tomorrow?",
]

export default function ChatWidget({ city, onClose }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      content: `Hello! I'm the **AIR-UP AI Assistant**, powered by IBM Granite. I can answer questions about air quality in ${city}, health recommendations, and what you can do to stay safe. How can I help you today?`,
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
    const userMsg: ChatMessage = {
      role: 'user', content: text,
      created_at: new Date().toISOString(),
    }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setLoading(true)
    try {
      const response = await chatApi.sendMessage({
        message: text, session_id: sessionId, city,
      })
      const assistantMsg: ChatMessage = {
        role: 'assistant',
        content: response.answer,
        sources: response.sources,
        created_at: response.generated_at,
      }
      setMessages(prev => [...prev, assistantMsg])
    } catch {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again in a moment.',
        created_at: new Date().toISOString(),
      }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed bottom-6 right-6 w-96 max-h-[600px] bg-white rounded-2xl shadow-2xl border border-gray-100 flex flex-col z-50 animate-fade-in">
      {/* Header */}
      <div className="flex items-center gap-3 px-4 py-3 bg-gradient-to-r from-blue-600 to-teal-600 rounded-t-2xl">
        <div className="w-8 h-8 bg-white bg-opacity-20 rounded-lg flex items-center justify-center">
          <Bot size={16} className="text-white" />
        </div>
        <div className="flex-1">
          <div className="text-sm font-semibold text-white">AIR-UP AI Assistant</div>
          <div className="text-xs text-blue-100">Powered by IBM Granite</div>
        </div>
        <button onClick={onClose} className="text-white hover:text-blue-100 transition-colors">
          <X size={18} />
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 min-h-0 max-h-80">
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-2 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role === 'assistant' && (
              <div className="w-6 h-6 bg-blue-100 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
                <Bot size={12} className="text-blue-600" />
              </div>
            )}
            <div className="max-w-[80%]">
              <div className={msg.role === 'user' ? 'chat-user' : 'chat-assistant'}>
                {msg.content}
              </div>
              {msg.role === 'assistant' && msg.sources && msg.sources.length > 0 && (
                <div className="mt-1 space-y-0.5">
                  {msg.sources.slice(0, 2).map((s, j) => (
                    <div key={j} className="text-xs text-gray-400 flex items-center gap-1">
                      <ExternalLink size={10} />
                      {s.url ? (
                        <a href={s.url} target="_blank" rel="noopener noreferrer" className="hover:text-blue-600 underline truncate max-w-xs">
                          {s.source_name}
                        </a>
                      ) : s.source_name}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex gap-2 justify-start">
            <div className="w-6 h-6 bg-blue-100 rounded-full flex items-center justify-center">
              <Bot size={12} className="text-blue-600" />
            </div>
            <div className="chat-assistant flex items-center gap-1.5">
              <Loader size={12} className="animate-spin" />
              <span className="text-gray-400 text-xs">Thinking...</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Quick questions */}
      <div className="px-3 py-2 border-t border-gray-50">
        <div className="flex gap-1.5 overflow-x-auto pb-1 no-scrollbar">
          {QUICK_QUESTIONS.map((q, i) => (
            <button
              key={i}
              onClick={() => sendMessage(q)}
              className="text-xs bg-blue-50 hover:bg-blue-100 text-blue-700 px-2.5 py-1 rounded-full whitespace-nowrap transition-colors flex-shrink-0"
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {/* Input */}
      <div className="px-3 pb-3 pt-1">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && sendMessage(input)}
            placeholder="Ask about air quality..."
            className="input text-sm py-2 flex-1"
            disabled={loading}
          />
          <button
            onClick={() => sendMessage(input)}
            disabled={!input.trim() || loading}
            className="btn-primary py-2 px-3"
          >
            <Send size={15} />
          </button>
        </div>
        <div className="text-xs text-gray-400 mt-1 text-center">
          Not medical advice · Consult a doctor for health decisions
        </div>
      </div>
    </div>
  )
}

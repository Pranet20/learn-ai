"use client";
import { useState, useRef, useEffect } from "react";
import api from "@/lib/api";

interface Message {
  role: "user" | "assistant";
  content: string;
}

export default function AIChatbot() {
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    { 
      role: "assistant", 
      content: "Hi! I am your LearnAI Tutor (powered by advanced models). I can help you navigate this platform, build your timetable, or solve complex problems in Physics, Math, and Coding. How can I assist you today?" 
    }
  ]);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const [failure, setFailure] = useState("");
  const pending = useRef<AbortController | null>(null);
  const launcher = useRef<HTMLButtonElement>(null);
  useEffect(() => () => pending.current?.abort(), []);

  // Auto-scroll to the newest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }, [messages, isLoading]);

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!input.trim() || pending.current) return;
    const controller = new AbortController();
    pending.current = controller;
    setFailure("");

    const userText = input.trim();
    setInput("");
    setMessages(prev => prev[prev.length - 1]?.role === "user" && prev[prev.length - 1]?.content === userText
      ? prev : [...prev, { role: "user", content: userText }]);
    setIsLoading(true);

    try {
      // Sending the prompt to your backend API
      const res = await api.post("/ai/chat", { prompt: userText }, {
        signal: controller.signal, timeout: 35000
      });
      if (res.data.available === false) {
        setInput(userText);
        setFailure("The tutor is offline. Your question is ready to retry.");
        return;
      }
      
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.data.response || res.data.reply || "I processed that, but returned no text." }
      ]);
    } catch {
      if (!controller.signal.aborted) {
        setInput(userText);
        setFailure("No answer received. Check your connection and send again.");
      }
    } finally {
      pending.current = null;
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed bottom-3 right-3 sm:bottom-6 sm:right-6 z-50 flex flex-col items-end">
      {/* CHAT WINDOW */}
      {isOpen && (
        <div id="learn-tutor" role="region" aria-label="LearnAI Tutor"
          onKeyDown={event => {
            if (event.key === "Escape") { setIsOpen(false); launcher.current?.focus(); }
          }}
          className="bg-white w-[min(400px,calc(100vw-1.5rem))] h-[min(600px,calc(100dvh-7rem))] rounded-2xl shadow-2xl border border-gray-200 mb-4 flex flex-col overflow-hidden animate-in slide-in-from-bottom-5">
          {/* Header */}
          <div className="bg-gradient-to-r from-blue-600 to-indigo-600 p-4 text-white flex justify-between items-center shadow-md z-10">
            <div className="flex items-center gap-2">
              <span className="text-2xl">🤖</span>
              <div>
                <h3 className="font-bold text-lg leading-tight">LearnAI Tutor</h3>
                <p className="text-xs text-blue-100">Ask a study question</p>
              </div>
            </div>
            <button 
              aria-label="Close tutor" onClick={() => { setIsOpen(false); launcher.current?.focus(); }}
              className="hover:bg-white/20 p-2 rounded-lg transition-colors"
            >
              ✕
            </button>
          </div>

          {/* Messages Area */}
          <div role="log" aria-live="polite" className="flex-1 overflow-y-auto break-words p-4 bg-gray-50 flex flex-col gap-4">
            {messages.map((msg, idx) => (
              <div key={idx} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                <div 
                  className={`max-w-[85%] p-3 rounded-2xl text-sm shadow-sm ${
                    msg.role === "user" 
                      ? "bg-blue-600 text-white rounded-br-none" 
                      : "bg-white border border-gray-200 text-gray-800 rounded-bl-none"
                  }`}
                >
                  {msg.content}
                </div>
              </div>
            ))}
            
            {/* Loading Animation */}
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-white border border-gray-200 p-4 rounded-2xl rounded-bl-none shadow-sm flex gap-1.5 items-center">
                  <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce"></div>
                  <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: "0.15s" }}></div>
                  <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: "0.3s" }}></div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {failure && <p role="alert" className="px-4 py-2 text-xs bg-amber-50 text-amber-900">{failure}</p>}
          {/* Input Area */}
          <form onSubmit={handleSend} className="p-3 bg-white border-t border-gray-200 flex gap-2">
            <input
              type="text" maxLength={4000} aria-label="Study question"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask me anything..."
              disabled={isLoading}
              className="min-w-0 flex-1 bg-gray-100 border-transparent focus:bg-white focus:border-blue-500 focus:ring-2 focus:ring-blue-200 rounded-xl px-4 py-3 text-sm transition-all outline-none"
            />
            <button
              type="submit" aria-label="Send question"
              disabled={!input.trim() || isLoading}
              className="bg-blue-600 text-white px-4 rounded-xl font-bold hover:bg-blue-700 disabled:bg-gray-300 disabled:text-gray-500 transition-colors shadow-sm"
            >
              ↑
            </button>
          </form>
        </div>
      )}

      {/* FLOATING TOGGLE BUTTON */}
      <button
        ref={launcher} aria-label="Toggle tutor" aria-expanded={isOpen} aria-controls="learn-tutor"
        onClick={() => setIsOpen(!isOpen)}
        className={`w-16 h-16 rounded-full shadow-2xl flex items-center justify-center text-3xl transition-transform hover:scale-110 ${
          isOpen ? "bg-gray-800 text-white" : "bg-blue-600 text-white hover:bg-blue-700"
        }`}
      >
        {isOpen ? "✕" : "🤖"}
      </button>
    </div>
  );
}
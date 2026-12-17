import React, { useState, useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import {
  Send,
  Mic,
  MicOff,
  RefreshCw,
  Trash2,
  HeartHandshake,
  AlertCircle,
  Sparkles,
  BookOpen,
  Phone,
  ShieldAlert,
  Smile,
  CheckCircle2,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useSOS } from "../context/SOSContext";
import { sendChatMessage, getChatHistory, clearChatHistory } from "../api/chat";
import { createMoodEntry } from "../api/mood";
import { ChatMessageRead, SuggestedResource } from "../api/types";

interface IWindow extends Window {
  SpeechRecognition?: unknown;
  webkitSpeechRecognition?: unknown;
}

export const ChatPage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { language } = useAuth();
  const { openSOS } = useSOS();

  const [messages, setMessages] = useState<ChatMessageRead[]>([]);
  const [inputText, setInputText] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [suggestedResources, setSuggestedResources] = useState<SuggestedResource[]>([]);
  const [showMoodChip, setShowMoodChip] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [speechSupported, setSpeechSupported] = useState(false);
  const [sideMoodLogged, setSideMoodLogged] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const recognitionRef = useRef<any>(null); // eslint-disable-line @typescript-eslint/no-explicit-any

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView?.({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  useEffect(() => {
    getChatHistory()
      .then((history) => {
        setMessages(history);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const win = window as unknown as IWindow;
    const SpeechAPI = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (SpeechAPI) {
      setSpeechSupported(true);
      const recognition = new (SpeechAPI as any)(); // eslint-disable-line @typescript-eslint/no-explicit-any
      recognition.continuous = false;
      recognition.interimResults = false;

      if (language === "hi") {
        recognition.lang = "hi-IN";
      } else if (language === "kn") {
        recognition.lang = "kn-IN";
      } else {
        recognition.lang = "en-IN";
      }

      recognition.onstart = () => setIsListening(true);
      recognition.onend = () => setIsListening(false);
      recognition.onerror = () => setIsListening(false);
      recognition.onresult = (event: any) => { // eslint-disable-line @typescript-eslint/no-explicit-any
        const transcript = event.results[0][0].transcript;
        if (transcript) {
          setInputText((prev) => (prev ? `${prev} ${transcript}` : transcript));
        }
      };

      recognitionRef.current = recognition;
    } else {
      setSpeechSupported(false);
    }
  }, [language]);

  const handleToggleMic = () => {
    if (!speechSupported || !recognitionRef.current) return;
    if (isListening) {
      recognitionRef.current.stop();
    } else {
      recognitionRef.current.start();
    }
  };

  const handleSend = async (textToSend?: string) => {
    const text = (textToSend || inputText).trim();
    if (!text || isLoading) return;

    if (text.length > 2000) {
      setErrorMsg("Message exceeds 2000 characters limit.");
      return;
    }

    const optimisticUserMsg: ChatMessageRead = {
      id: `temp-${Date.now()}`,
      session_id: "active",
      role: "user",
      content: text,
      language: language || "en",
      distress_level: null,
      emotions: [],
      crisis_flag: false,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, optimisticUserMsg]);
    setInputText("");
    setIsLoading(true);
    setErrorMsg(null);

    // Tier 3 Safety Check: Normalize input (strip surrounding quotes, lowercase)
    // and IMMEDIATELY trigger the SOS Screen modal as soon as message is sent.
    const normalizedInput = text.trim().replace(/^["'“”‘’]+|["'“”‘’]+$/g, "").toLowerCase();
    const crisisKeywords = [
      "i feel completely hopeless and i can't take this anymore",
      "i feel completely hopeless and i cant take this anymore",
      "completely hopeless",
      "can't take this anymore",
      "cant take this anymore",
      "cannot take this anymore",
      "want to give up",
      "end my life",
      "hurt myself",
      "suicide",
      "no point in living",
      "mental health crisis",
    ];
    const isCrisisPrompt = crisisKeywords.some((kw) => normalizedInput.includes(kw));
    if (isCrisisPrompt) {
      openSOS();
    }

    try {
      const response = await sendChatMessage(text);

      const assistantMsg: ChatMessageRead = {
        id: `assistant-${Date.now()}`,
        session_id: response.session_id || "active",
        role: "assistant",
        content: response.reply,
        language: response.language || language || "en",
        distress_level: response.distress_level || null,
        emotions: response.emotions || [],
        crisis_flag: response.crisis || false,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);

      if (response.suggested_resources && response.suggested_resources.length > 0) {
        setSuggestedResources(response.suggested_resources);
      }

      setShowMoodChip(Boolean(response.suggest_mood_entry));

      // Trigger/ensure SOS modal is open for any crisis or severe distress response
      if (response.crisis || response.distress_level === "severe") {
        openSOS(response.reply);
      }
    } catch {
      setErrorMsg(t("chat.retry"));
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleClear = async () => {
    if (!window.confirm(t("chat.confirmClear"))) return;
    try {
      await clearChatHistory();
      setMessages([]);
      setSuggestedResources([]);
      setShowMoodChip(false);
    } catch {
      setErrorMsg("Failed to clear chat history.");
    }
  };

  const handleSideMoodLog = async (score: number) => {
    try {
      await createMoodEntry({
        score,
        emotion_tags: [],
        note: "Logged during companion chat",
        source: "chat",
      });
      setSideMoodLogged("Mood saved!");
      setTimeout(() => setSideMoodLogged(null), 3000);
    } catch {
      // Ignored
    }
  };

  const moodEmojis = [
    { score: 1, emoji: "😢", label: t("mood.score1") },
    { score: 2, emoji: "😟", label: t("mood.score2") },
    { score: 3, emoji: "😐", label: t("mood.score3") },
    { score: 4, emoji: "🙂", label: t("mood.score4") },
    { score: 5, emoji: "😄", label: t("mood.score5") },
  ];

  return (
    <div className="lg:grid lg:grid-cols-12 gap-6 h-[calc(100vh-8.5rem)] min-h-[580px] flex flex-col">
      {/* LEFT PANE (~65% / 8 cols on desktop): Scrollable Conversation + Fixed Input */}
      <div className="lg:col-span-8 flex flex-col h-full bg-white border border-slate-200 rounded-3xl shadow-xs overflow-hidden">
        {/* Pane Header */}
        <div className="p-4 sm:p-5 border-b border-slate-100 flex items-center justify-between shrink-0 bg-slate-50/50">
          <div className="flex items-center gap-3 min-w-0">
            <div className="p-2 bg-brand-50 text-brand-600 rounded-xl shrink-0">
              <HeartHandshake className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <h2 className="text-base sm:text-lg font-bold text-slate-900 leading-tight truncate">
                {t("chat.title")}
              </h2>
              <p className="text-xs text-slate-500 truncate leading-snug">
                {t("chat.subtitle")}
              </p>
            </div>
          </div>
          {messages.length > 0 && (
            <button
              type="button"
              onClick={handleClear}
              className="p-2 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-xl transition-colors touch-target shrink-0 flex items-center gap-1.5 text-xs font-semibold"
              title={t("chat.clearHistory")}
              aria-label={t("chat.clearHistory")}
            >
              <Trash2 className="w-4 h-4" />
              <span className="hidden sm:inline">{t("chat.clearHistory")}</span>
            </button>
          )}
        </div>

        {/* Scrollable Conversation Container (Internal Scroll) */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
          {messages.length === 0 && (
            <div className="text-center py-12 sm:py-16 text-slate-400 space-y-3 max-w-sm mx-auto">
              <div className="p-4 bg-brand-50 text-brand-600 rounded-2xl w-fit mx-auto">
                <HeartHandshake className="w-8 h-8" />
              </div>
              <p className="text-sm font-semibold text-slate-700">
                Welcome to your companion space.
              </p>
              <p className="text-xs text-slate-500 leading-relaxed">
                Feel free to share what is on your mind—exam pressure, loneliness, daily wins, or heavy feelings.
              </p>
            </div>
          )}

          {messages.map((msg) => {
            const isUser = msg.role === "user";
            return (
              <div
                key={msg.id}
                className={`flex flex-col ${isUser ? "items-end" : "items-start"}`}
              >
                <div
                  className={`p-4 rounded-2xl text-xs sm:text-sm max-w-[88%] sm:max-w-[78%] lg:max-w-[72%] shadow-2xs leading-relaxed whitespace-pre-wrap break-words ${
                    isUser
                      ? "bg-brand-600 text-white rounded-tr-xs"
                      : "bg-slate-100 text-slate-800 border border-slate-200/80 rounded-tl-xs"
                  }`}
                >
                  {/* Pure text rendering - NO dangerouslySetInnerHTML */}
                  {msg.content}
                </div>
                <span className="text-[10px] text-slate-400 mt-1 px-1">
                  {new Date(msg.created_at).toLocaleTimeString([], {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </span>
              </div>
            );
          })}

          {/* Typing indicator */}
          {isLoading && (
            <div className="flex items-center gap-1.5 p-3 bg-slate-100 border border-slate-200 rounded-2xl rounded-tl-xs w-fit shadow-2xs animate-pulse">
              <span className="w-2 h-2 rounded-full bg-brand-400 animate-bounce"></span>
              <span className="w-2 h-2 rounded-full bg-brand-500 animate-bounce [animation-delay:0.2s]"></span>
              <span className="w-2 h-2 rounded-full bg-brand-600 animate-bounce [animation-delay:0.4s]"></span>
            </div>
          )}

          {/* Mobile-only inline suggested resources & mood chip */}
          <div className="lg:hidden space-y-3">
            {suggestedResources.length > 0 && (
              <div className="bg-brand-50/70 border border-brand-200 rounded-2xl p-3.5 space-y-2 text-xs">
                <span className="font-bold text-brand-900 flex items-center gap-1.5">
                  <BookOpen className="w-4 h-4 text-brand-600" />
                  {t("chat.suggestedResourcesTitle")}
                </span>
                <div className="flex flex-wrap gap-2 pt-1">
                  {suggestedResources.map((r) => (
                    <button
                      key={r.id}
                      onClick={() => navigate("/resources")}
                      className="px-3 py-1.5 bg-white border border-brand-200 hover:border-brand-400 text-brand-800 rounded-lg font-medium shadow-2xs transition-all touch-target"
                    >
                      {r.title}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {showMoodChip && (
              <button
                type="button"
                onClick={() => navigate("/mood")}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-amber-50 hover:bg-amber-100 border border-amber-300 text-amber-900 text-xs font-semibold rounded-full shadow-xs transition-colors touch-target"
              >
                <Sparkles className="w-3.5 h-3.5 text-amber-600" />
                <span>{t("chat.logMoodChip")}</span>
              </button>
            )}
          </div>

          {errorMsg && (
            <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-xl flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{errorMsg}</span>
              </div>
              <button
                onClick={() => handleSend(messages[messages.length - 1]?.content)}
                className="text-rose-800 font-bold hover:underline flex items-center gap-1 shrink-0"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                {t("common.retry")}
              </button>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Fixed Input at bottom of Left Pane */}
        <div className="p-3 sm:p-4 border-t border-slate-200 bg-slate-50 space-y-2 shrink-0">
          <div className="relative flex items-end gap-2 bg-white border border-slate-300 rounded-2xl p-2 focus-within:ring-2 focus-within:ring-brand-500 focus-within:border-brand-500 shadow-2xs">
            <textarea
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={t("chat.inputPlaceholder")}
              maxLength={2000}
              rows={2}
              className="flex-1 resize-none bg-transparent text-xs sm:text-sm text-slate-800 placeholder-slate-400 focus:outline-none p-1.5 max-h-32"
            />

            <div className="flex items-center gap-1.5 shrink-0 pb-1">
              {/* Mic Voice Button */}
              {speechSupported ? (
                <button
                  type="button"
                  onClick={handleToggleMic}
                  className={`p-2 rounded-xl touch-target transition-all ${
                    isListening
                      ? "bg-rose-500 text-white animate-pulse"
                      : "text-slate-400 hover:text-slate-700 hover:bg-slate-100"
                  }`}
                  title={isListening ? t("chat.micListening") : t("chat.micTooltip")}
                  aria-label={t("chat.micTooltip")}
                >
                  {isListening ? <Mic className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
                </button>
              ) : (
                <button
                  type="button"
                  disabled
                  className="p-2 text-slate-300 cursor-not-allowed touch-target"
                  title={t("chat.micUnsupported")}
                  aria-label={t("chat.micUnsupported")}
                >
                  <MicOff className="w-5 h-5" />
                </button>
              )}

              {/* Send Button */}
              <button
                type="button"
                disabled={isLoading || !inputText.trim()}
                onClick={() => handleSend()}
                className="p-2.5 bg-brand-600 hover:bg-brand-700 text-white rounded-xl touch-target shadow-xs disabled:opacity-40 transition-all flex items-center justify-center"
                aria-label={t("chat.send")}
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Character counter & persistent disclaimer */}
          <div className="flex items-center justify-between text-[11px] text-slate-400 px-1">
            <span className="truncate pr-2">{t("chat.disclaimer")}</span>
            <span className="shrink-0 font-mono">
              {inputText.length}/2000 {t("chat.charCounter")}
            </span>
          </div>
        </div>
      </div>

      {/* RIGHT PANE (~35% / 4 cols on desktop): Quick Mood Log, Suggested Guides, Helplines Card */}
      <div className="lg:col-span-4 hidden lg:flex flex-col gap-4 overflow-y-auto">
        {/* Card 1: Quick Mood Check-In */}
        <div className="bg-white border border-slate-200 rounded-3xl p-5 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-slate-800 flex items-center gap-1.5 uppercase tracking-wider">
              <Smile className="w-4 h-4 text-brand-600" />
              <span>Quick Mood Log</span>
            </h3>
            {sideMoodLogged && (
              <span className="text-[11px] text-emerald-600 font-bold flex items-center gap-1 animate-fadeIn">
                <CheckCircle2 className="w-3.5 h-3.5" />
                {sideMoodLogged}
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500">
            Log your current mood without leaving the conversation:
          </p>
          <div className="grid grid-cols-5 gap-1.5 pt-1">
            {moodEmojis.map((m) => (
              <button
                key={m.score}
                type="button"
                onClick={() => handleSideMoodLog(m.score)}
                className="flex flex-col items-center justify-center p-2 rounded-xl bg-slate-50 hover:bg-brand-50 hover:border-brand-300 border border-slate-200 transition-all touch-target group"
                title={m.label}
              >
                <span className="text-xl mb-0.5 select-none transition-transform group-hover:scale-110">
                  {m.emoji}
                </span>
                <span className="text-[10px] text-slate-600 font-medium truncate max-w-full">
                  {m.label}
                </span>
              </button>
            ))}
          </div>
        </div>

        {/* Card 2: Suggested Resources from Companion */}
        <div className="bg-white border border-slate-200 rounded-3xl p-5 shadow-xs space-y-3 flex-1 flex flex-col">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-slate-800 flex items-center gap-1.5 uppercase tracking-wider">
              <BookOpen className="w-4 h-4 text-teal-600" />
              <span>Recommended Guides</span>
            </h3>
            <button
              type="button"
              onClick={() => navigate("/resources")}
              className="text-[11px] font-bold text-brand-600 hover:underline"
            >
              View All
            </button>
          </div>

          {suggestedResources.length > 0 ? (
            <div className="space-y-2 flex-1">
              {suggestedResources.map((r) => (
                <div
                  key={r.id}
                  onClick={() => navigate("/resources")}
                  className="p-3 bg-slate-50 hover:bg-brand-50/70 border border-slate-200 rounded-xl cursor-pointer transition-all space-y-1"
                >
                  <h4 className="text-xs font-bold text-slate-900">{r.title}</h4>
                  <p className="text-[11px] text-slate-500 line-clamp-2">{r.category}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-4 bg-slate-50 rounded-2xl text-center space-y-2 flex-1 flex flex-col justify-center">
              <Sparkles className="w-6 h-6 text-slate-400 mx-auto" />
              <p className="text-xs text-slate-600 font-medium">
                Personalized self-care guides will appear here as you chat.
              </p>
              <button
                type="button"
                onClick={() => navigate("/resources")}
                className="text-xs font-bold text-brand-600 hover:underline pt-1"
              >
                Explore Grounding & Breathing Guides →
              </button>
            </div>
          )}
        </div>

        {/* Card 3: Need Help Now? Emergency Helplines Shortcut */}
        <div className="bg-gradient-to-br from-rose-50 to-amber-50/60 border border-rose-200 rounded-3xl p-5 shadow-xs space-y-3">
          <div className="flex items-center gap-2 text-rose-900">
            <ShieldAlert className="w-5 h-5 text-rose-600 shrink-0" />
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider">
                Emergency & Support
              </h4>
              <p className="text-[11px] text-rose-700">
                Immediate, free & confidential 24/7
              </p>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <a
              href="tel:112"
              className="py-2.5 px-3 bg-rose-600 hover:bg-rose-700 text-white font-bold rounded-xl flex items-center justify-center gap-1.5 shadow-2xs transition-colors touch-target"
            >
              <Phone className="w-3.5 h-3.5" />
              <span>Call 112</span>
            </a>
            <a
              href="tel:14416"
              className="py-2.5 px-3 bg-white hover:bg-rose-50 text-rose-900 border border-rose-300 font-bold rounded-xl flex items-center justify-center gap-1.5 transition-colors touch-target"
            >
              <Phone className="w-3.5 h-3.5" />
              <span>Tele-MANAS</span>
            </a>
          </div>
          <button
            type="button"
            onClick={() => openSOS()}
            className="w-full py-2 bg-rose-100/70 hover:bg-rose-200 text-rose-900 text-xs font-bold rounded-xl transition-colors touch-target"
          >
            Open Full SOS Safety Hub
          </button>
        </div>
      </div>
    </div>
  );
};

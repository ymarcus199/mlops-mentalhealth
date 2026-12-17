import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import {
  MessageSquareHeart,
  Wind,
  Sparkles,
  CheckCircle2,
  ChevronRight,
  Clock,
  TrendingUp,
  ClipboardCheck,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { createMoodEntry, getMoodEntries } from "../api/mood";
import { MoodRead } from "../api/types";
import { BreathingExercise } from "../components/BreathingExercise";

export const HomePage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user, isGuest } = useAuth();

  const [recentMood, setRecentMood] = useState<MoodRead | null>(null);
  const [quickLogMessage, setQuickLogMessage] = useState<string | null>(null);
  const [isLogging, setIsLogging] = useState(false);
  const [showBreathingModal, setShowBreathingModal] = useState(false);

  useEffect(() => {
    getMoodEntries()
      .then((entries) => {
        if (entries.length > 0) {
          setRecentMood(entries[0]);
        }
      })
      .catch(() => {});
  }, []);

  const moodEmojis = [
    { score: 1, emoji: "😢", label: t("mood.score1") },
    { score: 2, emoji: "😟", label: t("mood.score2") },
    { score: 3, emoji: "😐", label: t("mood.score3") },
    { score: 4, emoji: "🙂", label: t("mood.score4") },
    { score: 5, emoji: "😄", label: t("mood.score5") },
  ];

  const handleQuickMoodLog = async (score: number) => {
    setIsLogging(true);
    setQuickLogMessage(null);
    try {
      const created = await createMoodEntry({
        score,
        emotion_tags: [],
        note: null,
        source: "manual",
      });
      setRecentMood(created);
      setQuickLogMessage(t("home.quickLogSuccess"));
      setTimeout(() => setQuickLogMessage(null), 4000);
    } catch {
      setQuickLogMessage("Failed to record mood. Please try again.");
    } finally {
      setIsLogging(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* 1. Full-width Greeting Banner */}
      <div className="bg-gradient-to-r from-brand-600 via-brand-500 to-teal-500 rounded-3xl p-6 sm:p-8 text-white shadow-md relative overflow-hidden">
        <div className="relative z-10 space-y-1.5 max-w-2xl">
          <span className="text-xs font-semibold text-brand-100 uppercase tracking-wider block">
            {isGuest ? t("common.anonymous") : user?.email || "Student"}
          </span>
          <h2 className="text-2xl sm:text-3xl lg:text-4xl font-extrabold tracking-tight">
            {isGuest ? t("home.greetingGuest") : t("home.greetingUser")}
          </h2>
          <p className="text-sm sm:text-base text-brand-50 pt-1 leading-relaxed">
            {t("home.howAreYou")}
          </p>
        </div>
        <div className="absolute right-0 bottom-0 opacity-15 translate-x-4 translate-y-4 pointer-events-none">
          <Sparkles className="w-48 h-48 lg:w-60 lg:h-60" />
        </div>
      </div>

      {/* 2. Three-Column Dashboard Grid on Desktop */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch">
        {/* Mood Quick-Log Card (Spans 2 columns on desktop) */}
        <div className="lg:col-span-2 bg-white rounded-3xl border border-slate-200 p-6 shadow-xs flex flex-col justify-between space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900">
                {t("home.howAreYou")}
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">
                One-tap instant check-in. Builds your private mood trend.
              </p>
            </div>
            <span className="text-[11px] font-semibold text-brand-700 bg-brand-50 border border-brand-200/60 px-2.5 py-1 rounded-full hidden sm:inline-block">
              One-Tap Logging
            </span>
          </div>

          <div className="grid grid-cols-5 gap-2 sm:gap-3 pt-1">
            {moodEmojis.map((m) => (
              <button
                key={m.score}
                type="button"
                disabled={isLogging}
                onClick={() => handleQuickMoodLog(m.score)}
                className="flex flex-col items-center justify-center p-3 sm:p-4 rounded-2xl bg-slate-50 hover:bg-brand-50 hover:border-brand-300 border border-slate-200 transition-all touch-target transform hover:scale-105 active:scale-95 disabled:opacity-50 group"
                title={m.label}
              >
                <span className="text-2xl sm:text-3xl lg:text-4xl mb-1.5 select-none transition-transform group-hover:scale-110">
                  {m.emoji}
                </span>
                <span className="text-[11px] sm:text-xs font-semibold text-slate-700 group-hover:text-brand-700 truncate max-w-full text-center">
                  {m.label}
                </span>
              </button>
            ))}
          </div>

          {quickLogMessage ? (
            <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl flex items-center gap-2 animate-fadeIn font-medium">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>{quickLogMessage}</span>
            </div>
          ) : (
            <div className="text-[11px] text-slate-400 flex items-center gap-1.5">
              <span>💡</span>
              <span>Express yourself freely. All emotions are welcome here.</span>
            </div>
          )}
        </div>

        {/* Last Check-in & Mini Trend (Spans 1 column on desktop) */}
        <div className="lg:col-span-1 bg-white rounded-3xl border border-slate-200 p-6 shadow-xs flex flex-col justify-between space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
              <Clock className="w-4 h-4 text-brand-600" />
              <span>{t("home.lastCheckIn")}</span>
            </h3>
            <button
              type="button"
              onClick={() => navigate("/mood")}
              className="text-xs text-brand-600 font-bold hover:underline"
            >
              Full History
            </button>
          </div>

          <div className="bg-slate-50 border border-slate-100 rounded-2xl p-4 space-y-2">
            {recentMood ? (
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-3xl">
                    {moodEmojis.find((e) => e.score === recentMood.score)?.emoji || "🙂"}
                  </span>
                  <span className="text-xs font-bold px-2.5 py-1 bg-white border border-slate-200 rounded-lg text-slate-700 shadow-2xs">
                    Score: {recentMood.score}/5
                  </span>
                </div>
                <p className="text-xs text-slate-500">
                  Recorded on{" "}
                  <span className="font-semibold text-slate-700">
                    {new Date(recentMood.created_at).toLocaleDateString(undefined, {
                      month: "short",
                      day: "numeric",
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </span>
                </p>
              </div>
            ) : (
              <p className="text-xs text-slate-500 py-3 text-center">
                {t("home.noRecentCheckIn")}
              </p>
            )}
          </div>

          <button
            type="button"
            onClick={() => navigate("/mood")}
            className="w-full py-2.5 px-3 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-bold rounded-xl touch-target transition-colors flex items-center justify-center gap-2"
          >
            <TrendingUp className="w-4 h-4 text-brand-600" />
            <span>View 7-Day & 30-Day Trends</span>
          </button>
        </div>
      </div>

      {/* 3. Four Cards in a Row: Gentle Thought, Chat, Breathing, Screener */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Card 1: Today's Gentle Thought */}
        <div className="bg-gradient-to-br from-amber-50 to-orange-50/70 border border-amber-200 rounded-2xl p-5 space-y-2 shadow-xs flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-1.5 text-amber-800">
              <Sparkles className="w-4 h-4 text-amber-600 shrink-0" />
              <h4 className="font-bold text-xs uppercase tracking-wider">
                {t("home.todaysSuggestion")}
              </h4>
            </div>
            <p className="text-xs sm:text-sm text-amber-950 leading-relaxed font-medium mt-2">
              {t("home.suggestionBody")}
            </p>
          </div>
          <span className="text-[10px] text-amber-700 font-semibold block pt-2">
            🌱 Daily reminder
          </span>
        </div>

        {/* Card 2: Chat Shortcut */}
        <button
          type="button"
          onClick={() => navigate("/chat")}
          className="p-5 bg-white hover:bg-slate-50 border border-slate-200 rounded-2xl shadow-xs transition-all text-left flex flex-col justify-between group touch-target hover:border-brand-300"
        >
          <div>
            <div className="p-2.5 bg-brand-50 text-brand-600 rounded-xl w-fit group-hover:bg-brand-600 group-hover:text-white transition-colors">
              <MessageSquareHeart className="w-5 h-5" />
            </div>
            <h4 className="font-bold text-slate-900 text-sm mt-3">
              {t("home.talkToCompanion")}
            </h4>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              {t("home.talkDesc")}
            </p>
          </div>
          <div className="flex items-center justify-between text-xs font-semibold text-brand-600 pt-3 mt-2 border-t border-slate-100">
            <span>Start Conversation</span>
            <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
          </div>
        </button>

        {/* Card 3: Box Breathing Shortcut */}
        <button
          type="button"
          onClick={() => setShowBreathingModal(true)}
          className="p-5 bg-white hover:bg-slate-50 border border-slate-200 rounded-2xl shadow-xs transition-all text-left flex flex-col justify-between group touch-target hover:border-teal-300"
        >
          <div>
            <div className="p-2.5 bg-teal-50 text-teal-600 rounded-xl w-fit group-hover:bg-teal-600 group-hover:text-white transition-colors">
              <Wind className="w-5 h-5" />
            </div>
            <h4 className="font-bold text-slate-900 text-sm mt-3">
              {t("home.breathingExercise")}
            </h4>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              {t("home.breathingDesc")}
            </p>
          </div>
          <div className="flex items-center justify-between text-xs font-semibold text-teal-600 pt-3 mt-2 border-t border-slate-100">
            <span>Begin Exercise</span>
            <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
          </div>
        </button>

        {/* Card 4: Clinical Screener Shortcut */}
        <button
          type="button"
          onClick={() => navigate("/screening/phq9")}
          className="p-5 bg-white hover:bg-slate-50 border border-slate-200 rounded-2xl shadow-xs transition-all text-left flex flex-col justify-between group touch-target hover:border-blue-300"
        >
          <div>
            <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl w-fit group-hover:bg-blue-600 group-hover:text-white transition-colors">
              <ClipboardCheck className="w-5 h-5" />
            </div>
            <h4 className="font-bold text-slate-900 text-sm mt-3">
              {t("home.quickPHQ")}
            </h4>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              {t("home.quickPHQDesc")}
            </p>
          </div>
          <div className="flex items-center justify-between text-xs font-semibold text-blue-600 pt-3 mt-2 border-t border-slate-100">
            <span>Take Screener</span>
            <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
          </div>
        </button>
      </div>

      {/* Interactive Breathing Modal if opened from home */}
      {showBreathingModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="max-w-md w-full">
            <BreathingExercise onClose={() => setShowBreathingModal(false)} />
          </div>
        </div>
      )}
    </div>
  );
};

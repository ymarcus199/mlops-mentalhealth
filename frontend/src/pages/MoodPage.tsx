import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import {
  Smile,
  TrendingUp,
  TrendingDown,
  Minus,
  Flame,
  HeartHandshake,
  Trash2,
  Calendar,
  Sparkles,
  Apple,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { createMoodEntry, getMoodEntries, getMoodSummary, deleteMoodEntry } from "../api/mood";
import { MoodRead, MoodSummary } from "../api/types";

export const MoodPage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();

  const [moods, setMoods] = useState<MoodRead[]>([]);
  const [summary, setSummary] = useState<MoodSummary | null>(null);

  // New entry form state
  const [selectedScore, setSelectedScore] = useState<number>(3);
  const [selectedTags, setSelectedTags] = useState<string[]>([]);
  const [note, setNote] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [chartRange, setChartRange] = useState<7 | 30>(7);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const availableTags = [
    "Calm",
    "Anxious",
    "Stressed",
    "Hopeful",
    "Sad",
    "Energetic",
    "Overwhelmed",
    "Grateful",
    "Exhausted",
    "Focused",
    "Lonely",
    "Content",
  ];

  const moodLevels = [
    { score: 1, label: t("mood.score1"), emoji: "😢", color: "text-rose-600 bg-rose-50 border-rose-200" },
    { score: 2, label: t("mood.score2"), emoji: "😟", color: "text-orange-600 bg-orange-50 border-orange-200" },
    { score: 3, label: t("mood.score3"), emoji: "😐", color: "text-amber-600 bg-amber-50 border-amber-200" },
    { score: 4, label: t("mood.score4"), emoji: "🙂", color: "text-emerald-600 bg-emerald-50 border-emerald-200" },
    { score: 5, label: t("mood.score5"), emoji: "😄", color: "text-teal-600 bg-teal-50 border-teal-200" },
  ];

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [entries, sum] = await Promise.all([
        getMoodEntries(),
        getMoodSummary().catch(() => null),
      ]);
      setMoods(entries);
      setSummary(sum);
    } catch {
      // Ignored
    }
  };

  const handleToggleTag = (tag: string) => {
    setSelectedTags((prev) =>
      prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setStatusMessage(null);
    try {
      const created = await createMoodEntry({
        score: selectedScore,
        emotion_tags: selectedTags,
        note: note.trim() || null,
        source: "manual",
      });
      setMoods((prev) => [created, ...prev]);
      setNote("");
      setSelectedTags([]);
      setStatusMessage(t("mood.savedSuccess"));
      // Refresh summary
      getMoodSummary().then(setSummary).catch(() => {});
      setTimeout(() => setStatusMessage(null), 3000);
    } catch {
      setStatusMessage("Failed to record mood entry.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm("Are you sure you want to delete this mood log?")) return;
    try {
      await deleteMoodEntry(id);
      setMoods((prev) => prev.filter((m) => m.id !== id));
      getMoodSummary().then(setSummary).catch(() => {});
    } catch {
      alert("Failed to delete entry.");
    }
  };

  // Prepare chart data (chronological)
  const chartData = [...moods]
    .slice(0, chartRange)
    .reverse()
    .map((m) => ({
      date: new Date(m.created_at).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
      }),
      score: m.score,
    }));

  // Detect 3+ consecutive low moods (<= 2)
  const isConsecutiveLowMood =
    moods.length >= 3 && moods.slice(0, 3).every((m) => m.score <= 2);

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <Smile className="w-5 h-5 text-brand-600" />
            {t("mood.title")}
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">{t("mood.subtitle")}</p>
        </div>

        <button
          type="button"
          onClick={() => navigate("/nutrition")}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 rounded-2xl text-xs font-bold touch-target transition-colors shrink-0"
        >
          <Apple className="w-4 h-4 text-emerald-600" />
          <span>{t("nutrition.openTracker")}</span>
        </button>
      </div>

      {/* 1. Summary Insight Cards Across the Top in a Row */}
      {summary && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-xs text-center space-y-1">
            <span className="text-xs font-semibold text-slate-500 block">
              {t("mood.summaryAverage")}
            </span>
            <div className="text-2xl font-extrabold text-brand-600">
              {summary.weekly_average ? summary.weekly_average.toFixed(1) : "--"}/5
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-xs text-center space-y-1">
            <span className="text-xs font-semibold text-slate-500 block">
              {t("mood.summaryTrend")}
            </span>
            <div className="flex items-center justify-center gap-1.5 text-base font-bold">
              {summary.trend === "up" ? (
                <>
                  <TrendingUp className="w-5 h-5 text-emerald-600" />
                  <span className="text-emerald-700">{t("mood.trendUp")}</span>
                </>
              ) : summary.trend === "down" ? (
                <>
                  <TrendingDown className="w-5 h-5 text-rose-600" />
                  <span className="text-rose-700">{t("mood.trendDown")}</span>
                </>
              ) : (
                <>
                  <Minus className="w-5 h-5 text-slate-400" />
                  <span className="text-slate-600">{t("mood.trendStable")}</span>
                </>
              )}
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-xs text-center space-y-1">
            <span className="text-xs font-semibold text-slate-500 block">
              {t("mood.streak")}
            </span>
            <div className="flex items-center justify-center gap-1 text-2xl font-extrabold text-amber-600">
              <Flame className="w-5 h-5 fill-amber-500 text-amber-500" />
              <span>{summary.current_streak}</span>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-xs text-center space-y-1">
            <span className="text-xs font-semibold text-slate-500 block">
              {t("mood.bestDay")}
            </span>
            <div className="text-sm font-bold text-slate-800 pt-1">
              {summary.best_day || "Keep tracking!"}
            </div>
          </div>
        </div>
      )}

      {/* Gentle Check-In Alert if low for 3+ entries */}
      {isConsecutiveLowMood && (
        <div className="bg-rose-50 border-2 border-rose-200 rounded-2xl p-4 sm:p-5 shadow-xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 animate-fadeIn">
          <div className="flex items-start gap-3">
            <HeartHandshake className="w-6 h-6 text-rose-600 shrink-0 mt-0.5" />
            <div>
              <h4 className="font-bold text-rose-950 text-sm">
                {t("mood.lowMoodAlertTitle")}
              </h4>
              <p className="text-xs sm:text-sm text-rose-800 mt-1 leading-relaxed">
                {t("mood.lowMoodAlertMessage")}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => navigate("/resources")}
            className="px-5 py-2.5 bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold rounded-xl shrink-0 touch-target shadow-xs"
          >
            Explore Self-Care Guides
          </button>
        </div>
      )}

      {/* 2. Middle Row on Desktop: Chart Area beside Log Form & Calendar */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column (7 cols): Responsive Line Chart & Monthly Overview */}
        <div className="lg:col-span-7 space-y-6">
          {/* Chart Card */}
          <div className="bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm sm:text-base font-bold text-slate-900">
                  {t("mood.chartHeading")}
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Visual representation of your emotional shifts
                </p>
              </div>

              {/* Range Toggle Buttons */}
              <div className="flex items-center bg-slate-100 p-1 rounded-xl text-xs font-semibold border border-slate-200">
                <button
                  type="button"
                  onClick={() => setChartRange(7)}
                  className={`px-3 py-1.5 rounded-lg transition-all touch-target ${
                    chartRange === 7
                      ? "bg-white text-brand-700 shadow-xs font-bold"
                      : "text-slate-500 hover:text-slate-900"
                  }`}
                >
                  {t("mood.chart7")}
                </button>
                <button
                  type="button"
                  onClick={() => setChartRange(30)}
                  className={`px-3 py-1.5 rounded-lg transition-all touch-target ${
                    chartRange === 30
                      ? "bg-white text-brand-700 shadow-xs font-bold"
                      : "text-slate-500 hover:text-slate-900"
                  }`}
                >
                  {t("mood.chart30")}
                </button>
              </div>
            </div>

            {chartData.length > 1 ? (
              <div className="w-full h-64 sm:h-72 pt-2">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={chartData}
                    margin={{ top: 10, right: 15, left: -20, bottom: 0 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis
                      dataKey="date"
                      tick={{ fontSize: 11, fill: "#64748b" }}
                      axisLine={{ stroke: "#e2e8f0" }}
                    />
                    <YAxis
                      domain={[1, 5]}
                      ticks={[1, 2, 3, 4, 5]}
                      tick={{ fontSize: 11, fill: "#64748b" }}
                      axisLine={{ stroke: "#e2e8f0" }}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#ffffff",
                        borderRadius: "14px",
                        border: "1px solid #e2e8f0",
                        boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)",
                        fontSize: "12px",
                      }}
                    />
                    <Line
                      type="monotone"
                      dataKey="score"
                      stroke="#0284c7"
                      strokeWidth={3}
                      dot={{ r: 4, fill: "#0284c7", strokeWidth: 2, stroke: "#ffffff" }}
                      activeDot={{ r: 7 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="h-48 flex flex-col items-center justify-center text-xs text-slate-400 space-y-1">
                <Sparkles className="w-6 h-6 text-slate-300" />
                <p>Log at least 2 entries to see your emotional trajectory chart.</p>
              </div>
            )}
          </div>

          {/* Calendar Heatmap Preview Card */}
          <div className="bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-xs space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <Calendar className="w-4 h-4 text-brand-600" />
                <span>{t("mood.calendarTitle")}</span>
              </h3>
              <span className="text-xs text-slate-400 font-mono">
                {moods.length} Total Logs
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Each check-in helps identify patterns between academic stress, sleep, and emotional wellbeing.
            </p>
            <div className="flex flex-wrap gap-2 pt-1">
              {moods.slice(0, 14).map((m, idx) => {
                const matched = moodLevels.find((lvl) => lvl.score === m.score);
                return (
                  <div
                    key={idx}
                    className="p-2.5 rounded-xl border border-slate-200 bg-slate-50 text-center min-w-[54px] shadow-2xs"
                    title={`Score ${m.score}/5 on ${new Date(m.created_at).toLocaleDateString()}`}
                  >
                    <div className="text-base">{matched?.emoji || "😐"}</div>
                    <div className="text-[10px] text-slate-400 font-mono mt-0.5">
                      {new Date(m.created_at).toLocaleDateString(undefined, {
                        month: "numeric",
                        day: "numeric",
                      })}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Right Column (5 cols): Manual Mood Logging Form */}
        <div className="lg:col-span-5 bg-white border border-slate-200 rounded-3xl p-6 shadow-xs space-y-5">
          <div className="flex items-center justify-between pb-2 border-b border-slate-100">
            <h3 className="text-sm font-bold text-slate-900">
              {t("mood.logMoodHeading")}
            </h3>
            <span className="text-[11px] text-slate-400 font-medium">Private Record</span>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* 1-5 Rating Selectors */}
            <div className="grid grid-cols-5 gap-2">
              {moodLevels.map((lvl) => {
                const isSelected = selectedScore === lvl.score;
                return (
                  <button
                    key={lvl.score}
                    type="button"
                    onClick={() => setSelectedScore(lvl.score)}
                    className={`flex flex-col items-center justify-center p-2.5 sm:p-3 rounded-2xl border transition-all touch-target group ${
                      isSelected
                        ? "ring-2 ring-brand-500 bg-brand-50/70 border-brand-400 scale-105 shadow-2xs"
                        : "border-slate-200 bg-slate-50 hover:bg-slate-100"
                    }`}
                  >
                    <span className="text-2xl sm:text-3xl mb-1 select-none group-hover:scale-110 transition-transform">
                      {lvl.emoji}
                    </span>
                    <span className="text-[11px] font-bold text-slate-800">{lvl.score}</span>
                    <span className="text-[9px] text-slate-500 truncate max-w-full font-medium">
                      {lvl.label}
                    </span>
                  </button>
                );
              })}
            </div>

            {/* Emotion Tags */}
            <div className="space-y-2 pt-1">
              <label className="text-xs font-semibold text-slate-700 block">
                {t("mood.selectEmotions")}
              </label>
              <div className="flex flex-wrap gap-1.5">
                {availableTags.map((tag) => {
                  const isSelected = selectedTags.includes(tag);
                  return (
                    <button
                      key={tag}
                      type="button"
                      onClick={() => handleToggleTag(tag)}
                      className={`px-3 py-1.5 text-xs rounded-xl font-medium transition-all touch-target ${
                        isSelected
                          ? "bg-brand-600 text-white shadow-2xs font-semibold"
                          : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                      }`}
                    >
                      {tag}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Optional Private Note */}
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700 block">
                {t("mood.optionalNote")}
              </label>
              <input
                type="text"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder={t("mood.notePlaceholder")}
                maxLength={2000}
                className="w-full px-4 py-2.5 text-xs border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 placeholder-slate-400"
              />
            </div>

            {statusMessage && (
              <p className="text-xs text-emerald-700 font-semibold">{statusMessage}</p>
            )}

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full py-3 px-4 bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs rounded-xl touch-target shadow-xs transition-colors disabled:opacity-50"
            >
              {isSubmitting ? t("common.loading") : t("mood.saveButton")}
            </button>
          </form>
        </div>
      </div>

      {/* 3. Full History List Below in Full Width */}
      <div className="space-y-3">
        <h3 className="text-base font-bold text-slate-800">
          {t("mood.historyTitle")} ({moods.length})
        </h3>

        {moods.length === 0 ? (
          <div className="bg-slate-50 border border-dashed border-slate-300 rounded-2xl p-8 text-center text-xs text-slate-500">
            {t("mood.emptyHistory")}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {moods.map((m) => {
              const matched = moodLevels.find((lvl) => lvl.score === m.score);
              return (
                <div
                  key={m.id}
                  className="bg-white border border-slate-200 rounded-2xl p-4 shadow-xs flex items-start justify-between gap-3 hover:border-slate-300 transition-all"
                >
                  <div className="flex items-start gap-3 min-w-0">
                    <span className="text-3xl select-none shrink-0">{matched?.emoji || "😐"}</span>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-slate-900">
                          Score {m.score}/5 ({matched?.label})
                        </span>
                        <span className="text-[10px] text-slate-400 font-mono">
                          {new Date(m.created_at).toLocaleDateString(undefined, {
                            month: "short",
                            day: "numeric",
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </span>
                      </div>
                      {m.note && (
                        <p className="text-xs text-slate-600 mt-1 line-clamp-2 leading-relaxed">
                          {m.note}
                        </p>
                      )}
                      {m.emotion_tags.length > 0 && (
                        <div className="flex flex-wrap gap-1 mt-2">
                          {m.emotion_tags.map((tag, idx) => (
                            <span
                              key={idx}
                              className="text-[10px] bg-slate-100 text-slate-600 px-2 py-0.5 rounded-md font-medium"
                            >
                              {tag}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => handleDelete(m.id)}
                    className="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg touch-target transition-colors shrink-0"
                    title={t("common.delete")}
                    aria-label={t("common.delete")}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

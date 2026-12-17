import React, { useState, useEffect, useCallback, useRef } from "react";
import { useTranslation } from "react-i18next";
import {
  Apple,
  CheckCircle2,
  HeartHandshake,
  Info,
  PlusCircle,
  Sparkles,
  Trash2,
  Utensils,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import {
  deleteNutritionLog,
  getNutritionLogs,
  getNutritionRecommendations,
  logNutritionFood,
} from "../api/nutrition";
import {
  NutritionFoodItem,
  NutritionLogRead,
  NutritionMood,
} from "../api/types";
import { formatLogTimeWithPeriod, TimeOfDayPeriod } from "../utils/dateTime";

const PERIOD_BADGE_META: Record<TimeOfDayPeriod, { labelKey: string; badgeClass: string }> = {
  morning: {
    labelKey: "nutrition.periodMorning",
    badgeClass: "bg-amber-50 text-amber-800 border-amber-200",
  },
  afternoon: {
    labelKey: "nutrition.periodAfternoon",
    badgeClass: "bg-sky-50 text-sky-800 border-sky-200",
  },
  evening: {
    labelKey: "nutrition.periodEvening",
    badgeClass: "bg-indigo-50 text-indigo-800 border-indigo-200",
  },
  night: {
    labelKey: "nutrition.periodNight",
    badgeClass: "bg-slate-200/80 text-slate-700 border-slate-300",
  },
};

const MOOD_OPTIONS: {
  id: NutritionMood;
  emoji: string;
  labelKey: string;
  activeClass: string;
}[] = [
  {
    id: "stressed",
    emoji: "😣",
    labelKey: "nutrition.moodStressed",
    activeClass: "bg-amber-50 border-amber-400 text-amber-900 ring-2 ring-amber-400/60",
  },
  {
    id: "low",
    emoji: "😔",
    labelKey: "nutrition.moodLow",
    activeClass: "bg-blue-50 border-blue-400 text-blue-900 ring-2 ring-blue-400/60",
  },
  {
    id: "anxious",
    emoji: "😰",
    labelKey: "nutrition.moodAnxious",
    activeClass: "bg-teal-50 border-teal-400 text-teal-900 ring-2 ring-teal-400/60",
  },
  {
    id: "tired",
    emoji: "😴",
    labelKey: "nutrition.moodTired",
    activeClass: "bg-emerald-50 border-emerald-400 text-emerald-900 ring-2 ring-emerald-400/60",
  },
];

const MOOD_EAT_COPY_MAP: Record<
  NutritionMood,
  { headingKey: string; buttonKey: string }
> = {
  stressed: {
    headingKey: "nutrition.headingStressed",
    buttonKey: "nutrition.btnStressed",
  },
  low: {
    headingKey: "nutrition.headingLow",
    buttonKey: "nutrition.btnLow",
  },
  anxious: {
    headingKey: "nutrition.headingAnxious",
    buttonKey: "nutrition.btnAnxious",
  },
  tired: {
    headingKey: "nutrition.headingTired",
    buttonKey: "nutrition.btnTired",
  },
};

const CUSTOM_CATEGORIES = [
  "Fruit",
  "Vegetable",
  "Nuts & Seeds",
  "Whole Grain",
  "Dairy/Probiotic",
  "Drink",
  "Snack",
];

export const NutritionWellness: React.FC = () => {
  const { t } = useTranslation();
  const { language } = useAuth();

  const [selectedMood, setSelectedMood] = useState<NutritionMood>("stressed");
  const [recommendations, setRecommendations] = useState<NutritionFoodItem[]>([]);
  const [disclaimer, setDisclaimer] = useState<string>("");
  const [isLoadingRecs, setIsLoadingRecs] = useState<boolean>(true);

  const [logs, setLogs] = useState<NutritionLogRead[]>([]);
  const [todayCount, setTodayCount] = useState<number>(0);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [summaryMessage, setSummaryMessage] = useState<string>("");
  const [isLoadingLogs, setIsLoadingLogs] = useState<boolean>(true);

  // Instant recovery feedback banner
  const [feedbackBanner, setFeedbackBanner] = useState<{
    message: string;
    foodName: string;
  } | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [loggingFoodId, setLoggingFoodId] = useState<string | null>(null);
  const [addedFoodId, setAddedFoodId] = useState<string | null>(null);
  const addedTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return () => {
      if (addedTimerRef.current) {
        clearTimeout(addedTimerRef.current);
      }
    };
  }, []);

  // Custom quick-log form state
  const [customFoodName, setCustomFoodName] = useState<string>("");
  const [customCategory, setCustomCategory] = useState<string>("Fruit");
  const [customNote, setCustomNote] = useState<string>("");
  const [isSubmittingCustom, setIsSubmittingCustom] = useState<boolean>(false);

  const fetchRecommendations = useCallback(async () => {
    setIsLoadingRecs(true);
    try {
      const res = await getNutritionRecommendations(selectedMood, language);
      setRecommendations(res.items);
      setDisclaimer(res.disclaimer);
    } catch {
      setErrorBanner(t("common.error"));
    } finally {
      setIsLoadingRecs(false);
    }
  }, [selectedMood, language, t]);

  const fetchLogs = useCallback(async () => {
    setIsLoadingLogs(true);
    try {
      const res = await getNutritionLogs(language);
      setLogs(res.logs);
      setTodayCount(res.today_count);
      setTotalCount(res.total_count);
      setSummaryMessage(res.summary_message);
    } catch {
      // Ignore quietly on initial load if unauthenticated
    } finally {
      setIsLoadingLogs(false);
    }
  }, [language]);

  useEffect(() => {
    fetchRecommendations();
  }, [fetchRecommendations]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  const handleLogRecommended = async (item: NutritionFoodItem) => {
    setLoggingFoodId(item.id);
    setErrorBanner(null);
    try {
      const res = await logNutritionFood({
        food_id: item.id,
        food_name: item.name,
        category: item.category,
        mood_context: selectedMood,
        lang: language,
      });
      setFeedbackBanner({
        foodName: res.food_name,
        message: res.recovery_feedback,
      });
      setTodayCount(res.today_count);
      setAddedFoodId(item.id);
      if (addedTimerRef.current) {
        clearTimeout(addedTimerRef.current);
      }
      addedTimerRef.current = setTimeout(() => {
        setAddedFoodId((prev) => (prev === item.id ? null : prev));
      }, 2000);
      await fetchLogs();
    } catch {
      setErrorBanner(t("common.error"));
    } finally {
      setLoggingFoodId(null);
    }
  };

  const handleLogCustom = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!customFoodName.trim()) return;
    setIsSubmittingCustom(true);
    setErrorBanner(null);
    try {
      const res = await logNutritionFood({
        food_id: null,
        food_name: customFoodName.trim(),
        category: customCategory,
        mood_context: selectedMood,
        note: customNote.trim() || null,
        lang: language,
      });
      setFeedbackBanner({
        foodName: res.food_name,
        message: res.recovery_feedback,
      });
      setTodayCount(res.today_count);
      setCustomFoodName("");
      setCustomNote("");
      await fetchLogs();
    } catch {
      setErrorBanner(t("common.error"));
    } finally {
      setIsSubmittingCustom(false);
    }
  };

  const handleDeleteLog = async (logId: string) => {
    if (!window.confirm(t("nutrition.deleteConfirm"))) return;
    setErrorBanner(null);
    try {
      await deleteNutritionLog(logId);
      await fetchLogs();
    } catch {
      setErrorBanner(t("common.error"));
    }
  };

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-slate-900 flex items-center gap-2.5">
            <Apple className="w-6 h-6 text-emerald-600 shrink-0" />
            <span>{t("nutrition.title")}</span>
          </h2>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            {t("nutrition.subtitle")}
          </p>
        </div>

        {/* Daily & Total Counter Pills */}
        <div className="flex items-center gap-2 shrink-0">
          <div className="bg-emerald-50 border border-emerald-200 px-3.5 py-2 rounded-2xl text-center">
            <span className="text-lg font-extrabold text-emerald-700 leading-none block">
              {todayCount}
            </span>
            <span className="text-[10px] font-bold text-emerald-700 uppercase tracking-wider">
              {t("nutrition.todayBadge")}
            </span>
          </div>
          <div className="bg-white border border-slate-200 px-3.5 py-2 rounded-2xl text-center">
            <span className="text-lg font-extrabold text-slate-800 leading-none block">
              {totalCount}
            </span>
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">
              {t("nutrition.totalBadge")}
            </span>
          </div>
        </div>
      </div>

      {/* Instant Positive Recovery Feedback Banner */}
      {feedbackBanner && (
        <div
          role="status"
          className="bg-gradient-to-r from-emerald-50 to-teal-50 border border-emerald-300 rounded-2xl p-4 sm:p-5 shadow-xs flex items-start justify-between gap-3 animate-fadeIn"
        >
          <div className="flex items-start gap-3">
            <div className="p-2 bg-emerald-600 text-white rounded-xl shrink-0 mt-0.5">
              <CheckCircle2 className="w-5 h-5" />
            </div>
            <div className="space-y-1">
              <p className="text-xs font-extrabold uppercase tracking-wider text-emerald-800">
                {feedbackBanner.foodName} • +1 {t("nutrition.todayBadge")}
              </p>
              <p className="text-sm font-medium text-emerald-950 leading-relaxed">
                {feedbackBanner.message}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setFeedbackBanner(null)}
            className="p-1.5 text-emerald-700 hover:bg-emerald-100 rounded-lg touch-target shrink-0"
            aria-label={t("common.close")}
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Error Banner */}
      {errorBanner && (
        <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-2xl p-3.5 text-xs font-semibold flex items-center justify-between">
          <span>{errorBanner}</span>
          <button
            type="button"
            onClick={() => setErrorBanner(null)}
            className="p-1 hover:bg-rose-100 rounded-lg"
            aria-label={t("common.close")}
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* 1. Mood Selector Tabs */}
      <div className="bg-white border border-slate-200 rounded-3xl p-5 shadow-xs space-y-3">
        <label className="text-xs font-bold text-slate-700 uppercase tracking-wider block">
          {t("nutrition.moodPrompt")}
        </label>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
          {MOOD_OPTIONS.map((m) => {
            const isActive = selectedMood === m.id;
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => setSelectedMood(m.id)}
                aria-pressed={isActive}
                className={`flex items-center justify-center gap-2 py-3 px-3 rounded-2xl border text-xs sm:text-sm font-bold transition-all touch-target ${
                  isActive
                    ? m.activeClass
                    : "bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100"
                }`}
              >
                <span className="text-lg select-none">{m.emoji}</span>
                <span className="truncate">{t(m.labelKey)}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* 2. Recommended Recovery Food Cards */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{t(MOOD_EAT_COPY_MAP[selectedMood].headingKey)}</span>
        </h3>

        {isLoadingRecs ? (
          <div className="text-center py-12 text-slate-400 text-sm">
            {t("common.loading")}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {recommendations.map((item) => {
              const isLoggingThis = loggingFoodId === item.id;
              const isJustAdded = addedFoodId === item.id;
              const buttonLabel = isLoggingThis
                ? t("nutrition.loggingButton")
                : isJustAdded
                  ? t("nutrition.addedToLogButton")
                  : t(MOOD_EAT_COPY_MAP[selectedMood].buttonKey);
              return (
                <div
                  key={item.id}
                  className="bg-white border border-slate-200 hover:border-emerald-300 rounded-3xl p-5 shadow-xs flex flex-col justify-between space-y-4 transition-all"
                >
                  <div className="space-y-2.5">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span className="text-3xl select-none shrink-0" aria-hidden="true">
                          {item.emoji}
                        </span>
                        <div className="min-w-0">
                          <h4 className="font-bold text-slate-900 text-base leading-snug">
                            {item.name}
                          </h4>
                          <span className="inline-block text-[10px] font-bold uppercase tracking-wider text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded-full mt-1">
                            {item.category_label}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="bg-slate-50 border border-slate-100 rounded-2xl p-3 space-y-1.5 text-xs">
                      <p className="text-slate-700">
                        <span className="font-bold text-slate-900">
                          {t("nutrition.nutrientsLabel")}:{" "}
                        </span>
                        {item.nutrients}
                      </p>
                      <p className="text-slate-700 leading-relaxed">{item.benefit}</p>
                    </div>

                    <p className="text-xs text-teal-800 bg-teal-50/70 border border-teal-100 rounded-xl p-2.5 leading-relaxed">
                      <span className="font-bold">💡 {t("nutrition.studentTipLabel")}: </span>
                      {item.student_tip}
                    </p>
                  </div>

                  <button
                    type="button"
                    disabled={isLoggingThis}
                    title={t("nutrition.eatThisTitle")}
                    onClick={() => handleLogRecommended(item)}
                    className="w-full py-2.5 px-4 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-xl touch-target shadow-xs transition-colors flex items-center justify-center gap-2 text-center leading-snug whitespace-normal disabled:opacity-50"
                  >
                    <CheckCircle2 className="w-4 h-4 shrink-0" />
                    <span>{buttonLabel}</span>
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* 3. Custom Food Quick-Log Form + 4. My Recovery Food Log */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Custom Quick-Log Form (5 cols on desktop) */}
        <div className="lg:col-span-5 bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-xs space-y-4">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <PlusCircle className="w-4 h-4 text-brand-600" />
              <span>{t("nutrition.customHeading")}</span>
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              {t("nutrition.customSubheading")}
            </p>
          </div>

          <form onSubmit={handleLogCustom} className="space-y-3.5">
            <div>
              <label
                htmlFor="custom-food-name"
                className="text-xs font-bold text-slate-700 block mb-1"
              >
                {t("nutrition.customNameLabel")}
              </label>
              <input
                id="custom-food-name"
                type="text"
                required
                maxLength={160}
                value={customFoodName}
                onChange={(e) => setCustomFoodName(e.target.value)}
                placeholder={t("nutrition.customNamePlaceholder")}
                className="w-full px-3.5 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:bg-white"
              />
            </div>

            <div>
              <label
                htmlFor="custom-food-category"
                className="text-xs font-bold text-slate-700 block mb-1"
              >
                {t("nutrition.customCategoryLabel")}
              </label>
              <select
                id="custom-food-category"
                value={customCategory}
                onChange={(e) => setCustomCategory(e.target.value)}
                className="w-full px-3.5 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:bg-white"
              >
                {CUSTOM_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="custom-food-note"
                className="text-xs font-bold text-slate-700 block mb-1"
              >
                {t("nutrition.customNoteLabel")}
              </label>
              <input
                id="custom-food-note"
                type="text"
                maxLength={500}
                value={customNote}
                onChange={(e) => setCustomNote(e.target.value)}
                placeholder={t("nutrition.customNotePlaceholder")}
                className="w-full px-3.5 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:bg-white"
              />
            </div>

            <button
              type="submit"
              disabled={isSubmittingCustom || !customFoodName.trim()}
              className="w-full py-3 px-4 bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs rounded-xl touch-target shadow-xs transition-colors disabled:opacity-50"
            >
              {isSubmittingCustom ? t("nutrition.loggingButton") : t("nutrition.customSubmit")}
            </button>
          </form>
        </div>

        {/* My Recovery Food Log History (7 cols on desktop) */}
        <div className="lg:col-span-7 bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Utensils className="w-4 h-4 text-emerald-600" />
              <span>
                {t("nutrition.logSectionHeading")} ({logs.length})
              </span>
            </h3>
          </div>

          {summaryMessage && (
            <div className="bg-amber-50/70 border border-amber-200 rounded-2xl p-3 text-xs text-amber-950 font-medium flex items-start gap-2">
              <HeartHandshake className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <span>{summaryMessage}</span>
            </div>
          )}

          {isLoadingLogs ? (
            <div className="text-center py-8 text-slate-400 text-xs">
              {t("common.loading")}
            </div>
          ) : logs.length === 0 ? (
            <div className="bg-slate-50 border border-dashed border-slate-300 rounded-2xl p-8 text-center text-xs text-slate-500">
              {t("nutrition.emptyLog")}
            </div>
          ) : (
            <div className="space-y-2.5 max-h-[460px] overflow-y-auto pr-1">
              {logs.map((entry) => {
                const { formatted: localTimeText, period } = formatLogTimeWithPeriod(
                  entry.created_at
                );
                const periodMeta = PERIOD_BADGE_META[period];
                return (
                <div
                  key={entry.id}
                  className="bg-slate-50/70 border border-slate-200 rounded-2xl p-3.5 flex items-start justify-between gap-3 hover:border-slate-300 transition-colors"
                >
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-slate-900">
                        {entry.food_name}
                      </span>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
                        {entry.category}
                      </span>
                      <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-slate-200/70 text-slate-700 capitalize">
                        {entry.mood_context}
                      </span>
                    </div>

                    <p className="text-xs text-slate-600 leading-relaxed">
                      {entry.benefit_summary}
                    </p>

                    {entry.note && (
                      <p className="text-[11px] text-slate-500 italic">
                        “{entry.note}”
                      </p>
                    )}

                    <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                      <span className="text-[10px] text-slate-500 font-mono">
                        {localTimeText}
                      </span>
                      <span
                        className={`text-[10px] font-bold px-1.5 py-0.5 rounded-md border ${periodMeta.badgeClass}`}
                      >
                        {t(periodMeta.labelKey)}
                      </span>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => handleDeleteLog(entry.id)}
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

      {/* 5. Non-Medical Wellness Disclaimer Footer */}
      {disclaimer && (
        <div className="bg-slate-100 border border-slate-200 rounded-2xl p-4 text-xs text-slate-600 flex items-start gap-2.5 leading-relaxed">
          <Info className="w-4 h-4 text-slate-500 shrink-0 mt-0.5" />
          <p>{disclaimer}</p>
        </div>
      )}
    </div>
  );
};

export const NutritionWellnessPage = NutritionWellness;
export default NutritionWellness;

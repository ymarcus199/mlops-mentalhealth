import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useParams, useNavigate } from "react-router-dom";
import { ArrowLeft, CheckCircle2, AlertTriangle, RefreshCw } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useSOS } from "../context/SOSContext";
import { getScreeningQuestions, submitScreening } from "../api/screening";
import { ScreeningQuestionnaire, ScreeningResultRead } from "../api/types";

export const ScreeningPage: React.FC = () => {
  const { t } = useTranslation();
  const { type } = useParams<{ type: string }>();
  const navigate = useNavigate();
  const { language } = useAuth();
  const { openSOS } = useSOS();

  const screeningType = type === "gad7" ? "gad7" : "phq9";

  const [questionnaire, setQuestionnaire] = useState<ScreeningQuestionnaire | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState<number[]>([]);
  const [result, setResult] = useState<ScreeningResultRead | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    setIsLoading(true);
    getScreeningQuestions(screeningType, language)
      .then((data) => {
        setQuestionnaire(data);
        setAnswers(new Array(data.questions.length).fill(-1));
      })
      .catch(() => setErrorMsg("Could not load screening questionnaire."))
      .finally(() => setIsLoading(false));
  }, [screeningType, language]);

  const questions = questionnaire?.questions || [];
  const currentQuestion = questions[currentIndex];
  const progressPercent = questions.length > 0 ? ((currentIndex + 1) / questions.length) * 100 : 0;

  const handleSelectOption = (score: number) => {
    const updated = [...answers];
    updated[currentIndex] = score;
    setAnswers(updated);

    if (currentIndex < questions.length - 1) {
      setCurrentIndex((prev) => prev + 1);
    } else {
      // Last question answered -> submit!
      handleSubmit(updated);
    }
  };

  const handleBack = () => {
    if (currentIndex > 0) {
      setCurrentIndex((prev) => prev - 1);
    } else {
      navigate("/resources");
    }
  };

  const handleSubmit = async (finalAnswers: number[]) => {
    setIsSubmitting(true);
    setErrorMsg(null);
    try {
      const res = await submitScreening(screeningType, finalAnswers);
      setResult(res);

      // If PHQ-9 item 9 > 0, trigger SOS modal automatically!
      if (res.item9_flag) {
        openSOS(res.interpretation);
      }
    } catch {
      setErrorMsg("Failed to score assessment. Please retry.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleRetake = () => {
    setResult(null);
    setCurrentIndex(0);
    if (questionnaire) {
      setAnswers(new Array(questionnaire.questions.length).fill(-1));
    }
  };

  if (isLoading) {
    return (
      <div className="text-center py-20 text-slate-400 text-sm">
        {t("common.loading")}
      </div>
    );
  }

  // Result View
  if (result) {
    return (
      <div className="space-y-6 max-w-2xl mx-auto py-4">
        <div className="bg-white border border-slate-200 rounded-3xl p-6 sm:p-8 shadow-sm space-y-6 text-center">
          <div className="inline-flex p-3 bg-brand-50 text-brand-600 rounded-2xl">
            <CheckCircle2 className="w-10 h-10" />
          </div>

          <div className="space-y-1">
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">
              {screeningType.toUpperCase()} {t("screening.resultsTitle")}
            </span>
            <h2 className="text-2xl font-extrabold text-slate-900">
              {result.severity_label}
            </h2>
            <p className="text-base font-bold text-brand-600">
              {t("screening.totalScore")}: {result.total}
            </p>
          </div>

          {/* Neutral explanation card */}
          <div className="bg-slate-50 border border-slate-200 rounded-2xl p-4 text-xs sm:text-sm text-slate-700 leading-relaxed text-left">
            <p className="font-medium">{result.interpretation}</p>
          </div>

          {/* Item 9 Flag Warning */}
          {result.item9_flag && (
            <div className="bg-rose-50 border border-rose-300 rounded-2xl p-4 text-xs text-rose-900 text-left space-y-2">
              <div className="flex items-center gap-2 font-bold text-rose-700">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>Immediate Support Recommendation</span>
              </div>
              <p className="leading-relaxed">
                Your response indicated thoughts of self-harm. Please know you are not alone. Please reach out to Tele-MANAS (14416) or tap the emergency helpline buttons below.
              </p>
            </div>
          )}

          {/* Next Steps */}
          {result.next_steps.length > 0 && (
            <div className="text-left space-y-2 pt-2">
              <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                {t("screening.recommendedSteps")}
              </h4>
              <ul className="space-y-1.5 text-xs text-slate-600">
                {result.next_steps.map((st, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-brand-500 mt-1.5 shrink-0" />
                    <span>{st}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <p className="text-[11px] text-slate-400 italic">
            {t("screening.disclaimer")}
          </p>

          <div className="flex flex-col sm:flex-row gap-3 pt-2">
            <button
              type="button"
              onClick={handleRetake}
              className="flex-1 py-3 px-4 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-bold rounded-xl touch-target transition-colors flex items-center justify-center gap-1.5"
            >
              <RefreshCw className="w-4 h-4" />
              <span>{t("screening.retake")}</span>
            </button>
            <button
              type="button"
              onClick={() => navigate("/resources")}
              className="flex-1 py-3 px-4 bg-brand-600 hover:bg-brand-700 text-white text-xs font-bold rounded-xl touch-target shadow-xs transition-colors"
            >
              Return to Self-Care
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Active Questionnaire Flow
  return (
    <div className="max-w-2xl mx-auto space-y-6 py-4">
      {/* Top Navigation & Progress */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <button
            type="button"
            onClick={handleBack}
            className="inline-flex items-center gap-1 text-xs font-bold text-slate-600 hover:text-slate-900 touch-target"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>{t("common.back")}</span>
          </button>
          <span className="text-xs font-bold text-brand-600">
            {t("screening.questionPrefix")} {currentIndex + 1} {t("screening.of")} {questions.length}
          </span>
        </div>

        {/* Progress bar */}
        <div className="w-full bg-slate-200 rounded-full h-2 overflow-hidden">
          <div
            className="bg-brand-600 h-2 rounded-full transition-all duration-300 ease-out"
            style={{ width: `${progressPercent}%` }}
          />
        </div>
      </div>

      {/* Question Card */}
      {currentQuestion && (
        <div className="bg-white border border-slate-200 rounded-3xl p-6 sm:p-8 shadow-xs space-y-6">
          <div className="space-y-2">
            <span className="text-xs font-semibold text-slate-400 block">
              {t("screening.overLastTwoWeeks")}
            </span>
            <h3 className="text-lg sm:text-xl font-bold text-slate-900 leading-snug">
              {currentQuestion.text}
            </h3>
          </div>

          {/* Response Options (0 to 3) */}
          <div className="space-y-2.5 pt-2">
            {currentQuestion.options.map((opt, i) => (
              <button
                key={i}
                type="button"
                disabled={isSubmitting}
                onClick={() => handleSelectOption(opt.score)}
                className="w-full p-4 text-left border border-slate-200 hover:border-brand-500 hover:bg-brand-50/60 rounded-2xl text-xs sm:text-sm font-semibold text-slate-800 transition-all touch-target flex items-center justify-between group active:scale-[0.99] disabled:opacity-50"
              >
                <span>{opt.text || opt.label || t(`screening.opt${opt.score}`)}</span>
                <span className="text-[10px] text-slate-400 group-hover:text-brand-600 font-mono">
                  +{opt.score}
                </span>
              </button>
            ))}
          </div>

          {errorMsg && (
            <p className="text-xs text-rose-600 font-semibold">{errorMsg}</p>
          )}
        </div>
      )}
    </div>
  );
};

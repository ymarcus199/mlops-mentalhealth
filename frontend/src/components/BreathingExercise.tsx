import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { X, Play, Square, Wind } from "lucide-react";

interface BreathingExerciseProps {
  onClose?: () => void;
}

type BreathPhase = "in" | "hold" | "out";

export const BreathingExercise: React.FC<BreathingExerciseProps> = ({ onClose }) => {
  const { t } = useTranslation();
  const [isActive, setIsActive] = useState(false);
  const [phase, setPhase] = useState<BreathPhase>("in");
  const [countdown, setCountdown] = useState<number>(4);

  useEffect(() => {
    if (!isActive) return;

    const interval = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          // Advance phase in cycle: in -> hold -> out -> in
          setPhase((currentPhase) => {
            if (currentPhase === "in") return "hold";
            if (currentPhase === "hold") return "out";
            return "in";
          });
          return 4; // 4 seconds per phase for box breathing
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(interval);
  }, [isActive]);

  const handleToggle = () => {
    if (isActive) {
      setIsActive(false);
      setPhase("in");
      setCountdown(4);
    } else {
      setIsActive(true);
      setPhase("in");
      setCountdown(4);
    }
  };

  const getPhaseText = () => {
    if (!isActive) return "Tap Start to Begin Box Breathing";
    if (phase === "in") return t("resources.breatheIn");
    if (phase === "hold") return t("resources.breatheHold");
    return t("resources.breatheOut");
  };

  return (
    <div className="bg-gradient-to-b from-brand-50 to-sage-50 border border-brand-200 rounded-2xl p-6 shadow-sm flex flex-col items-center text-center relative overflow-hidden">
      {onClose && (
        <button
          onClick={onClose}
          className="absolute top-4 right-4 p-2 text-slate-400 hover:text-slate-600 rounded-full hover:bg-white/50 touch-target"
          aria-label={t("common.close")}
        >
          <X className="w-5 h-5" />
        </button>
      )}

      <div className="flex items-center gap-2 mb-2 text-brand-700">
        <Wind className="w-5 h-5" />
        <h3 className="font-bold text-lg">{t("resources.breathingCardTitle")}</h3>
      </div>
      <p className="text-xs text-slate-600 max-w-sm mb-6">
        {t("resources.breathingCardDesc")}
      </p>

      {/* Animated breathing circle */}
      <div className="relative w-48 h-48 flex items-center justify-center my-4">
        {/* Outer ambient glow */}
        <div
          className={`absolute inset-0 rounded-full bg-brand-300/30 transition-transform duration-1000 ease-in-out ${
            isActive && phase === "in"
              ? "scale-125"
              : isActive && phase === "hold"
              ? "scale-125 opacity-90"
              : "scale-100 opacity-60"
          }`}
        />

        {/* Core animated circle */}
        <div
          className={`w-36 h-36 rounded-full flex flex-col items-center justify-center text-white shadow-xl transition-all duration-[4000ms] ease-in-out ${
            isActive && phase === "in"
              ? "bg-gradient-to-tr from-brand-600 to-teal-500 scale-125 shadow-brand-500/30"
              : isActive && phase === "hold"
              ? "bg-gradient-to-tr from-teal-600 to-emerald-500 scale-125 shadow-teal-500/30"
              : "bg-gradient-to-tr from-brand-500 to-brand-600 scale-95 shadow-brand-500/20"
          }`}
        >
          <span className="text-3xl font-extrabold tracking-tight">
            {isActive ? countdown : "4"}
          </span>
          <span className="text-[11px] font-medium tracking-wide uppercase mt-1 opacity-90">
            {isActive ? phase : "Ready"}
          </span>
        </div>
      </div>

      <div className="h-8 flex items-center justify-center mt-2 mb-4">
        <p className="text-base font-semibold text-slate-700 transition-opacity">
          {getPhaseText()}
        </p>
      </div>

      <div className="flex gap-3">
        <button
          type="button"
          onClick={handleToggle}
          className={`inline-flex items-center gap-2 px-6 py-3 rounded-xl font-bold text-sm shadow-sm transition-all touch-target ${
            isActive
              ? "bg-slate-200 text-slate-700 hover:bg-slate-300"
              : "bg-brand-600 text-white hover:bg-brand-700 shadow-brand-500/20"
          }`}
        >
          {isActive ? (
            <>
              <Square className="w-4 h-4 fill-current" />
              <span>{t("resources.stopBreathingTool")}</span>
            </>
          ) : (
            <>
              <Play className="w-4 h-4 fill-current" />
              <span>{t("resources.openBreathingTool")}</span>
            </>
          )}
        </button>
      </div>
    </div>
  );
};


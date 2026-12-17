import React from "react";
import { useTranslation } from "react-i18next";
import { Phone } from "lucide-react";
import { useSOS } from "../context/SOSContext";

export const SOSButton: React.FC = () => {
  const { t } = useTranslation();
  const { openSOS } = useSOS();

  return (
    <div className="fixed bottom-20 right-4 z-40">
      <button
        type="button"
        onClick={() => openSOS()}
        className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-rose-600 to-rose-700 hover:from-rose-700 hover:to-rose-800 text-white font-bold text-xs sm:text-sm rounded-full shadow-lg shadow-rose-600/30 touch-target border border-rose-400 focus:outline-none focus:ring-4 focus:ring-rose-300 transition-all transform hover:scale-105 active:scale-95"
        aria-label={t("sos.buttonLabel")}
        title={t("sos.buttonLabel")}
      >
        <Phone className="w-4 h-4 animate-bounce" />
        <span>{t("sos.buttonLabel")}</span>
      </button>
    </div>
  );
};

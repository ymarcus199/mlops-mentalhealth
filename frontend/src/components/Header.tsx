import React from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { HeartHandshake, Settings } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export const Header: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { language, changeLanguage, isAuthenticated } = useAuth();

  const handleLangChange = (newLang: "en" | "hi" | "kn") => {
    changeLanguage(newLang);
  };

  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-xs">
      <div className="max-w-full md:max-w-4xl mx-auto px-4 h-14 flex items-center justify-between">
        {/* Brand / Logo */}
        <Link to="/" className="flex items-center gap-2 touch-target focus:outline-none">
          <div className="p-1.5 bg-brand-600 text-white rounded-lg shadow-xs">
            <HeartHandshake className="w-5 h-5" />
          </div>
          <div>
            <h1 className="font-extrabold text-base tracking-tight text-slate-900 leading-tight">
              {t("common.appName")}
            </h1>
            <p className="text-[10px] text-slate-500 hidden sm:block leading-none">
              {t("common.appTagline")}
            </p>
          </div>
        </Link>

        {/* Right action controls */}
        <div className="flex items-center gap-2">
          {/* Quick Language Toggle */}
          <div className="flex items-center bg-slate-100 p-0.5 rounded-lg border border-slate-200 text-xs font-semibold">
            <button
              type="button"
              onClick={() => handleLangChange("en")}
              className={`px-2 py-1 rounded-md transition-all touch-target ${
                language === "en" ? "bg-white text-brand-700 shadow-xs font-bold" : "text-slate-600 hover:text-slate-900"
              }`}
              title="English"
            >
              EN
            </button>
            <button
              type="button"
              onClick={() => handleLangChange("hi")}
              className={`px-2 py-1 rounded-md transition-all touch-target ${
                language === "hi" ? "bg-white text-brand-700 shadow-xs font-bold" : "text-slate-600 hover:text-slate-900"
              }`}
              title="हिन्दी"
            >
              हिन्दी
            </button>
            <button
              type="button"
              onClick={() => handleLangChange("kn")}
              className={`px-2 py-1 rounded-md transition-all touch-target ${
                language === "kn" ? "bg-white text-brand-700 shadow-xs font-bold" : "text-slate-600 hover:text-slate-900"
              }`}
              title="ಕನ್ನಡ"
            >
              ಕನ್ನಡ
            </button>
          </div>

          {/* Settings Icon */}
          {isAuthenticated && (
            <button
              type="button"
              onClick={() => navigate("/settings")}
              className="p-2 text-slate-600 hover:text-slate-900 hover:bg-slate-100 rounded-lg touch-target"
              aria-label={t("nav.settings")}
              title={t("nav.settings")}
            >
              <Settings className="w-5 h-5" />
            </button>
          )}
        </div>
      </div>
    </header>
  );
};

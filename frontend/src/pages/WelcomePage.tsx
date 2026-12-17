import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import {
  HeartHandshake,
  Lock,
  UserCheck,
  AlertCircle,
  ShieldCheck,
  Sparkles,
  KeyRound,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export const WelcomePage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { continueAsGuest, login, register, language, changeLanguage } = useAuth();

  const [hasConsented, setHasConsented] = useState(false);
  const [consentError, setConsentError] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const handleLanguageChange = (lang: "en" | "hi" | "kn") => {
    changeLanguage(lang);
  };

  const handleGuestEntry = async () => {
    if (!hasConsented) {
      setConsentError(true);
      return;
    }
    setIsSubmitting(true);
    setFormError(null);
    try {
      await continueAsGuest(language);
      navigate("/");
    } catch {
      setFormError("Could not initialize guest session. Please retry.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!hasConsented) {
      setConsentError(true);
      return;
    }
    setFormError(null);

    if (!email || !password) {
      setFormError("Please enter both email and password.");
      return;
    }

    if (password.length < 8) {
      setFormError(t("welcome.passwordHint"));
      return;
    }

    setIsSubmitting(true);
    try {
      if (authMode === "login") {
        await login(email, password);
      } else {
        await register(email, password, language);
      }
      navigate("/");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        "Authentication failed. Please verify your details.";
      setFormError(typeof msg === "string" ? msg : "Authentication failed.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-brand-50/70 via-slate-50 to-sage-50/60 p-4 sm:p-6 lg:p-8 flex flex-col justify-center items-center">
      <div className="max-w-md lg:max-w-5xl w-full bg-white rounded-3xl shadow-xl border border-slate-200/80 overflow-hidden lg:grid lg:grid-cols-12 items-stretch">
        {/* DESKTOP LEFT PANE (5 cols): Brand, Preface Text, Privacy Summary & Illustration */}
        <div className="hidden lg:flex lg:col-span-5 bg-gradient-to-br from-brand-600 via-brand-700 to-teal-800 text-white p-8 lg:p-10 flex-col justify-between relative overflow-hidden">
          <div className="space-y-6 relative z-10">
            {/* Brand Logo & Name */}
            <div className="flex items-center gap-3">
              <div className="p-3 bg-white/20 rounded-2xl backdrop-blur-sm">
                <HeartHandshake className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-extrabold tracking-tight">
                  {t("common.appName")}
                </h1>
                <p className="text-xs text-brand-100 font-medium">
                  {t("common.appTagline")}
                </p>
              </div>
            </div>

            {/* Exact Preface Warning Text */}
            <div className="bg-white/10 backdrop-blur-md rounded-2xl p-5 border border-white/20 space-y-2">
              <span className="text-[10px] font-bold uppercase tracking-wider text-brand-200 block">
                Compassionate & Confidential Support
              </span>
              <p className="text-sm text-brand-50 leading-relaxed font-medium">
                {t("welcome.preface")}
              </p>
            </div>

            {/* Privacy Summary */}
            <div className="space-y-3 pt-2">
              <div className="flex items-start gap-2.5 text-xs text-brand-100">
                <Lock className="w-4 h-4 text-brand-300 shrink-0 mt-0.5" />
                <span>
                  <strong>Encrypted at rest:</strong> Journal and chat logs are stored as ciphertext in our database.
                </span>
              </div>
              <div className="flex items-start gap-2.5 text-xs text-brand-100">
                <ShieldCheck className="w-4 h-4 text-brand-300 shrink-0 mt-0.5" />
                <span>
                  <strong>Zero-trace search:</strong> Nearby hospital queries and coordinates are never logged.
                </span>
              </div>
              <div className="flex items-start gap-2.5 text-xs text-brand-100">
                <KeyRound className="w-4 h-4 text-brand-300 shrink-0 mt-0.5" />
                <span>
                  <strong>Data sovereignty:</strong> Export your complete data or permanently delete it anytime.
                </span>
              </div>
            </div>
          </div>

          <div className="relative z-10 pt-8 border-t border-white/10 text-[11px] text-brand-200">
            {t("common.appName")} • Multilingual Mental Health Companion for Students
          </div>

          <div className="absolute right-0 bottom-0 opacity-10 translate-x-8 translate-y-8 pointer-events-none">
            <Sparkles className="w-64 h-64" />
          </div>
        </div>

        {/* RIGHT PANE (7 cols on desktop, full width on mobile): Language Picker, Consent Gate, Buttons */}
        <div className="lg:col-span-7 p-6 sm:p-8 lg:p-10 space-y-6 flex flex-col justify-center">
          {/* Mobile Header (Hidden on lg desktop) */}
          <div className="text-center space-y-2 lg:hidden">
            <div className="inline-flex p-3 bg-brand-600 text-white rounded-2xl shadow-md mb-1">
              <HeartHandshake className="w-8 h-8" />
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
              {t("welcome.title")}
            </h1>
            <p className="text-xs sm:text-sm text-slate-600">
              {t("welcome.subtitle")}
            </p>
          </div>

          {/* Language Selection Buttons */}
          <div className="space-y-1.5">
            <label className="text-xs font-bold text-slate-700 block">
              {t("welcome.selectLanguage")}
            </label>
            <div className="grid grid-cols-3 gap-2 bg-slate-100 p-1 rounded-xl border border-slate-200">
              <button
                type="button"
                onClick={() => handleLanguageChange("en")}
                className={`py-2 px-3 rounded-lg text-xs font-bold touch-target transition-all ${
                  language === "en"
                    ? "bg-white text-brand-700 shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                English
              </button>
              <button
                type="button"
                onClick={() => handleLanguageChange("hi")}
                className={`py-2 px-3 rounded-lg text-xs font-bold touch-target transition-all ${
                  language === "hi"
                    ? "bg-white text-brand-700 shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                हिन्दी
              </button>
              <button
                type="button"
                onClick={() => handleLanguageChange("kn")}
                className={`py-2 px-3 rounded-lg text-xs font-bold touch-target transition-all ${
                  language === "kn"
                    ? "bg-white text-brand-700 shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                ಕನ್ನಡ
              </button>
            </div>
          </div>

          {/* Mobile Preface Warning Box (Hidden on lg desktop) */}
          <div className="lg:hidden bg-slate-50 border border-slate-200 rounded-2xl p-4 text-xs text-slate-700 leading-relaxed">
            <p className="font-medium">{t("welcome.preface")}</p>
          </div>

          {/* Mandatory Consent Checkbox Gate */}
          <div
            className={`border rounded-2xl p-4 transition-all ${
              consentError && !hasConsented
                ? "bg-rose-50 border-rose-300 ring-2 ring-rose-400"
                : "bg-brand-50/50 border-brand-200/80"
            }`}
          >
            <label className="flex items-start gap-3 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={hasConsented}
                onChange={(e) => {
                  setHasConsented(e.target.checked);
                  if (e.target.checked) setConsentError(false);
                }}
                className="mt-0.5 h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500 cursor-pointer shrink-0"
              />
              <span className="text-xs text-slate-700 leading-snug">
                {t("welcome.consentCheckbox")}
              </span>
            </label>
            {consentError && !hasConsented && (
              <p className="text-xs text-rose-600 font-semibold mt-2 flex items-center gap-1.5 animate-pulse">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{t("welcome.consentRequired")}</span>
              </p>
            )}
          </div>

          {/* Anonymous Guest Entry Button */}
          <button
            type="button"
            disabled={isSubmitting}
            onClick={handleGuestEntry}
            className="w-full py-3.5 px-4 bg-brand-600 hover:bg-brand-700 text-white font-bold rounded-2xl touch-target shadow-md transition-all flex items-center justify-center gap-2 text-sm disabled:opacity-50"
          >
            <UserCheck className="w-4 h-4" />
            <span>
              {isSubmitting ? t("common.loading") : t("welcome.startAnonymous")}
            </span>
          </button>

          {/* Divider */}
          <div className="relative flex items-center justify-center">
            <div className="border-t border-slate-200 w-full"></div>
            <span className="bg-white px-3 text-[11px] uppercase tracking-wider text-slate-400 font-bold shrink-0">
              Or Sign In
            </span>
          </div>

          {/* Auth Mode Toggle (Login vs Register) */}
          <div className="space-y-4">
            <div className="flex bg-slate-100 p-1 rounded-xl border border-slate-200 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setAuthMode("login")}
                className={`flex-1 py-1.5 rounded-lg transition-all touch-target ${
                  authMode === "login"
                    ? "bg-white text-slate-900 shadow-xs font-bold"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                {t("welcome.loginTab")}
              </button>
              <button
                type="button"
                onClick={() => setAuthMode("register")}
                className={`flex-1 py-1.5 rounded-lg transition-all touch-target ${
                  authMode === "register"
                    ? "bg-white text-slate-900 shadow-xs font-bold"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                {t("welcome.registerTab")}
              </button>
            </div>

            {/* Email / Password Form */}
            <form onSubmit={handleAuthSubmit} className="space-y-3">
              <div>
                <label className="text-xs font-semibold text-slate-700 block mb-1">
                  {t("welcome.emailLabel")}
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@college.edu"
                  className="w-full px-3.5 py-2.5 text-xs sm:text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 placeholder-slate-400"
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-700 block mb-1">
                  {t("welcome.passwordLabel")}
                </label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-3.5 py-2.5 text-xs sm:text-sm border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 placeholder-slate-400"
                />
              </div>

              {formError && (
                <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-xl flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{formError}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full py-3 px-4 bg-slate-800 hover:bg-slate-900 text-white font-bold rounded-xl touch-target shadow-xs transition-colors text-xs disabled:opacity-50"
              >
                {isSubmitting
                  ? t("common.loading")
                  : authMode === "login"
                  ? t("welcome.loginButton")
                  : t("welcome.registerButton")}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
};

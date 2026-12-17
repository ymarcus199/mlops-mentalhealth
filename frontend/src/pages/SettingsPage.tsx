import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { Settings, Globe, Download, Trash2, UserX, Check, LogOut, ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { exportMyData, deleteMyData, deleteMyAccount } from "../api/user";

export const SettingsPage: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { language, changeLanguage, logout, isGuest, user } = useAuth();

  const [isExporting, setIsExporting] = useState(false);
  const [isDeletingData, setIsDeletingData] = useState(false);
  const [isDeletingAccount, setIsDeletingAccount] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const handleExport = async () => {
    setIsExporting(true);
    setMessage(null);
    try {
      const data = await exportMyData();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `sahaay_data_export_${new Date().toISOString().split("T")[0]}.json`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      setMessage(t("settings.exportSuccess"));
      setTimeout(() => setMessage(null), 3000);
    } catch {
      alert("Failed to export data. Please try again.");
    } finally {
      setIsExporting(false);
    }
  };

  const handleDeleteActivityData = async () => {
    if (!window.confirm(t("settings.confirmDeleteData"))) return;

    setIsDeletingData(true);
    setMessage(null);
    try {
      await deleteMyData();
      setMessage(t("settings.deleteSuccess"));
      setTimeout(() => setMessage(null), 3000);
    } catch {
      alert("Failed to delete activity data.");
    } finally {
      setIsDeletingData(false);
    }
  };

  const handleDeleteEntireAccount = async () => {
    if (!window.confirm(t("settings.confirmDeleteAccount"))) return;

    setIsDeletingAccount(true);
    try {
      await deleteMyAccount();
      logout();
      navigate("/welcome");
    } catch {
      alert("Failed to delete account.");
      setIsDeletingAccount(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate("/welcome");
  };

  return (
    <div className="space-y-6 max-w-3xl mx-auto py-2">
      {/* Title */}
      <div>
        <h2 className="text-xl sm:text-2xl font-bold text-slate-900 flex items-center gap-2.5">
          <Settings className="w-6 h-6 text-brand-600" />
          <span>{t("settings.title")}</span>
        </h2>
        <p className="text-xs sm:text-sm text-slate-500 mt-1">
          {isGuest
            ? "Operating in anonymous guest session (data can be exported or purged below)"
            : `Signed in as ${user?.email}`}
        </p>
      </div>

      {message && (
        <div className="p-3.5 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs sm:text-sm rounded-2xl flex items-center gap-2.5 animate-fadeIn font-medium">
          <Check className="w-5 h-5 text-emerald-600 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {/* Language Section */}
      <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-xs space-y-4">
        <div className="flex items-center gap-2 text-slate-800">
          <Globe className="w-5 h-5 text-brand-600" />
          <h3 className="font-bold text-base">{t("settings.languageHeading")}</h3>
        </div>
        <p className="text-xs text-slate-500 leading-relaxed">
          {t("settings.languageDesc")}
        </p>

        <div className="grid grid-cols-3 gap-3 pt-1">
          <button
            type="button"
            onClick={() => changeLanguage("en")}
            className={`py-3 px-4 rounded-2xl text-xs font-bold touch-target transition-all border ${
              language === "en"
                ? "bg-brand-50 border-brand-500 text-brand-700 shadow-xs"
                : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
            }`}
          >
            English
          </button>
          <button
            type="button"
            onClick={() => changeLanguage("hi")}
            className={`py-3 px-4 rounded-2xl text-xs font-bold touch-target transition-all border ${
              language === "hi"
                ? "bg-brand-50 border-brand-500 text-brand-700 shadow-xs"
                : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
            }`}
          >
            हिन्दी
          </button>
          <button
            type="button"
            onClick={() => changeLanguage("kn")}
            className={`py-3 px-4 rounded-2xl text-xs font-bold touch-target transition-all border ${
              language === "kn"
                ? "bg-brand-50 border-brand-500 text-brand-700 shadow-xs"
                : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
            }`}
          >
            ಕನ್ನಡ
          </button>
        </div>
      </div>

      {/* Privacy and Data Management Section */}
      <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-xs space-y-6">
        <div className="flex items-center gap-2 text-slate-800 border-b border-slate-100 pb-3">
          <ShieldCheck className="w-5 h-5 text-emerald-600" />
          <div>
            <h3 className="font-bold text-base">{t("settings.privacyHeading")}</h3>
            <p className="text-xs text-slate-500">Zero-Knowledge control over your data</p>
          </div>
        </div>

        {/* Export Data */}
        <div className="border border-slate-200 rounded-2xl p-4 sm:p-5 bg-slate-50/70 space-y-3">
          <div className="space-y-1">
            <h4 className="font-bold text-slate-900 text-sm">
              {t("settings.exportDataTitle")}
            </h4>
            <p className="text-xs text-slate-600 leading-relaxed">
              {t("settings.exportDataDesc")}
            </p>
          </div>
          <button
            type="button"
            disabled={isExporting}
            onClick={handleExport}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-semibold text-xs rounded-xl touch-target shadow-xs transition-colors disabled:opacity-50"
          >
            <Download className="w-4 h-4" />
            <span>{isExporting ? t("common.loading") : t("settings.exportButton")}</span>
          </button>
        </div>

        {/* Delete Activity Data */}
        <div className="border border-amber-200 rounded-2xl p-4 sm:p-5 bg-amber-50/50 space-y-3">
          <div className="space-y-1">
            <h4 className="font-bold text-amber-950 text-sm">
              {t("settings.deleteDataTitle")}
            </h4>
            <p className="text-xs text-amber-800 leading-relaxed">
              {t("settings.deleteDataDesc")}
            </p>
          </div>
          <button
            type="button"
            disabled={isDeletingData}
            onClick={handleDeleteActivityData}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-amber-600 hover:bg-amber-700 text-white font-semibold text-xs rounded-xl touch-target shadow-xs transition-colors disabled:opacity-50"
          >
            <Trash2 className="w-4 h-4" />
            <span>
              {isDeletingData ? t("common.loading") : t("settings.deleteDataButton")}
            </span>
          </button>
        </div>

        {/* Delete Account Permanently */}
        <div className="border border-rose-200 rounded-2xl p-4 sm:p-5 bg-rose-50/50 space-y-3">
          <div className="space-y-1">
            <h4 className="font-bold text-rose-950 text-sm">
              {t("settings.deleteAccountTitle")}
            </h4>
            <p className="text-xs text-rose-800 leading-relaxed">
              {t("settings.deleteAccountDesc")}
            </p>
          </div>
          <button
            type="button"
            disabled={isDeletingAccount}
            onClick={handleDeleteEntireAccount}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-rose-600 hover:bg-rose-700 text-white font-semibold text-xs rounded-xl touch-target shadow-xs transition-colors disabled:opacity-50"
          >
            <UserX className="w-4 h-4" />
            <span>
              {isDeletingAccount ? t("common.loading") : t("settings.deleteAccountButton")}
            </span>
          </button>
        </div>
      </div>

      {/* Logout Button */}
      <div className="pt-2">
        <button
          type="button"
          onClick={handleLogout}
          className="w-full py-3.5 px-4 border border-slate-300 hover:bg-slate-100 text-slate-700 font-bold text-xs rounded-2xl touch-target transition-colors flex items-center justify-center gap-2"
        >
          <LogOut className="w-4 h-4" />
          <span>Log Out</span>
        </button>
      </div>
    </div>
  );
};

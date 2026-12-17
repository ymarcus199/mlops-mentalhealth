import React from "react";
import { useTranslation } from "react-i18next";
import { NavLink, Link, useNavigate } from "react-router-dom";
import {
  HeartHandshake,
  Home,
  MessageSquareHeart,
  BookOpen,
  Smile,
  Apple,
  Sparkles,
  Settings,
  LogOut,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export const Sidebar: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { language, changeLanguage, isAuthenticated, isGuest, user, logout } = useAuth();

  const navItems = [
    { to: "/", label: t("nav.home"), icon: Home },
    { to: "/chat", label: t("nav.chat"), icon: MessageSquareHeart },
    { to: "/journal", label: t("nav.journal"), icon: BookOpen },
    { to: "/mood", label: t("nav.mood"), icon: Smile },
    { to: "/nutrition", label: t("nav.nutrition"), icon: Apple },
    { to: "/resources", label: t("nav.resources"), icon: Sparkles },
  ];

  return (
    <aside
      className="hidden lg:flex flex-col w-64 xl:w-72 bg-white border-r border-slate-200 h-screen sticky top-0 z-20 shrink-0 select-none"
      aria-label="Desktop Sidebar Navigation"
    >
      {/* Brand Header */}
      <div className="p-6 border-b border-slate-100">
        <Link to="/" className="flex items-center gap-3 group focus:outline-none">
          <div className="p-2.5 bg-brand-600 text-white rounded-xl shadow-xs group-hover:scale-105 transition-transform shrink-0">
            <HeartHandshake className="w-6 h-6" />
          </div>
          <div className="min-w-0">
            <h1 className="font-extrabold text-lg tracking-tight text-slate-900 leading-tight truncate">
              {t("common.appName")}
            </h1>
            <p className="text-xs text-slate-500 truncate leading-snug">
              {t("common.appTagline")}
            </p>
          </div>
        </Link>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 px-4 py-6 space-y-1.5 overflow-y-auto" aria-label="Main Menu">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3.5 px-4 py-3 rounded-xl text-sm font-semibold transition-all touch-target focus:outline-none focus:ring-2 focus:ring-brand-500 ${
                isActive
                  ? "bg-brand-50 text-brand-700 font-bold shadow-xs border border-brand-200/60"
                  : "text-slate-600 hover:text-slate-900 hover:bg-slate-50"
              }`
            }
          >
            {({ isActive }) => (
              <>
                <item.icon
                  className={`w-5 h-5 shrink-0 transition-colors ${
                    isActive ? "text-brand-600" : "text-slate-400 group-hover:text-slate-600"
                  }`}
                />
                <span className="truncate leading-normal">{item.label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Bottom Footer Section: Language Switcher, Settings, Profile */}
      <div className="p-4 border-t border-slate-100 bg-slate-50/50 space-y-3">
        {/* Language Switcher Buttons */}
        <div className="space-y-1.5">
          <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block px-1">
            Language / भाषा / ಭಾಷೆ
          </span>
          <div className="grid grid-cols-3 gap-1 bg-slate-200/70 p-1 rounded-xl border border-slate-200 text-xs font-semibold">
            <button
              type="button"
              onClick={() => changeLanguage("en")}
              className={`py-1.5 px-2 rounded-lg transition-all text-center touch-target ${
                language === "en"
                  ? "bg-white text-brand-700 shadow-xs font-bold"
                  : "text-slate-600 hover:text-slate-900"
              }`}
              title="English"
            >
              EN
            </button>
            <button
              type="button"
              onClick={() => changeLanguage("hi")}
              className={`py-1.5 px-2 rounded-lg transition-all text-center touch-target ${
                language === "hi"
                  ? "bg-white text-brand-700 shadow-xs font-bold"
                  : "text-slate-600 hover:text-slate-900"
              }`}
              title="हिन्दी"
            >
              हिन्दी
            </button>
            <button
              type="button"
              onClick={() => changeLanguage("kn")}
              className={`py-1.5 px-2 rounded-lg transition-all text-center touch-target ${
                language === "kn"
                  ? "bg-white text-brand-700 shadow-xs font-bold"
                  : "text-slate-600 hover:text-slate-900"
              }`}
              title="ಕನ್ನಡ"
            >
              ಕನ್ನಡ
            </button>
          </div>
        </div>

        {/* User Account / Settings Link */}
        {isAuthenticated && (
          <div className="pt-1 flex items-center justify-between border-t border-slate-200/60 text-xs text-slate-600">
            <button
              type="button"
              onClick={() => navigate("/settings")}
              className="flex items-center gap-2 hover:text-slate-900 p-2 rounded-lg hover:bg-slate-100 transition-colors touch-target truncate flex-1 text-left"
              title={t("nav.settings")}
            >
              <Settings className="w-4 h-4 text-slate-500 shrink-0" />
              <div className="truncate">
                <span className="font-semibold block truncate">
                  {isGuest ? t("common.anonymous") : user?.email?.split("@")[0] || "User"}
                </span>
                <span className="text-[10px] text-slate-400 block leading-tight">
                  {t("nav.settings")}
                </span>
              </div>
            </button>
            <button
              type="button"
              onClick={() => {
                logout();
                navigate("/welcome");
              }}
              className="p-2 text-slate-400 hover:text-rose-600 rounded-lg hover:bg-rose-50 transition-colors touch-target shrink-0"
              title="Log Out"
              aria-label="Log Out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </aside>
  );
};

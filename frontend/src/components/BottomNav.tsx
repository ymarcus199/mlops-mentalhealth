import React from "react";
import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";
import { Home, MessageSquareHeart, BookOpen, Smile, Apple, Sparkles } from "lucide-react";

export const BottomNav: React.FC = () => {
  const { t } = useTranslation();

  const navItems = [
    { to: "/", label: t("nav.home"), icon: Home },
    { to: "/chat", label: t("nav.chat"), icon: MessageSquareHeart },
    { to: "/journal", label: t("nav.journal"), icon: BookOpen },
    { to: "/mood", label: t("nav.mood"), icon: Smile },
    { to: "/nutrition", label: t("nav.nutrition"), icon: Apple },
    { to: "/resources", label: t("nav.resources"), icon: Sparkles },
  ];

  return (
    <nav
      className="fixed bottom-0 left-0 right-0 z-30 bg-white/95 backdrop-blur-md border-t border-slate-200 shadow-lg"
      aria-label="Main Navigation"
    >
      <div className="max-w-2xl mx-auto flex items-center justify-around h-16 px-1">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              `flex flex-col items-center justify-center flex-1 h-full py-1 text-[11px] font-medium touch-target transition-colors ${
                isActive
                  ? "text-brand-600 font-bold"
                  : "text-slate-500 hover:text-slate-800"
              }`
            }
          >
            <item.icon className="w-5 h-5 mb-0.5" />
            <span className="truncate max-w-[64px]">{item.label}</span>
          </NavLink>
        ))}
      </div>
    </nav>
  );
};


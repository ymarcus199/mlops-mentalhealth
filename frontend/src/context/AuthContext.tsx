import React, { createContext, useContext, useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { UserRead, TokenResponse } from "../api/types";
import { getMe, updateMe } from "../api/user";
import { loginUser, registerUser, guestLogin } from "../api/auth";

interface AuthContextType {
  token: string | null;
  user: UserRead | null;
  isAuthenticated: boolean;
  isGuest: boolean;
  isLoading: boolean;
  language: "en" | "hi" | "kn";
  login: (email: string, pass: string) => Promise<void>;
  register: (email: string, pass: string, lang?: "en" | "hi" | "kn") => Promise<void>;
  continueAsGuest: (lang?: "en" | "hi" | "kn") => Promise<void>;
  logout: () => void;
  changeLanguage: (lang: "en" | "hi" | "kn") => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { i18n } = useTranslation();
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("mann_saathi_token"));
  const [user, setUser] = useState<UserRead | null>(() => {
    const saved = localStorage.getItem("mann_saathi_user");
    return saved ? JSON.parse(saved) : null;
  });
  const [language, setLanguageState] = useState<"en" | "hi" | "kn">(
    () => (localStorage.getItem("mann_saathi_lang") as "en" | "hi" | "kn") || "en"
  );
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Sync token and user profile on mount
  useEffect(() => {
    async function initAuth() {
      if (token) {
        try {
          const profile = await getMe();
          setUser(profile);
          localStorage.setItem("mann_saathi_user", JSON.stringify(profile));
          if (profile.language && profile.language !== language) {
            setLanguageState(profile.language);
            i18n.changeLanguage(profile.language);
            localStorage.setItem("mann_saathi_lang", profile.language);
          }
        } catch {
          // Token invalid or expired
          logout();
        }
      }
      setIsLoading(false);
    }
    initAuth();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const handleAuthSuccess = async (res: TokenResponse) => {
    localStorage.setItem("mann_saathi_token", res.access_token);
    setToken(res.access_token);
    try {
      const profile = await getMe();
      setUser(profile);
      localStorage.setItem("mann_saathi_user", JSON.stringify(profile));
    } catch {
      // Ignored
    }
  };

  const login = async (email: string, pass: string) => {
    const res = await loginUser(email, pass);
    await handleAuthSuccess(res);
  };

  const register = async (email: string, pass: string, lang: "en" | "hi" | "kn" = language) => {
    const res = await registerUser(email, pass, lang);
    await handleAuthSuccess(res);
  };

  const continueAsGuest = async (lang: "en" | "hi" | "kn" = language) => {
    const res = await guestLogin(lang);
    await handleAuthSuccess(res);
  };

  const logout = () => {
    localStorage.removeItem("mann_saathi_token");
    localStorage.removeItem("mann_saathi_user");
    setToken(null);
    setUser(null);
  };

  const changeLanguage = async (newLang: "en" | "hi" | "kn") => {
    setLanguageState(newLang);
    localStorage.setItem("mann_saathi_lang", newLang);
    await i18n.changeLanguage(newLang);
    if (token) {
      try {
        await updateMe({ language: newLang });
      } catch {
        // Ignored
      }
    }
  };

  const refreshUser = async () => {
    if (token) {
      const profile = await getMe();
      setUser(profile);
      localStorage.setItem("mann_saathi_user", JSON.stringify(profile));
    }
  };

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        isAuthenticated: !!token,
        isGuest: !!user?.is_guest,
        isLoading,
        language,
        login,
        register,
        continueAsGuest,
        logout,
        changeLanguage,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};

import React, { Suspense, lazy, useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { SOSProvider } from "./context/SOSContext";
import { AppShell } from "./components/AppShell";
import { WelcomePage } from "./pages/WelcomePage";

// Lazy-loaded routes for code splitting
const HomePage = lazy(() => import("./pages/HomePage").then((m) => ({ default: m.HomePage })));
const ChatPage = lazy(() => import("./pages/ChatPage").then((m) => ({ default: m.ChatPage })));
const JournalPage = lazy(() =>
  import("./pages/JournalPage").then((m) => ({ default: m.JournalPage }))
);
const MoodPage = lazy(() => import("./pages/MoodPage").then((m) => ({ default: m.MoodPage })));
const NutritionWellnessPage = lazy(() =>
  import("./pages/NutritionWellnessPage").then((m) => ({ default: m.NutritionWellnessPage }))
);
const ResourcesPage = lazy(() =>
  import("./pages/ResourcesPage").then((m) => ({ default: m.ResourcesPage }))
);
const ScreeningPage = lazy(() =>
  import("./pages/ScreeningPage").then((m) => ({ default: m.ScreeningPage }))
);
const SettingsPage = lazy(() =>
  import("./pages/SettingsPage").then((m) => ({ default: m.SettingsPage }))
);

const RouteLoading: React.FC = () => (
  <div className="flex-1 flex items-center justify-center p-8 text-slate-400 text-sm">
    <div className="flex items-center gap-2">
      <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
      <span>Loading...</span>
    </div>
  </div>
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const TitleUpdater: React.FC = () => {
  const { t } = useTranslation();
  useEffect(() => {
    document.title = t("common.appName");
  }, [t]);
  return null;
};

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 text-slate-400 text-sm">
        Loading Sahaay...
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/welcome" replace />;
  }

  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <TitleUpdater />
        <SOSProvider>
          <BrowserRouter>
            <Routes>
              {/* Public Welcome and Consent Gate */}
              <Route path="/welcome" element={<WelcomePage />} />

              {/* Protected Application Routes */}
              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <Suspense fallback={<RouteLoading />}>
                      <AppShell />
                    </Suspense>
                  </ProtectedRoute>
                }
              >
                <Route index element={<HomePage />} />
                <Route path="chat" element={<ChatPage />} />
                <Route path="journal" element={<JournalPage />} />
                <Route path="mood" element={<MoodPage />} />
                <Route path="nutrition" element={<NutritionWellnessPage />} />
                <Route path="resources" element={<ResourcesPage />} />
                <Route path="screening/:type" element={<ScreeningPage />} />
                <Route path="settings" element={<SettingsPage />} />
              </Route>

              {/* Fallback */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </SOSProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
};


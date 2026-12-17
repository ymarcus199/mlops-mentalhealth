import React from "react";
import { Outlet } from "react-router-dom";
import { Header } from "./Header";
import { BottomNav } from "./BottomNav";
import { Sidebar } from "./Sidebar";
import { SOSButton } from "./SOSButton";
import { SOSModal } from "./SOSModal";
import { OfflineBanner } from "./OfflineBanner";

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; error: Error | null }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center p-4 bg-slate-50 text-slate-900 text-center">
          <div className="bg-white p-6 rounded-2xl shadow-sm border border-slate-200 max-w-md w-full">
            <h2 className="text-xl font-bold text-slate-800 mb-2">Something went wrong</h2>
            <p className="text-sm text-slate-600 mb-4">
              We encountered an unexpected issue. Your data remains safe and encrypted.
            </p>
            <button
              onClick={() => window.location.reload()}
              className="px-4 py-2 bg-brand-600 text-white rounded-xl font-semibold touch-target text-sm"
            >
              Refresh Application
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

export const AppShell: React.FC = () => {
  return (
    <ErrorBoundary>
      <div className="min-h-screen bg-slate-50 flex flex-col lg:flex-row antialiased selection:bg-brand-100 selection:text-brand-900">
        <OfflineBanner />

        {/* Mobile Header (Hidden on lg+ desktop) */}
        <div className="lg:hidden">
          <Header />
        </div>

        {/* Desktop Sidebar (Visible on lg+ desktop) */}
        <Sidebar />

        {/* Main Content Area */}
        <div className="flex-1 flex flex-col min-w-0">
          <main className="flex-1 w-full max-w-2xl md:max-w-4xl lg:max-w-[1400px] mx-auto p-4 md:p-6 lg:p-8 pb-28 lg:pb-8">
            <Outlet />
          </main>
        </div>

        {/* Floating SOS Emergency Button & Modal (Always Accessible) */}
        <SOSButton />
        <SOSModal />

        {/* Mobile Bottom Navigation (Hidden on lg+ desktop) */}
        <div className="lg:hidden">
          <BottomNav />
        </div>
      </div>
    </ErrorBoundary>
  );
};

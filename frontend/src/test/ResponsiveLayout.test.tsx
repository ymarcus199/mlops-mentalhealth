import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { AppShell } from "../components/AppShell";
import { Sidebar } from "../components/Sidebar";
import { BottomNav } from "../components/BottomNav";
import { AuthProvider } from "../context/AuthContext";
import { SOSProvider } from "../context/SOSContext";
import "../i18n";

describe("Responsive Layout & Navigation", () => {
  it("renders Desktop Sidebar with all 5 main navigation tabs, brand, and language switcher", () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <SOSProvider>
            <Sidebar />
          </SOSProvider>
        </AuthProvider>
      </BrowserRouter>
    );

    // Sidebar navigation items (exact name match to distinguish from brand tagline)
    expect(screen.getByRole("link", { name: /^Home$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Companion$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Journal$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Mood$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Self-Care$/i })).toBeInTheDocument();

    // Language switcher buttons in sidebar
    expect(screen.getByRole("button", { name: /^EN$/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^हिन्दी$/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^ಕನ್ನಡ$/i })).toBeInTheDocument();
  });

  it("renders Mobile BottomNav with touch-friendly navigation tabs", () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <BottomNav />
        </AuthProvider>
      </BrowserRouter>
    );

    const nav = screen.getByRole("navigation", { name: /Main Navigation/i });
    expect(nav).toBeInTheDocument();

    // All 5 nav links present
    expect(screen.getByRole("link", { name: /^Home$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Companion$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Journal$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Mood$/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^Self-Care$/i })).toBeInTheDocument();
  });

  it("AppShell mounts both Sidebar (desktop lg:flex) and BottomNav (mobile lg:hidden)", () => {
    const { container } = render(
      <BrowserRouter>
        <AuthProvider>
          <SOSProvider>
            <AppShell />
          </SOSProvider>
        </AuthProvider>
      </BrowserRouter>
    );

    // Verify desktop sidebar element has 'hidden lg:flex' classes
    const aside = container.querySelector("aside");
    expect(aside).toBeInTheDocument();
    expect(aside?.className).toContain("hidden");
    expect(aside?.className).toContain("lg:flex");

    // Verify mobile bottom nav element has 'lg:hidden' parent
    const bottomNav = container.querySelector("nav[aria-label='Main Navigation']");
    expect(bottomNav).toBeInTheDocument();
    expect(bottomNav?.parentElement?.className).toContain("lg:hidden");

    // Verify persistent SOS emergency button is rendered
    expect(screen.getByRole("button", { name: /Need help now\?/i })).toBeInTheDocument();
  });
});

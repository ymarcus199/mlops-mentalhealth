import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { WelcomePage } from "../pages/WelcomePage";
import { AuthProvider } from "../context/AuthContext";
import "../i18n";

// Mock API calls
vi.mock("../api/auth", () => ({
  guestLogin: vi.fn().mockResolvedValue({
    access_token: "mock-guest-token",
    token_type: "bearer",
    user_id: "guest-123",
    is_guest: true,
  }),
  loginUser: vi.fn(),
  registerUser: vi.fn(),
}));

vi.mock("../api/user", () => ({
  getMe: vi.fn().mockResolvedValue({
    id: "guest-123",
    email: null,
    is_guest: true,
    language: "en",
    created_at: new Date().toISOString(),
  }),
  updateMe: vi.fn(),
}));

describe("WelcomePage Component & Consent Gate", () => {
  it("renders preface text and consent checkbox", () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <WelcomePage />
        </AuthProvider>
      </BrowserRouter>
    );

    const prefaceMatches = screen.getAllByText(/Hello! I'm your companion/i);
    expect(prefaceMatches.length).toBeGreaterThan(0);
    expect(prefaceMatches[0]).toBeInTheDocument();
    expect(screen.getByRole("checkbox")).not.toBeChecked();
  });

  it("blocks continuing anonymously when consent checkbox is NOT checked", async () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <WelcomePage />
        </AuthProvider>
      </BrowserRouter>
    );

    const guestButton = screen.getByRole("button", { name: /Continue anonymously/i });
    fireEvent.click(guestButton);

    // Consent error message should be displayed
    await waitFor(() => {
      expect(screen.getByText(/Please check the consent box to continue/i)).toBeInTheDocument();
    });
  });

  it("allows continuing anonymously when consent checkbox IS checked", async () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <WelcomePage />
        </AuthProvider>
      </BrowserRouter>
    );

    const checkbox = screen.getByRole("checkbox");
    fireEvent.click(checkbox);
    expect(checkbox).toBeChecked();

    const guestButton = screen.getByRole("button", { name: /Continue anonymously/i });
    await act(async () => {
      fireEvent.click(guestButton);
    });

    // Consent error should NOT appear
    expect(screen.queryByText(/Please check the consent box to continue/i)).not.toBeInTheDocument();
  });
});

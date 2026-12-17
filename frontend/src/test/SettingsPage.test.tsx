import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { SettingsPage } from "../pages/SettingsPage";
import { AuthProvider } from "../context/AuthContext";
import * as userApi from "../api/user";
import "../i18n";

vi.mock("../api/user", () => ({
  exportMyData: vi.fn(),
  deleteMyData: vi.fn(),
  deleteMyAccount: vi.fn(),
  getMe: vi.fn(),
}));

describe("SettingsPage Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(window, "confirm").mockImplementation(() => true);
    vi.spyOn(window, "alert").mockImplementation(() => {});
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  });

  it("renders language switcher and account actions", () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <SettingsPage />
        </AuthProvider>
      </BrowserRouter>
    );

    expect(screen.getByText("Account & Settings")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /English/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /हिन्दी/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /ಕನ್ನಡ/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Download My Data \(JSON\)/i })).toBeInTheDocument();
  });

  it("triggers export data download", async () => {
    vi.mocked(userApi.exportMyData).mockResolvedValueOnce({
      profile: { id: "u-1", email: "test@example.com", language_preference: "en" },
      mood_logs: [],
      journal_entries: [],
      chat_messages: [],
      screening_results: [],
    });

    global.URL.createObjectURL = vi.fn(() => "blob:test");
    global.URL.revokeObjectURL = vi.fn();

    render(
      <BrowserRouter>
        <AuthProvider>
          <SettingsPage />
        </AuthProvider>
      </BrowserRouter>
    );

    const exportBtn = screen.getByRole("button", { name: /Download My Data \(JSON\)/i });
    fireEvent.click(exportBtn);

    await waitFor(() => {
      expect(userApi.exportMyData).toHaveBeenCalled();
      expect(screen.getByText("Data exported successfully!")).toBeInTheDocument();
    });
  });

  it("triggers delete activity data", async () => {
    vi.mocked(userApi.deleteMyData).mockResolvedValueOnce({
      message: "Activity data deleted.",
    });

    render(
      <BrowserRouter>
        <AuthProvider>
          <SettingsPage />
        </AuthProvider>
      </BrowserRouter>
    );

    const deleteBtn = screen.getByRole("button", { name: /Delete Activity Data/i });
    fireEvent.click(deleteBtn);

    await waitFor(() => {
      expect(userApi.deleteMyData).toHaveBeenCalled();
      expect(screen.getByText("Data deleted successfully.")).toBeInTheDocument();
    });
  });
});

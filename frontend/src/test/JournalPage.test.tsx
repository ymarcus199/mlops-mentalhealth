import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { JournalPage } from "../pages/JournalPage";
import * as journalApi from "../api/journal";
import "../i18n";

vi.mock("../api/journal", () => ({
  getJournalEntries: vi.fn(),
  createJournalEntry: vi.fn(),
  deleteJournalEntry: vi.fn(),
}));

describe("JournalPage Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders journal list and write form", async () => {
    vi.mocked(journalApi.getJournalEntries).mockResolvedValueOnce([
      {
        id: "journal-1",
        title: "Test Reflection",
        content: "I felt calm today after meditation.",
        created_at: new Date().toISOString(),
      },
    ]);

    render(
      <BrowserRouter>
        <JournalPage />
      </BrowserRouter>
    );

    expect(screen.getByText("Private Journal")).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Title \(optional\)/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Test Reflection")).toBeInTheDocument();
      expect(screen.getByText("I felt calm today after meditation.")).toBeInTheDocument();
    });
  });

  it("allows creating a new journal entry", async () => {
    vi.mocked(journalApi.getJournalEntries).mockResolvedValueOnce([]);
    vi.mocked(journalApi.createJournalEntry).mockResolvedValueOnce({
      id: "journal-2",
      title: "New Note",
      content: "Deep breathing helped a lot.",
      created_at: new Date().toISOString(),
    });

    render(
      <BrowserRouter>
        <JournalPage />
      </BrowserRouter>
    );

    const titleInput = screen.getByPlaceholderText(/Title \(optional\)/i);
    const contentInput = screen.getByPlaceholderText(/What happened today\?/i);
    const saveButton = screen.getByRole("button", { name: /Save Reflection/i });

    fireEvent.change(titleInput, { target: { value: "New Note" } });
    fireEvent.change(contentInput, { target: { value: "Deep breathing helped a lot." } });
    fireEvent.click(saveButton);

    await waitFor(() => {
      expect(journalApi.createJournalEntry).toHaveBeenCalledWith({
        title: "New Note",
        content: "Deep breathing helped a lot.",
      });
      const noteMatches = screen.getAllByText("New Note");
      expect(noteMatches.length).toBeGreaterThan(0);
      expect(noteMatches[0]).toBeInTheDocument();

      const contentMatches = screen.getAllByText("Deep breathing helped a lot.");
      expect(contentMatches.length).toBeGreaterThan(0);
      expect(contentMatches[0]).toBeInTheDocument();
    });
  });
});

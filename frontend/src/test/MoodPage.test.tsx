import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { MoodPage } from "../pages/MoodPage";
import { AuthProvider } from "../context/AuthContext";
import "../i18n";

vi.mock("../api/mood", () => ({
  getMoodEntries: vi.fn().mockResolvedValue([
    {
      id: "m-1",
      score: 4,
      emotion_tags: ["Calm", "Hopeful"],
      note: "Studied well",
      source: "manual",
      created_at: new Date().toISOString(),
    },
  ]),
  getMoodSummary: vi.fn().mockResolvedValue({
    weekly_average: 4.0,
    total_entries: 1,
    best_day: "Monday",
    worst_day: "Sunday",
    trend: "up",
    current_streak: 1,
    insights: ["Steady emotional balance"],
  }),
  createMoodEntry: vi.fn().mockResolvedValue({
    id: "m-2",
    score: 5,
    emotion_tags: ["Energetic"],
    note: "Feeling great today!",
    source: "manual",
    created_at: new Date().toISOString(),
  }),
  deleteMoodEntry: vi.fn().mockResolvedValue({ message: "Deleted" }),
}));

describe("MoodPage Component", () => {
  it("renders 5 mood levels and emotion tags", async () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <MoodPage />
        </AuthProvider>
      </BrowserRouter>
    );

    expect(screen.getByText(/Log Your Mood/i)).toBeInTheDocument();
    expect(screen.getByText("Awful")).toBeInTheDocument();
    expect(screen.getByText("Great")).toBeInTheDocument();
    expect(screen.getByText("Calm")).toBeInTheDocument();
  });

  it("allows selecting score and emotion tags to record mood", async () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <MoodPage />
        </AuthProvider>
      </BrowserRouter>
    );

    // Select Great (score 5)
    fireEvent.click(screen.getByText("Great"));

    // Select tag
    fireEvent.click(screen.getByText("Energetic"));

    // Submit
    const saveBtn = screen.getByRole("button", { name: /Record Mood/i });
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(screen.getByText(/Mood logged successfully!/i)).toBeInTheDocument();
    });
  });
});

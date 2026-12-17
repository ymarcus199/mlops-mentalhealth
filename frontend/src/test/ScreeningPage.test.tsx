import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { ScreeningPage } from "../pages/ScreeningPage";
import { SOSProvider, useSOS } from "../context/SOSContext";
import { AuthProvider } from "../context/AuthContext";
import * as screeningApi from "../api/screening";
import "../i18n";

vi.mock("../api/screening", () => ({
  getScreeningQuestions: vi.fn(),
  submitScreening: vi.fn(),
}));

describe("ScreeningPage Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  const mockQuestionnaire = {
    type: "phq9" as const,
    title: "PHQ-9",
    description: "Over the last 2 weeks...",
    questions: [
      {
        index: 1,
        text: "Little interest or pleasure in doing things",
        options: [
          { text: "Not at all", score: 0 },
          { text: "Several days", score: 1 },
          { text: "More than half the days", score: 2 },
          { text: "Nearly every day", score: 3 },
        ],
      },
      {
        index: 2,
        text: "Feeling down, depressed, or hopeless",
        options: [
          { text: "Not at all", score: 0 },
          { text: "Several days", score: 1 },
          { text: "More than half the days", score: 2 },
          { text: "Nearly every day", score: 3 },
        ],
      },
    ],
    needs_native_review: false,
  };

  it("renders questionnaire and advances questions on option select", async () => {
    vi.mocked(screeningApi.getScreeningQuestions).mockResolvedValueOnce(mockQuestionnaire);
    vi.mocked(screeningApi.submitScreening).mockResolvedValueOnce({
      id: "res-1",
      type: "phq9",
      total: 1,
      severity_label: "Minimal",
      answers: [0, 1],
      item9_flag: false,
      interpretation: "Scores in this range suggest minimal signs of depression.",
      next_steps: [],
      sos: null,
      created_at: new Date().toISOString(),
    });

    render(
      <BrowserRouter>
        <AuthProvider>
          <SOSProvider>
            <ScreeningPage />
          </SOSProvider>
        </AuthProvider>
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Little interest or pleasure in doing things")).toBeInTheDocument();
    });

    // Select "Not at all" for question 1
    const option1 = screen.getAllByRole("button", { name: /Not at all/i })[0];
    fireEvent.click(option1);

    // Should now be on question 2
    await waitFor(() => {
      expect(screen.getByText("Feeling down, depressed, or hopeless")).toBeInTheDocument();
    });

    // Select "Several days" for question 2 (last question -> submits)
    const option2 = screen.getByRole("button", { name: /Several days/i });
    fireEvent.click(option2);

    await waitFor(() => {
      expect(screeningApi.submitScreening).toHaveBeenCalledWith("phq9", [0, 1]);
      expect(screen.getByText("Minimal")).toBeInTheDocument();
      expect(screen.getByText(/Score:\s*1/i)).toBeInTheDocument();
    });
  });

  it("triggers openSOS when item9_flag is true", async () => {
    vi.mocked(screeningApi.getScreeningQuestions).mockResolvedValueOnce({
      ...mockQuestionnaire,
      questions: [mockQuestionnaire.questions[0]], // single question for fast test
    });

    vi.mocked(screeningApi.submitScreening).mockResolvedValueOnce({
      id: "res-2",
      type: "phq9",
      total: 2,
      severity_label: "Mild",
      answers: [2],
      item9_flag: true,
      interpretation: "Support is available right now.",
      next_steps: [],
      sos: null,
      created_at: new Date().toISOString(),
    });

    let sosActive = false;
    const TestConsumer = () => {
      const { isOpen } = useSOS();
      sosActive = isOpen;
      return <div>SOS Active: {isOpen ? "YES" : "NO"}</div>;
    };

    render(
      <BrowserRouter>
        <AuthProvider>
          <SOSProvider>
            <TestConsumer />
            <ScreeningPage />
          </SOSProvider>
        </AuthProvider>
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Little interest or pleasure in doing things")).toBeInTheDocument();
    });

    const option = screen.getByRole("button", { name: /More than half the days/i });
    fireEvent.click(option);

    await waitFor(() => {
      expect(screen.getByText("SOS Active: YES")).toBeInTheDocument();
      expect(sosActive).toBe(true);
    });
  });
});

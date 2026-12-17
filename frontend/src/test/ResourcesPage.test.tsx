import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { ResourcesPage } from "../pages/ResourcesPage";
import { AuthProvider } from "../context/AuthContext";
import * as resourcesApi from "../api/resources";
import "../i18n";

vi.mock("../api/resources", () => ({
  getResources: vi.fn(),
}));

describe("ResourcesPage Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  const mockResources = [
    {
      id: "box-breathing",
      title: "Box Breathing Technique",
      category: "breathing",
      body: "Calm your nervous system in 4 equal parts.",
      steps: ["Inhale 4s", "Hold 4s", "Exhale 4s", "Hold 4s"],
      url: null,
    },
    {
      id: "sleep-hygiene",
      title: "Healthy Sleep Habits",
      category: "sleep",
      body: "Improve rest for memory consolidation.",
      steps: ["No screens 1hr before bed"],
      url: "https://example.com/sleep",
    },
  ];

  it("renders assessments cards and resource items", async () => {
    vi.mocked(resourcesApi.getResources).mockResolvedValueOnce(mockResources);

    render(
      <BrowserRouter>
        <AuthProvider>
          <ResourcesPage />
        </AuthProvider>
      </BrowserRouter>
    );

    expect(screen.getByText("Self-Care & Resources")).toBeInTheDocument();
    expect(screen.getByText("PHQ-9 Depression Screener")).toBeInTheDocument();
    expect(screen.getByText("GAD-7 Anxiety Screener")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Box Breathing Technique")).toBeInTheDocument();
      expect(screen.getByText("Healthy Sleep Habits")).toBeInTheDocument();
    });
  });

  it("expands resource details when clicked", async () => {
    vi.mocked(resourcesApi.getResources).mockResolvedValueOnce(mockResources);

    render(
      <BrowserRouter>
        <AuthProvider>
          <ResourcesPage />
        </AuthProvider>
      </BrowserRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Box Breathing Technique")).toBeInTheDocument();
    });

    // Click to expand
    fireEvent.click(screen.getByText("Box Breathing Technique"));

    await waitFor(() => {
      expect(screen.getByText("Inhale 4s")).toBeInTheDocument();
    });
  });
});

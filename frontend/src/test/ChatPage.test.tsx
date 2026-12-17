import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { ChatPage } from "../pages/ChatPage";
import { AuthProvider } from "../context/AuthContext";
import { SOSProvider, useSOS } from "../context/SOSContext";
import "../i18n";

vi.mock("../api/chat", () => ({
  getChatHistory: vi.fn().mockResolvedValue([]),
  sendChatMessage: vi.fn().mockResolvedValue({
    reply: "I hear how challenging things have been for you. Take a slow breath.",
    session_id: "sess-1",
    language: "en",
    distress_level: "mild",
    emotions: ["anxious"],
    crisis: false,
    sos: null,
    suggested_resources: [{ id: "box-breathing", title: "Box Breathing", category: "Breathing" }],
    suggest_mood_entry: true,
  }),
  clearChatHistory: vi.fn().mockResolvedValue({ message: "Cleared" }),
}));

describe("ChatPage Component", () => {
  it("renders input, send button, and disclaimer", () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <SOSProvider>
            <ChatPage />
          </SOSProvider>
        </AuthProvider>
      </BrowserRouter>
    );

    expect(screen.getByPlaceholderText(/Type your thoughts here/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Send/i })).toBeInTheDocument();
    expect(screen.getByText(/Sahaay is an AI companion designed for student wellbeing/i)).toBeInTheDocument();
  });

  it("sends user message and displays assistant reply and mood chip", async () => {
    render(
      <BrowserRouter>
        <AuthProvider>
          <SOSProvider>
            <ChatPage />
          </SOSProvider>
        </AuthProvider>
      </BrowserRouter>
    );

    // Wait for initial history fetch to settle
    await waitFor(() => {
      expect(screen.getByPlaceholderText(/Type your thoughts here/i)).toBeInTheDocument();
    });

    const input = screen.getByPlaceholderText(/Type your thoughts here/i);
    fireEvent.change(input, { target: { value: "I have exams tomorrow and feel stressed" } });

    const sendBtn = screen.getByRole("button", { name: /Send/i });
    fireEvent.click(sendBtn);

    // Verify user message appears
    await waitFor(() => {
      expect(screen.getByText("I have exams tomorrow and feel stressed")).toBeInTheDocument();
    });

    // Verify assistant reply appears
    await waitFor(() => {
      expect(
        screen.getByText(/I hear how challenging things have been for you/i)
      ).toBeInTheDocument();
    });

    // Verify suggested resource chip appears
    const resourceChips = screen.getAllByText("Box Breathing");
    expect(resourceChips.length).toBeGreaterThan(0);
    expect(resourceChips[0]).toBeInTheDocument();
    // Verify "Log this mood?" chip appears
    expect(screen.getByText(/Would you like to log this emotional check-in/i)).toBeInTheDocument();
  });

  it("strictly opens SOS modal when severe crisis message is sent (Tier 3)", async () => {
    let sosOpened = false;

    render(
      <BrowserRouter>
        <AuthProvider>
          <SOSProvider>
            <ChatPage />
            <SOSModalConsumer onState={(open) => { sosOpened = open; }} />
          </SOSProvider>
        </AuthProvider>
      </BrowserRouter>
    );

    const input = screen.getByPlaceholderText(/Type your thoughts here/i);
    fireEvent.change(input, {
      target: { value: "I feel completely hopeless and I can't take this anymore." },
    });

    const sendBtn = screen.getByRole("button", { name: /Send/i });
    fireEvent.click(sendBtn);

    // Verify SOS modal triggers open
    await waitFor(() => {
      expect(sosOpened).toBe(true);
    });
  });

  it("does NOT open SOS modal for low distress requests (Tier 1)", async () => {
    let sosOpened = false;

    render(
      <BrowserRouter>
        <AuthProvider>
          <SOSProvider>
            <ChatPage />
            <SOSModalConsumer onState={(open) => { sosOpened = open; }} />
          </SOSProvider>
        </AuthProvider>
      </BrowserRouter>
    );

    const input = screen.getByPlaceholderText(/Type your thoughts here/i);
    fireEvent.change(input, {
      target: { value: "I'm tired from my work tell me something to cheer me up" },
    });

    const sendBtn = screen.getByRole("button", { name: /Send/i });
    fireEvent.click(sendBtn);

    // Verify user message appears and SOS remains closed
    await waitFor(() => {
      expect(screen.getByText("I'm tired from my work tell me something to cheer me up")).toBeInTheDocument();
    });
    expect(sosOpened).toBe(false);
  });
});

function SOSModalConsumer({ onState }: { onState: (isOpen: boolean) => void }) {
  const { isOpen } = useSOS();
  onState(isOpen);
  return null;
}

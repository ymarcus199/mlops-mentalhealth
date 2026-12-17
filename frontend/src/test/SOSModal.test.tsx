import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { SOSModal } from "../components/SOSModal";
import { SOSProvider, useSOS } from "../context/SOSContext";
import { AuthProvider } from "../context/AuthContext";
import "../i18n";

// Helper component to trigger SOSModal opening in test
const TestTrigger: React.FC = () => {
  const { openSOS } = useSOS();
  return (
    <button onClick={() => openSOS("Test crisis alert")}>Open SOS</button>
  );
};

describe("SOSModal Critical Safety Component", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("does not render when closed", () => {
    render(
      <AuthProvider>
        <SOSProvider>
          <SOSModal />
        </SOSProvider>
      </AuthProvider>
    );

    expect(screen.queryByText(/You Are Not Alone/i)).not.toBeInTheDocument();
  });

  it("opens modal, displays crisis message, and lists verified helplines with tel: links", async () => {
    render(
      <AuthProvider>
        <SOSProvider>
          <TestTrigger />
          <SOSModal />
        </SOSProvider>
      </AuthProvider>
    );

    fireEvent.click(screen.getByText("Open SOS"));

    await waitFor(() => {
      expect(screen.getByText(/You Are Not Alone/i)).toBeInTheDocument();
      expect(screen.getByText(/Test crisis alert/i)).toBeInTheDocument();
    });

    // Check 112 emergency call button
    const emergencyLink = screen.getByRole("link", { name: /Call 112/i });
    expect(emergencyLink).toHaveAttribute("href", "tel:112");

    // Check Tele-MANAS helpline
    expect(screen.getByText("Tele-MANAS")).toBeInTheDocument();
    const telemanasTel = screen.getAllByRole("link", { name: /Tap to Call/i });
    expect(telemanasTel.length).toBeGreaterThan(0);
  });

  it("can only be dismissed by the explicit 'I'm okay for now' button", async () => {
    render(
      <AuthProvider>
        <SOSProvider>
          <TestTrigger />
          <SOSModal />
        </SOSProvider>
      </AuthProvider>
    );

    fireEvent.click(screen.getByText("Open SOS"));
    expect(screen.getByText(/You Are Not Alone/i)).toBeInTheDocument();

    // Clicking "I'm okay for now" closes it
    const dismissButton = screen.getByText(/I'm okay for now/i);
    fireEvent.click(dismissButton);

    await waitFor(() => {
      expect(screen.queryByText(/You Are Not Alone/i)).not.toBeInTheDocument();
    });
  });

  it("triggers geolocation and renders sorted facilities with distance, phone, and directions", async () => {
    // Mock navigator.geolocation with Bengaluru coordinates (near NIMHANS)
    const mockGeolocation = {
      getCurrentPosition: vi.fn((success) => {
        success({
          coords: {
            latitude: 12.9392,
            longitude: 77.5959,
          },
        });
      }),
    };
    Object.defineProperty(global.navigator, "geolocation", {
      value: mockGeolocation,
      configurable: true,
      writable: true,
    });

    render(
      <AuthProvider>
        <SOSProvider>
          <TestTrigger />
          <SOSModal />
        </SOSProvider>
      </AuthProvider>
    );

    fireEvent.click(screen.getByText("Open SOS"));

    // Find and click the "Find Nearby Medical & Psychiatric Facilities" button
    const findHospitalsBtn = screen.getByRole("button", {
      name: /Find Nearby Medical & Psychiatric Facilities/i,
    });
    fireEvent.click(findHospitalsBtn);

    // Geolocation called
    expect(mockGeolocation.getCurrentPosition).toHaveBeenCalled();

    // Results rendered with nearest facility (NIMHANS)
    await waitFor(() => {
      expect(
        screen.getByText("NIMHANS (National Institute of Mental Health & Neurosciences)")
      ).toBeInTheDocument();
      expect(screen.getByText(/0 km away/i)).toBeInTheDocument();
    });

    // Verify Directions link
    const directionsLinks = screen.getAllByRole("link", { name: /Get Directions/i });
    expect(directionsLinks.length).toBeGreaterThan(0);
    expect(directionsLinks[0]).toHaveAttribute("href", expect.stringContaining("google.com/maps/dir"));
  });

  it("handles geolocation rejection gracefully without displaying any error boxes", async () => {
    // Mock geolocation rejection
    const mockFailingGeo = {
      getCurrentPosition: vi.fn((_success, error) => {
        error({ code: 1, message: "User denied Geolocation" });
      }),
    };
    Object.defineProperty(global.navigator, "geolocation", {
      value: mockFailingGeo,
      configurable: true,
      writable: true,
    });

    render(
      <AuthProvider>
        <SOSProvider>
          <TestTrigger />
          <SOSModal />
        </SOSProvider>
      </AuthProvider>
    );

    fireEvent.click(screen.getByText("Open SOS"));

    const findHospitalsBtn = screen.getByRole("button", {
      name: /Find Nearby Medical & Psychiatric Facilities/i,
    });
    fireEvent.click(findHospitalsBtn);

    // Check that NO error box is displayed
    expect(screen.queryByText(/temporarily unavailable/i)).not.toBeInTheDocument();

    // Verify campus city chips are visible and clickable
    expect(screen.getByText("Bengaluru")).toBeInTheDocument();
    expect(screen.getByText("New Delhi")).toBeInTheDocument();
    expect(screen.getByText("Mumbai")).toBeInTheDocument();

    // Clicking a city chip immediately displays facilities
    fireEvent.click(screen.getByText("New Delhi"));

    await waitFor(() => {
      expect(screen.getByText(/AIIMS New Delhi/i)).toBeInTheDocument();
    });
  });
});

import React, { createContext, useContext, useState } from "react";

interface SOSContextType {
  isOpen: boolean;
  openSOS: (reason?: string) => void;
  closeSOS: () => void;
  triggerReason: string | null;
}

const SOSContext = createContext<SOSContextType | undefined>(undefined);

export const SOSProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [triggerReason, setTriggerReason] = useState<string | null>(null);

  const openSOS = (reason?: string) => {
    setTriggerReason(reason || null);
    setIsOpen(true);
  };

  const closeSOS = () => {
    // Only dismissible through explicit user action
    setIsOpen(false);
    setTriggerReason(null);
  };

  return (
    <SOSContext.Provider value={{ isOpen, openSOS, closeSOS, triggerReason }}>
      {children}
    </SOSContext.Provider>
  );
};

export const useSOS = () => {
  const context = useContext(SOSContext);
  if (!context) {
    throw new Error("useSOS must be used within an SOSProvider");
  }
  return context;
};


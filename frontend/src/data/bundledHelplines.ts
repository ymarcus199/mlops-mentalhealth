export interface BundledHelpline {
  name: string;
  number: string;
  tel_link: string;
  hours: Record<string, string>;
  languages: Record<string, string>;
  description: Record<string, string>;
  last_verified: string;
}

export const BUNDLED_HELPLINES: BundledHelpline[] = [
  {
    name: "Tele-MANAS",
    number: "14416",
    tel_link: "tel:14416",
    hours: {
      en: "24/7",
      hi: "24/7 (दिन-रात)",
      kn: "24/7 (ದಿನದ 24 ಗಂಟೆ)",
    },
    languages: {
      en: "Multi-language (20+ Indian languages)",
      hi: "बहुभाषी (20 से अधिक भारतीय भाषाएं)",
      kn: "ಬಹುಭಾಷಾ (20 ಕ್ಕೂ ಹೆಚ್ಚು ಭಾರತೀಯ ಭಾಷೆಗಳು)",
    },
    description: {
      en: "Government of India national digital mental health helpline offering free, confidential psychological support.",
      hi: "भारत सरकार की राष्ट्रीय मानसिक स्वास्थ्य हेल्पलाइन, 24/7 मुफ्त और गोपनीय सहायता प्रदान करती है।",
      kn: "ಭಾರತ ಸರ್ಕಾರದ ರಾಷ್ಟ್ರೀಯ ಮಾನಸಿಕ ಆರೋಗ್ಯ ಸಹಾಯವಾಣಿ, ಉಚಿತ ಮತ್ತು ಗೌಪ್ಯ ಸಮಾಲೋಚನೆ ನೀಡುತ್ತದೆ.",
    },
    last_verified: "2026-11-10",
  },
  {
    name: "KIRAN",
    number: "1800-599-0019",
    tel_link: "tel:18005990019",
    hours: {
      en: "24/7",
      hi: "24/7 (दिन-रात)",
      kn: "24/7 (ದಿನದ 24 ಗಂಟೆ)",
    },
    languages: {
      en: "13 languages",
      hi: "13 भाषाएं",
      kn: "13 ಭಾಷೆಗಳು",
    },
    description: {
      en: "Government of India 24/7 toll-free mental health rehabilitation helpline.",
      hi: "भारत सरकार की 24/7 टोल-फ्री मानसिक स्वास्थ्य पुनर्वास हेल्पलाइन।",
      kn: "ಭಾರತ ಸರ್ಕಾರದ 24/7 ಉಚಿತ ಮಾನಸಿಕ ಆರೋಗ್ಯ ಪುನರ್ವಸತಿ ಸಹಾಯವಾಣಿ.",
    },
    last_verified: "2026-11-10",
  },
  {
    name: "iCall (TISS)",
    number: "9152987821",
    tel_link: "tel:9152987821",
    hours: {
      en: "check timings; typically Mon-Sat daytime",
      hi: "समय जांचें; सामान्यतः सोमवार-शनिवार दिन में",
      kn: "ಸಮಯ ಪರಿಶೀಲಿಸಿ; ಸಾಮಾನ್ಯವಾಗಿ ಸೋಮವಾರ-ಶನಿವಾರ ಹಗಲು ವೇಳೆ",
    },
    languages: {
      en: "English, Hindi, Marathi",
      hi: "अंग्रेजी, हिंदी, मराठी",
      kn: "ಇಂಗ್ಲಿಷ್, ಹಿಂದಿ, ಮರಾಠಿ",
    },
    description: {
      en: "Psychosocial counselling helpline run by Tata Institute of Social Sciences.",
      hi: "टाटा इंस्टीट्यूट ऑफ सोशल साइंसेज (TISS) द्वारा संचालित मनोसामाजिक परामर्श सेवा।",
      kn: "ಟಾಟಾ ಇನ್‌ಸ್ಟಿಟ್ಯೂಟ್ ಆಫ್ ಸೋಷಿಯಲ್ ಸೈನ್ಸಸ್ (TISS) ವತಿಯಿಂದ ನಡೆಸಲ್ಪಡುವ ಮನೋಸಾಮಾಜಿಕ ಸಮಾಲೋಚನೆ.",
    },
    last_verified: "2026-11-10",
  },
  {
    name: "Vandrevala Foundation",
    number: "9999 666 555",
    tel_link: "tel:9999666555",
    hours: {
      en: "24/7",
      hi: "24/7 (दिन-रात)",
      kn: "24/7 (ದಿನದ 24 ಗಂಟೆ)",
    },
    languages: {
      en: "Multi-language",
      hi: "बहुभाषी",
      kn: "ಬಹುಭಾಷಾ",
    },
    description: {
      en: "Free, confidential 24/7 mental health crisis and emotional support helpline.",
      hi: "निःशुल्क, पूरी तरह गोपनीय 24/7 मानसिक स्वास्थ्य संकट और भावनात्मक सहायता हेल्पलाइन।",
      kn: "ಉಚಿತ, ಸಂಪೂರ್ಣ ಗೌಪ್ಯ 24/7 ಮಾನಸಿಕ ಆರೋಗ್ಯ ಬಿಕ್ಕಟ್ಟು ಮತ್ತು ಭಾವನಾತ್ಮಕ ಬೆಂಬಲ ಸಹಾಯವಾಣಿ.",
    },
    last_verified: "2026-11-10",
  },
  {
    name: "NIMHANS helpline (Bengaluru)",
    number: "080-46110007",
    tel_link: "tel:08046110007",
    hours: {
      en: "24/7",
      hi: "24/7 (दिन-रात)",
      kn: "24/7 (ದಿನದ 24 ಗಂಟೆ)",
    },
    languages: {
      en: "English, Hindi, Kannada, and other Indian languages",
      hi: "अंग्रेजी, हिंदी, कन्नड़ और अन्य भारतीय भाषाएं",
      kn: "ಇಂಗ್ಲಿಷ್, ಹಿಂದಿ, ಕನ್ನಡ ಮತ್ತು ಇತರ ಭಾರತೀಯ ಭಾಷೆಗಳು",
    },
    description: {
      en: "National Institute of Mental Health and Neurosciences psychosocial support helpline.",
      hi: "राष्ट्रीय मानसिक स्वास्थ्य एवं तंत्रिका विज्ञान संस्थान (NIMHANS) की मनोसामाजिक सहायता हेल्पलाइन।",
      kn: "ರಾಷ್ಟ್ರೀಯ ಮಾನಸಿಕ ಆರೋಗ್ಯ ಮತ್ತು ನರವಿಜ್ಞಾನ ಸಂಸ್ಥೆ (NIMHANS) ಯ ಮನೋಸಾಮಾಜಿಕ ಸಹಾಯವಾಣಿ.",
    },
    last_verified: "2026-11-10",
  },
  {
    name: "Emergency (police/ambulance)",
    number: "112",
    tel_link: "tel:112",
    hours: {
      en: "24/7",
      hi: "24/7 (दिन-रात)",
      kn: "24/7 (ದಿನದ 24 ಗಂಟೆ)",
    },
    languages: {
      en: "All",
      hi: "सभी",
      kn: "ಎಲ್ಲಾ",
    },
    description: {
      en: "National unified emergency helpline number across India for immediate police, medical, and fire emergencies.",
      hi: "पुलिस, चिकित्सा और आपातकालीन सेवाओं के लिए भारत का राष्ट्रीय एकीकृत आपातकालीन नंबर।",
      kn: "ಪೊಲೀಸ್, ವೈದ್ಯಕೀಯ ಮತ್ತು ತುರ್ತು ಸೇವೆಗಳಿಗಾಗಿ ಭಾರತದ ರಾಷ್ಟ್ರೀಯ ಏಕೀಕೃತ ತುರ್ತು ಸಹಾಯವಾಣಿ ಸಂಖ್ಯೆ.",
    },
    last_verified: "2026-11-10",
  },
];


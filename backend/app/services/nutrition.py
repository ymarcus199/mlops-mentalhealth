"""Curated Mood-Based Nutrition & Food Recovery catalog and localized feedback service."""

from __future__ import annotations

from typing import Any

SUPPORTED_LANGS = ("en", "hi", "kn")
SUPPORTED_MOODS = ("stressed", "low", "anxious", "tired")

MOOD_LABELS: dict[str, dict[str, str]] = {
    "stressed": {"en": "Stressed", "hi": "तनावग्रस्त", "kn": "ಒತ್ತಡದಲ್ಲಿದೆ"},
    "low": {"en": "Feeling Low", "hi": "उदास / कम ऊर्जा", "kn": "ಮನಸ್ಸು ಕುಗ್ಗಿದೆ"},
    "anxious": {"en": "Anxious", "hi": "चिंतित / घबराहट", "kn": "ಆತಂಕದಲ್ಲಿದೆ"},
    "tired": {"en": "Tired / Drained", "hi": "थकान / सुस्ती", "kn": "ದಣಿದಿದೆ"},
}

CATEGORY_LABELS: dict[str, dict[str, str]] = {
    "Fruit": {"en": "Fruit", "hi": "फल", "kn": "ಹಣ್ಣು"},
    "Vegetable": {"en": "Vegetable", "hi": "सब्ज़ी", "kn": "ತರಕಾರಿ"},
    "Nuts & Seeds": {"en": "Nuts & Seeds", "hi": "मेवे और बीज", "kn": "ಬೀಜಗಳು ಮತ್ತು ನಟ್ಸ್"},
    "Whole Grain": {"en": "Whole Grain", "hi": "साबुत अनाज", "kn": "ಸಂಪೂರ್ಣ ಧಾನ್ಯ"},
    "Dairy/Probiotic": {"en": "Dairy / Probiotic", "hi": "दही / प्रोबायोटिक", "kn": "ಮೊಸರು / ಪ್ರೋಬಯಾಟಿಕ್"},
    "Drink": {"en": "Drink", "hi": "पेय", "kn": "ಪಾನೀಯ"},
    "Snack": {"en": "Snack", "hi": "स्नैक", "kn": "ತಿಂಡಿ"},
    "Fruit/Vegetable": {"en": "Fruit / Vegetable", "hi": "फल / सब्ज़ी", "kn": "ಹಣ್ಣು / ತರಕಾರಿ"},
}

DISCLAIMERS: dict[str, str] = {
    "en": (
        "Wellness Note: Nutritious fruits, vegetables, and whole foods gently support mood "
        "recovery and daily energy alongside—not as a replacement for—professional mental "
        "health care or medical advice."
    ),
    "hi": (
        "स्वास्थ्य सूचना: पौष्टिक फल, सब्ज़ियाँ और संतुलित आहार दैनिक ऊर्जा और मूड की "
        "बेहतरी में सहायक होते हैं, लेकिन ये पेशेवर मानसिक स्वास्थ्य देखभाल या चिकित्सीय "
        "परामर्श का विकल्प नहीं हैं।"
    ),
    "kn": (
        "ಆರೋಗ್ಯ ಸೂಚನೆ: ಪೌಷ್ಟಿಕ ಹಣ್ಣುಗಳು, ತರಕಾರಿಗಳು ಮತ್ತು ಆರೋಗ್ಯಕರ ಆಹಾರವು ದಿನನಿತ್ಯದ "
        "ಮನಸ್ಥಿತಿ ಚೇತರಿಕೆ ಮತ್ತು ಶಕ್ತಿಗೆ ಪೂರಕವಾಗಿವೆ, ಆದರೆ ಇವು ವೃತ್ತಿಪರ ಮಾನಸಿಕ ಆರೋಗ್ಯ "
        "ಚಿಕಿತ್ಸೆ ಅಥವಾ ವೈದ್ಯಕೀಯ ಸಲಹೆಗೆ ಬದಲಿಯಲ್ಲ."
    ),
}

CATALOG: list[dict[str, Any]] = [
    # --- STRESSED ---
    {
        "id": "stressed_oranges_guava",
        "mood": "stressed",
        "category": "Fruit",
        "emoji": "🍊",
        "name": {
            "en": "Oranges & Guava",
            "hi": "संतरा और अमरूद",
            "kn": "ಕಿತ್ತಳೆ ಮತ್ತು ಸೀಬೆಹಣ್ಣು",
        },
        "nutrients": {
            "en": "Vitamin C & Natural Fiber",
            "hi": "विटामिन C और प्राकृतिक फाइबर",
            "kn": "ವಿಟಮಿನ್ C ಮತ್ತು ನೈಸರ್ಗಿಕ ನಾರು",
        },
        "benefit": {
            "en": "Helps lower stress hormone cortisol and fight physical and mental fatigue.",
            "hi": "तनाव हार्मोन कोर्टिसोल को कम करने और थकान से लड़ने में मदद करता है।",
            "kn": "ಒತ್ತಡದ ಹಾರ್ಮೋನ್ ಕಾರ್ಟಿಸೋಲ್ ಕಡಿಮೆ ಮಾಡಲು ಮತ್ತು ದಣಿವನ್ನು ತಗ್ಗಿಸಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Keep a whole guava or peeled orange slices on your study desk instead of sugary snacks.",
            "hi": "पढ़ाई की मेज़ पर मीठे स्नैक्स की जगह एक अमरूद या संतरे की फांकें रखें।",
            "kn": "ಓದುವ ಮೇಜಿನ ಬಳಿ ಸಿಹಿ ತಿಂಡಿಗಳ ಬದಲು ಒಂದು ಸೀಬೆಹಣ್ಣು ಅಥವಾ ಕಿತ್ತಳೆ ತೊಳೆಗಳನ್ನು ಇಟ್ಟುಕೊಳ್ಳಿ.",
        },
    },
    {
        "id": "stressed_spinach_palak",
        "mood": "stressed",
        "category": "Vegetable",
        "emoji": "🥬",
        "name": {
            "en": "Spinach / Palak",
            "hi": "पालक",
            "kn": "ಪಾಲಕ್ ಸೊಪ್ಪು",
        },
        "nutrients": {
            "en": "Magnesium & Folate",
            "hi": "मैग्नीशियम और फोलेट",
            "kn": "ಮೆಗ್ನೀಷಿಯಂ ಮತ್ತು ಫೋಲೇಟ್",
        },
        "benefit": {
            "en": "Supports nervous system relaxation and helps ease muscle tension during heavy deadlines.",
            "hi": "तंत्रिका तंत्र को शांत रखने और तनाव के दौरान शरीर की जकड़न कम करने में सहायक है।",
            "kn": "ನರಮಂಡಲವನ್ನು ಶಾಂತಗೊಳಿಸಲು ಮತ್ತು ಒತ್ತಡದ ಸಮಯದಲ್ಲಿ ಸ್ನಾಯುಗಳ ಬಿಗಿತವನ್ನು ಕಡಿಮೆ ಮಾಡಲು ನೆರವಾಗುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Add a handful of palak to hot dal, khichdi, or an evening omelette in under 5 minutes.",
            "hi": "5 मिनट में गरम दाल, खिचड़ी या ऑमलेट में मुट्ठी भर पालक मिला लें।",
            "kn": "ಬಿಸಿ ಬೇಳೆ ಸಾರು, ಕಿಚಡಿ ಅಥವಾ ಆಮ್ಲೆಟ್‌ಗೆ ಸ್ವಲ್ಪ ಪಾಲಕ್ ಸೊಪ್ಪನ್ನು ಸೇರಿಸಿ ಸೇವಿಸಿ.",
        },
    },
    {
        "id": "stressed_amla",
        "mood": "stressed",
        "category": "Fruit",
        "emoji": "🍏",
        "name": {
            "en": "Amla / Indian Gooseberry",
            "hi": "आँवला",
            "kn": "ನೆಲ್ಲಿಕಾಯಿ (ಆಮ್ಲಾ)",
        },
        "nutrients": {
            "en": "Antioxidants & Vitamin C",
            "hi": "एंटीऑक्सीडेंट्स और विटामिन C",
            "kn": "ಆಂಟಿಆಕ್ಸಿಡೆಂಟ್‌ಗಳು ಮತ್ತು ವಿಟಮಿನ್ C",
        },
        "benefit": {
            "en": "Protects brain cells against oxidative stress and builds resilience against exam burnout.",
            "hi": "दिमाग की कोशिकाओं को तनाव से बचाता है और पढ़ाई की थकान से सुरक्षा देता है।",
            "kn": "ಒತ್ತಡದಿಂದಾಗುವ ದಣಿವನ್ನು ತಡೆಯುತ್ತದೆ ಮತ್ತು ಮಾನಸಿಕ ಚೈತನ್ಯವನ್ನು ಕಾಪಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Have a small fresh amla with a pinch of black salt or dilute amla juice in warm water.",
            "hi": "ताज़ा आँवला काले नमक के साथ खाएं या गुनगुने पानी में थोड़ा आँवला रस पिएं।",
            "kn": "ಒಂದು ತಾಜಾ ನೆಲ್ಲಿಕಾಯಿಯನ್ನು ಚಿಟಿಕೆ ಕಪ್ಪು ಉಪ್ಪಿನೊಂದಿಗೆ ಸೇವಿಸಿ ಅಥವಾ ಉಗುರುಬೆಚ್ಚಗಿನ ನೀರಿನಲ್ಲಿ ಬೆರೆಸಿ ಕುಡಿಯಿರಿ.",
        },
    },
    {
        "id": "stressed_herbal_tea",
        "mood": "stressed",
        "category": "Drink",
        "emoji": "🍵",
        "name": {
            "en": "Warm Herbal / Chamomile Tea",
            "hi": "गर्म हर्बल / कैमोमाइल चाय",
            "kn": "ಬೆಚ್ಚಗಿನ ಹರ್ಬಲ್ / ಕ್ಯಾಮೊಮೈಲ್ ಚಹಾ",
        },
        "nutrients": {
            "en": "Calming Plant Compounds & Hydration",
            "hi": "शांतिदायक हर्बल तत्व और हाइड्रेशन",
            "kn": "ಶಾಂತಗೊಳಿಸುವ ಸಸ್ಯಜನ್ಯ ಅಂಶಗಳು ಮತ್ತು ನೀರಿನಾಂಶ",
        },
        "benefit": {
            "en": "Helps your mind unwind after intense study sessions without caffeine jitters.",
            "hi": "बिना कैफीन की बेचैनी के पढ़ाई के बाद मन को शांत और सहज करने में मदद करती है।",
            "kn": "ಕೆಫೀನ್ ಆತಂಕವಿಲ್ಲದೆ ಓದಿನ ನಂತರ ಮನಸ್ಸನ್ನು ನಿರಾಳಗೊಳಿಸಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Swap late-night coffee for a warm cup of chamomile, tulsi, or ginger-lemon tea.",
            "hi": "देर रात की कॉफ़ी की जगह कैमोमाइल, तुलसी या अदरक-नींबू की गर्म चाय पिएं।",
            "kn": "ರಾತ್ರಿ ವೇಳೆ ಕಾಫಿ ಬದಲಿಗೆ ಒಂದು ಕಪ್ ಬಿಸಿ ತುಳಸಿ ಅಥವಾ ಕ್ಯಾಮೊಮೈಲ್ ಚಹಾ ಕುಡಿಯಿರಿ.",
        },
    },
    # --- FEELING LOW ---
    {
        "id": "low_banana",
        "mood": "low",
        "category": "Fruit",
        "emoji": "🍌",
        "name": {
            "en": "Banana",
            "hi": "केला",
            "kn": "ಬಾಳೆಹಣ್ಣು",
        },
        "nutrients": {
            "en": "Vitamin B6, Potassium & Tryptophan",
            "hi": "विटामिन B6, पोटैशियम और ट्रिप्टोफैन",
            "kn": "ವಿಟಮಿನ್ B6, ಪೊಟ್ಯಾಶಿಯಂ ಮತ್ತು ಟ್ರಿಪ್ಟೋಫಾನ್",
        },
        "benefit": {
            "en": "Supports natural serotonin production for a steadier mood and gentle energy lift.",
            "hi": "सेरोटोनिन बनाने में मदद करता है, जिससे मूड संतुलित रहता है और हल्की ऊर्जा मिलती है।",
            "kn": "ಸಿರೊಟೋನಿನ್ ಉತ್ಪಾದನೆಗೆ ನೆರವಾಗಿ ಮನಸ್ಥಿತಿಯನ್ನು ಸ್ಥಿರಗೊಳಿಸಲು ಮತ್ತು ಶಕ್ತಿ ನೀಡಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Pair one ripe banana with a spoon of peanut butter or a few almonds for lasting fuel.",
            "hi": "एक पका केला मूंगफली के मक्खन या कुछ बादाम के साथ खाएं—यह तुरंत ऊर्जा देता है।",
            "kn": "ಒಂದು ಬಾಳೆಹಣ್ಣನ್ನು ಸ್ವಲ್ಪ ಕಡಲೆಕಾಯಿ ಬೆಣ್ಣೆ ಅಥವಾ ಬಾದಾಮಿ ಜೊತೆ ಸೇವಿಸಿ.",
        },
    },
    {
        "id": "low_curd_yogurt",
        "mood": "low",
        "category": "Dairy/Probiotic",
        "emoji": "🥣",
        "name": {
            "en": "Curd / Yogurt",
            "hi": "ताज़ा दही",
            "kn": "ಮೊಸರು (ಯೋಗರ್ಟ್)",
        },
        "nutrients": {
            "en": "Gut-Brain Probiotics & Protein",
            "hi": "प्रोबायोटिक्स और प्रोटीन",
            "kn": "ಪ್ರೋಬಯಾಟಿಕ್‌ಗಳು ಮತ್ತು ಪ್ರೋಟೀನ್",
        },
        "benefit": {
            "en": "Nourishes the gut-brain axis to support emotional balance and calm sluggish moods.",
            "hi": "गट-ब्रेन संबंध को मजबूत कर भावनात्मक संतुलन और मन की ताज़गी बनाए रखता है।",
            "kn": "ಗಟ್-ಬ್ರೈನ್ ಸಂಪರ್ಕವನ್ನು ಬಲಪಡಿಸಿ ಭಾವನಾತ್ಮಕ ಸಮತೋಲನವನ್ನು ಕಾಪಾಡಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Enjoy a bowl of plain hostel curd topped with sliced fruit or roasted jeera.",
            "hi": "एक कटोरी सादे दही में कटे फल या थोड़ा भुना जीरा मिलाकर दोपहर में खाएं।",
            "kn": "ಒಂದು ಬಟ್ಟಲು ಮೊಸರಿಗೆ ಕತ್ತರಿಸಿದ ಹಣ್ಣುಗಳು ಅಥವಾ ಹುರಿದ ಜೀರಿಗೆ ಪುಡಿ ಸೇರಿಸಿ ಸೇವಿಸಿ.",
        },
    },
    {
        "id": "low_dark_chocolate",
        "mood": "low",
        "category": "Snack",
        "emoji": "🍫",
        "name": {
            "en": "Dark Chocolate 70%+",
            "hi": "डार्क चॉकलेट (70%+)",
            "kn": "ಡಾರ್ಕ್ ಚಾಕೊಲೇಟ್ (70%+)",
        },
        "nutrients": {
            "en": "Cocoa Flavonoids & Magnesium",
            "hi": "कोको फ्लेवोनोइड्स और मैग्नीशियम",
            "kn": "ಕೋಕೋ ಫ್ಲೇವನಾಯ್ಡ್‌ಗಳು ಮತ್ತು ಮೆಗ್ನೀಷಿಯಂ",
        },
        "benefit": {
            "en": "Offers a gentle mood lift, reduces mental heaviness, and supports calm focus.",
            "hi": "मूड को हल्का सा बेहतर बनाने, भारीपन कम करने और ध्यान केंद्रित करने में मदद करती है।",
            "kn": "ಮನಸ್ಸಿಗೆ ಹಿತವಾದ ಉಲ್ಲಾಸ ನೀಡುತ್ತದೆ ಮತ್ತು ಏಕಾಗ್ರತೆಯನ್ನು ಸುಧಾರಿಸಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Savor 1–2 small squares mindfully after lunch rather than eating an entire bar at once.",
            "hi": "एक साथ पूरा पैकेट खाने के बजाय भोजन के बाद 1–2 छोटे टुकड़े आराम से खाएं।",
            "kn": "ಒಮ್ಮೆಲೇ ಹೆಚ್ಚು ತಿನ್ನುವ ಬದಲು 1–2 ಸಣ್ಣ ತುಂಡುಗಳನ್ನು ನಿಧಾನವಾಗಿ ಸವಿಯಿರಿ.",
        },
    },
    {
        "id": "low_sweet_potato",
        "mood": "low",
        "category": "Vegetable",
        "emoji": "🍠",
        "name": {
            "en": "Sweet Potato",
            "hi": "शकरकंद",
            "kn": "ಗೆಣಸು (ಸಿಹಿ ಗೆಣಸು)",
        },
        "nutrients": {
            "en": "Complex Carbs & Beta-Carotene",
            "hi": "कॉम्प्लेक्स कार्ब्स और बीटा-कैरोटीन",
            "kn": "ಸಂಕೀರ್ಣ ಕಾರ್ಬೋಹೈಡ್ರೇಟ್‌ಗಳು ಮತ್ತು ಬೀಟಾ-ಕ್ಯಾರೋಟಿನ್",
        },
        "benefit": {
            "en": "Provides steady brain energy without sugar spikes or sudden afternoon mood crashes.",
            "hi": "बिना शुगर क्रैश के दिमाग को लगातार ऊर्जा देता है और सुस्ती से बचाता है।",
            "kn": "ಸಕ್ಕರೆ ಮಟ್ಟ ಕುಸಿಯದಂತೆ ಮೆದುಳಿಗೆ ಸ್ಥಿರವಾದ ಶಕ್ತಿಯನ್ನು ಒದಗಿಸುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Boil or roast cubed sweet potato with lemon juice and chaat masala for a warm snack.",
            "hi": "उबले या भुने शकरकंद पर नींबू और हल्का चाट मसाला डालकर शाम को खाएं।",
            "kn": "ಬೇಯಿಸಿದ ಅಥವಾ ಹುರಿದ ಗೆಣಸಿಗೆ ಸ್ವಲ್ಪ ನಿಂಬೆ ರಸ ಹಾಕಿ ಸಂಜೆಯ ತಿಂಡಿಯಾಗಿ ಸೇವಿಸಿ.",
        },
    },
    # --- ANXIOUS ---
    {
        "id": "anxious_walnuts_almonds",
        "mood": "anxious",
        "category": "Nuts & Seeds",
        "emoji": "🌰",
        "name": {
            "en": "Walnuts & Almonds",
            "hi": "अखरोट और बादाम",
            "kn": "ವಾಲ್‌ನಟ್ಸ್ ಮತ್ತು ಬಾದಾಮಿ",
        },
        "nutrients": {
            "en": "Omega-3 Fatty Acids & Vitamin E",
            "hi": "ओमेगा-3 फैटी एसिड और विटामिन E",
            "kn": "ಒಮೆಗಾ-3 ಕೊಬ್ಬಿನಾಮ್ಲ ಮತ್ತು ವಿಟಮಿನ್ E",
        },
        "benefit": {
            "en": "Supports brain calm, stabilizes nervous energy, and builds emotional resilience.",
            "hi": "दिमाग को शांत रखने, घबराहट कम करने और मानसिक मजबूती बढ़ाने में मदद करते हैं।",
            "kn": "ಮನಸ್ಸನ್ನು ಶಾಂತಗೊಳಿಸಲು ಮತ್ತು ನರಗಳ ಉದ್ವೇಗವನ್ನು ತಗ್ಗಿಸಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Soak 4–5 almonds and 2 walnut halves overnight and eat them right before morning study.",
            "hi": "रात में 4–5 बादाम और 2 अखरोट भिगोकर रखें और सुबह पढ़ाई से पहले खाएं।",
            "kn": "ರಾತ್ರಿ ನೆನೆಸಿದ 4–5 ಬಾದಾಮಿ ಮತ್ತು 2 ವಾಲ್‌ನಟ್‌ಗಳನ್ನು ಬೆಳಿಗ್ಗೆ ಸೇವಿಸಿ.",
        },
    },
    {
        "id": "anxious_broccoli_methi",
        "mood": "anxious",
        "category": "Vegetable",
        "emoji": "🥦",
        "name": {
            "en": "Broccoli & Fenugreek / Methi",
            "hi": "ब्रोकली और मेथी",
            "kn": "ಬ್ರೊಕೊಲಿ ಮತ್ತು ಮೆಂತ್ಯ ಸೊಪ್ಪು",
        },
        "nutrients": {
            "en": "Folate, Magnesium & Phytonutrients",
            "hi": "फोलेट, मैग्नीशियम और फाइटोन्यूट्रिएंट्स",
            "kn": "ಫೋಲೇಟ್ ಮತ್ತು ಮೆಗ್ನೀಷಿಯಂ",
        },
        "benefit": {
            "en": "Helps calm nervous tension, regulate stress signals, and promote deeper restful sleep.",
            "hi": "बेचैनी और मानसिक तनाव को शांत कर बेहतर नींद लाने में सहायक हैं।",
            "kn": "ಆತಂಕವನ್ನು ಶಮನಗೊಳಿಸಿ ಉತ್ತಮ ನಿದ್ರೆಗೆ ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Choose methi paratha, methi dal, or lightly steamed broccoli florets with dinner.",
            "hi": "रात के खाने में मेथी पराठा, मेथी दाल या हल्की भाप में पकी ब्रोकली शामिल करें।",
            "kn": "ರಾತ್ರಿಯ ಊಟದಲ್ಲಿ ಮೆಂತ್ಯ ಸೊಪ್ಪಿನ ಪಲ್ಯ ಅಥವಾ ಹಬೆಯಲ್ಲಿ ಬೇಯಿಸಿದ ಬ್ರೊಕೊಲಿಯನ್ನು ಸೇವಿಸಿ.",
        },
    },
    {
        "id": "anxious_pumpkin_seeds",
        "mood": "anxious",
        "category": "Nuts & Seeds",
        "emoji": "🎃",
        "name": {
            "en": "Pumpkin Seeds",
            "hi": "कद्दू के बीज",
            "kn": "ಕುಂಬಳಕಾಯಿ ಬೀಜಗಳು",
        },
        "nutrients": {
            "en": "Zinc, Magnesium & Tryptophan",
            "hi": "ज़िंक, मैग्नीशियम और ट्रिप्टोफैन",
            "kn": "ಸತು (ಜಿಂಕ್) ಮತ್ತು ಮೆಗ್ನೀಷಿಯಂ",
        },
        "benefit": {
            "en": "Helps regulate mood chemistry and steady nervous system balance during anxious moments.",
            "hi": "घबराहट के समय तंत्रिका तंत्र को संतुलित रखने और मन को स्थिर करने में मदद करते हैं।",
            "kn": "ಆತಂಕದ ಸಮಯದಲ್ಲಿ ನರಮಂಡಲವನ್ನು ಸಮತೋಲನದಲ್ಲಿಡಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Keep a small jar of lightly roasted pumpkin seeds in your backpack for quick study breaks.",
            "hi": "बैग में भुने हुए कद्दू के बीजों की छोटी डिब्बी रखें और ब्रेक में 1 चम्मच खाएं।",
            "kn": "ಹುರಿದ ಕುಂಬಳಕಾಯಿ ಬೀಜಗಳನ್ನು ಸಣ್ಣ ಡಬ್ಬಿಯಲ್ಲಿಟ್ಟು ಓದಿನ ವಿರಾಮದಲ್ಲಿ ಸೇವಿಸಿ.",
        },
    },
    {
        "id": "anxious_papaya_kiwi",
        "mood": "anxious",
        "category": "Fruit",
        "emoji": "🥝",
        "name": {
            "en": "Papaya & Kiwi",
            "hi": "पपीता और कीवी",
            "kn": "ಪಪ್ಪಾಯಿ ಮತ್ತು ಕಿವಿ ಹಣ್ಣು",
        },
        "nutrients": {
            "en": "Vitamin C & Digestive Enzymes",
            "hi": "विटामिन C और पाचन एंजाइम्स",
            "kn": "ವಿಟಮಿನ್ C ಮತ್ತು ಜೀರ್ಣಕಾರಿ ಕಿಣ್ವಗಳು",
        },
        "benefit": {
            "en": "Soothes anxiety-related stomach tightness and supports calm gut-brain comfort.",
            "hi": "चिंता से होने वाली पेट की असहजता को शांत कर मन और पाचन दोनों को आराम देते हैं।",
            "kn": "ಆತಂಕದಿಂದಾಗುವ ಹೊಟ್ಟೆಯ ಅಸ್ವಸ್ಥತೆಯನ್ನು ಶಮನಗೊಳಿಸಿ ನೆಮ್ಮದಿ ನೀಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Eat a bowl of chilled papaya cubes or one sliced kiwi as a refreshing mid-morning snack.",
            "hi": "सुबह या दोपहर में एक कटोरी कटा पपीता या एक कीवी आराम से खाएं।",
            "kn": "ಬೆಳಿಗ್ಗೆ ಅಥವಾ ಮಧ್ಯಾಹ್ನ ಒಂದು ಬಟ್ಟಲು ಪಪ್ಪಾಯಿ ತುಂಡುಗಳು ಅಥವಾ ಕಿವಿ ಹಣ್ಣು ಸೇವಿಸಿ.",
        },
    },
    # --- TIRED / DRAINED ---
    {
        "id": "tired_pomegranate_berries",
        "mood": "tired",
        "category": "Fruit",
        "emoji": "🫐",
        "name": {
            "en": "Pomegranate & Berries",
            "hi": "अनार और बेरीज़",
            "kn": "ದಾಳಿಂಬೆ ಮತ್ತು ಬೆರಿ ಹಣ್ಣುಗಳು",
        },
        "nutrients": {
            "en": "Polyphenols & Antioxidants",
            "hi": "पॉलीफेनॉल्स और एंटीऑक्सीडेंट्स",
            "kn": "ಪಾಲಿಫೆನಾಲ್‌ಗಳು ಮತ್ತು ಆಂಟಿಆಕ್ಸಿಡೆಂಟ್‌ಗಳು",
        },
        "benefit": {
            "en": "Supports healthy blood circulation, brain clarity, and gentle recovery from exhaustion.",
            "hi": "मस्तिष्क में ताज़गी, एकाग्रता और थकान से जल्दी उबरने में मदद करते हैं।",
            "kn": "ಮೆದುಳಿನ ಚುರುಕುತನ ಮತ್ತು ದಣಿವಿನಿಂದ ಚೇತರಿಸಿಕೊಳ್ಳಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Keep a cup of fresh pomegranate seeds ready to eat between classes or lectures.",
            "hi": "क्लासेस के बीच खाने के लिए एक कटोरी अनार के दाने पास रखें।",
            "kn": "ತರಗತಿಗಳ ನಡುವೆ ಒಂದು ಕಪ್ ತಾಜಾ ದಾಳಿಂಬೆ ಕಾಳುಗಳನ್ನು ಸೇವಿಸಿ.",
        },
    },
    {
        "id": "tired_carrots_beetroot",
        "mood": "tired",
        "category": "Vegetable",
        "emoji": "🥕",
        "name": {
            "en": "Carrots & Beetroot",
            "hi": "गाजर और चुकंदर",
            "kn": "ಕ್ಯಾರೆಟ್ ಮತ್ತು ಬೀಟ್‌ರೂಟ್",
        },
        "nutrients": {
            "en": "Iron, Natural Nitrates & Beta-Carotene",
            "hi": "आयरन, प्राकृतिक नाइट्रेट्स और बीटा-कैरोटीन",
            "kn": "ಕಬ್ಬಿಣಾಂಶ ಮತ್ತು ಬೀಟಾ-ಕ್ಯಾರೋಟಿನ್",
        },
        "benefit": {
            "en": "Supports steady oxygen flow to the brain and noticeably reduces afternoon sluggishness.",
            "hi": "दिमाग तक ऑक्सीजन का प्रवाह बेहतर कर सुस्ती और भारीपन को कम करते हैं।",
            "kn": "ಮೆದುಳಿಗೆ ಆಮ್ಲಜನಕದ ಹರಿವನ್ನು ಹೆಚ್ಚಿಸಿ ಆಲಸ್ಯವನ್ನು ಕಡಿಮೆ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Grate carrot and beetroot into a quick salad with lemon or drink a small fresh juice.",
            "hi": "गाजर-चुकंदर कद्दूकस करके नींबू के साथ सलाद खाएं या ताज़ा जूस पिएं।",
            "kn": "ಕ್ಯಾರೆಟ್ ಮತ್ತು ಬೀಟ್‌ರೂಟ್ ಅನ್ನು ತುರಿದು ನಿಂಬೆ ರಸದೊಂದಿಗೆ ಸಲಾಡ್ ಮಾಡಿ ಸೇವಿಸಿ.",
        },
    },
    {
        "id": "tired_oats",
        "mood": "tired",
        "category": "Whole Grain",
        "emoji": "🌾",
        "name": {
            "en": "Oats",
            "hi": "ओट्स",
            "kn": "ಓಟ್ಸ್",
        },
        "nutrients": {
            "en": "Slow-Release Fiber & B-Vitamins",
            "hi": "धीमी ऊर्जा वाला फाइबर और B-विटामिन्स",
            "kn": "ನಿಧಾನವಾಗಿ ಶಕ್ತಿ ನೀಡುವ ನಾರು ಮತ್ತು B-ವಿಟಮಿನ್‌ಗಳು",
        },
        "benefit": {
            "en": "Prevents sudden blood-sugar dips, keeping energy and focus steady for hours.",
            "hi": "ऊर्जा और ध्यान को घंटों तक स्थिर रखते हैं और बार-बार होने वाली थकान रोकते हैं।",
            "kn": "ಶಕ್ತಿ ಕುಸಿಯದಂತೆ ತಡೆದು ದೀರ್ಘಕಾಲದವರೆಗೆ ಚೈತನ್ಯವನ್ನು ಕಾಪಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Make quick kettle oats or masala oats in 3 minutes instead of skipping meals when busy.",
            "hi": "व्यस्त समय में खाना छोड़ने के बजाय 3 मिनट में मसाला ओट्स या दूध-ओट्स बना लें।",
            "kn": "ಸಮಯ ಕಡಿಮೆ ಇದ್ದಾಗ ಊಟ ಬಿಡದೆ 3 ನಿಮಿಷಗಳಲ್ಲಿ ಬಿಸಿ ಓಟ್ಸ್ ಅಥವಾ ಮಸಾಲಾ ಓಟ್ಸ್ ತಯಾರಿಸಿ.",
        },
    },
    {
        "id": "tired_watermelon_cucumber",
        "mood": "tired",
        "category": "Fruit/Vegetable",
        "emoji": "🍉",
        "name": {
            "en": "Watermelon & Cucumber",
            "hi": "तरबूज और खीरा",
            "kn": "ಕಲ್ಲಂಗಡಿ ಮತ್ತು ಸೌತೆಕಾಯಿ",
        },
        "nutrients": {
            "en": "Hydration & Natural Electrolytes",
            "hi": "हाइड्रेशन और प्राकृतिक इलेक्ट्रोलाइट्स",
            "kn": "ನೀರಿನಾಂಶ ಮತ್ತು ನೈಸರ್ಗಿಕ ಎಲೆಕ್ಟ್ರೋಲೈಟ್‌ಗಳು",
        },
        "benefit": {
            "en": "Quickly fights dehydration-driven brain fog, headaches, and afternoon tiredness.",
            "hi": "पानी की कमी से होने वाले सिरदर्द, सुस्ती और दिमाग की थकान को तुरंत दूर करते हैं।",
            "kn": "ನಿರ್ಜಲೀಕರಣದಿಂದ ಬರುವ ತಲೆಭಾರ ಮತ್ತು ದಣಿವನ್ನು ತಕ್ಷಣ ಕಡಿಮೆ ಮಾಡುತ್ತದೆ.",
        },
        "student_tip": {
            "en": "Snack on sliced cucumber with mint or chilled watermelon wedges between study blocks.",
            "hi": "पढ़ाई के ब्रेक में खीरे के टुकड़े या ठंडे तरबूज का आनंद लें।",
            "kn": "ಓದಿನ ನಡುವೆ ಸೌತೆಕಾಯಿ ಹೋಳುಗಳು ಅಥವಾ ತಂಪಾದ ಕಲ್ಲಂಗಡಿ ಹಣ್ಣನ್ನು ಸೇವಿಸಿ.",
        },
    },
]

_CATALOG_BY_ID: dict[str, dict[str, Any]] = {item["id"]: item for item in CATALOG}


def normalize_lang(lang: str | None) -> str:
    """Normalize language code to one of 'en', 'hi', 'kn'."""
    if lang and lang.lower().strip() in SUPPORTED_LANGS:
        return lang.lower().strip()
    return "en"


def normalize_mood(mood: str | None) -> str:
    """Normalize mood param to one of the 4 supported nutrition moods."""
    if not mood:
        return "stressed"
    cleaned = mood.lower().strip()
    if cleaned in SUPPORTED_MOODS:
        return cleaned
    alias_map = {
        "stress": "stressed",
        "overwhelmed": "stressed",
        "sad": "low",
        "down": "low",
        "feeling low": "low",
        "anxiety": "anxious",
        "nervous": "anxious",
        "worried": "anxious",
        "fatigue": "tired",
        "drained": "tired",
        "exhausted": "tired",
        "sleepy": "tired",
    }
    return alias_map.get(cleaned, "stressed")


def get_nutrition_recommendations(mood: str = "stressed", lang: str = "en") -> dict[str, Any]:
    """Return curated localized foods and wellness disclaimer for a given mood."""
    norm_lang = normalize_lang(lang)
    norm_mood = normalize_mood(mood)

    items = []
    for entry in CATALOG:
        if entry["mood"] != norm_mood:
            continue
        cat_key = entry["category"]
        cat_label = CATEGORY_LABELS.get(cat_key, {}).get(norm_lang, cat_key)
        items.append(
            {
                "id": entry["id"],
                "name": entry["name"][norm_lang],
                "category": cat_key,
                "category_label": cat_label,
                "nutrients": entry["nutrients"][norm_lang],
                "benefit": entry["benefit"][norm_lang],
                "student_tip": entry["student_tip"][norm_lang],
                "mood": entry["mood"],
                "emoji": entry["emoji"],
            }
        )

    return {
        "mood": norm_mood,
        "mood_label": MOOD_LABELS[norm_mood][norm_lang],
        "lang": norm_lang,
        "items": items,
        "disclaimer": DISCLAIMERS[norm_lang],
    }


_CUSTOM_CATEGORY_BENEFITS: dict[str, dict[str, tuple[str, str]]] = {
    "Fruit": {
        "en": (
            "Natural vitamins, fiber, and antioxidants",
            "support gentle mood balance and steady energy",
        ),
        "hi": (
            "प्राकृतिक विटामिन्स, फाइबर और एंटीऑक्सीडेंट्स",
            "मूड को संतुलित रखने और हल्की ऊर्जा देने में मदद करते हैं",
        ),
        "kn": (
            "ನೈಸರ್ಗಿಕ ವಿಟಮಿನ್‌ಗಳು, ನಾರು ಮತ್ತು ಆಂಟಿಆಕ್ಸಿಡೆಂಟ್‌ಗಳು",
            "ಮನಸ್ಥಿತಿಯನ್ನು ಸಮತೋಲನದಲ್ಲಿಡಲು ಮತ್ತು ಶಕ್ತಿ ನೀಡಲು ಸಹಾಯ ಮಾಡುತ್ತವೆ",
        ),
    },
    "Vegetable": {
        "en": (
            "Folate, magnesium, and plant micronutrients",
            "support nervous system calm and steady focus",
        ),
        "hi": (
            "फोलेट, मैग्नीशियम और आवश्यक सूक्ष्म पोषक तत्व",
            "तंत्रिका तंत्र को शांत रखने और एकाग्रता बढ़ाने में मदद करते हैं",
        ),
        "kn": (
            "ಫೋಲೇಟ್, ಮೆಗ್ನೀಷಿಯಂ ಮತ್ತು ಸಸ್ಯಜನ್ಯ ಪೋಷಕಾಂಶಗಳು",
            "ನರಮಂಡಲವನ್ನು ಶಾಂತಗೊಳಿಸಲು ಮತ್ತು ಏಕಾಗ್ರತೆಗೆ ನೆರವಾಗುತ್ತವೆ",
        ),
    },
    "Nuts & Seeds": {
        "en": (
            "Omega-3 fatty acids, zinc, and magnesium",
            "nourish your brain and help calm stress signals",
        ),
        "hi": (
            "ओमेगा-3 फैटी एसिड, ज़िंक और मैग्नीशियम",
            "मस्तिष्क को पोषण देते हैं और तनाव कम करने में मदद करते हैं",
        ),
        "kn": (
            "ಒಮೆಗಾ-3 ಕೊಬ್ಬಿನಾಮ್ಲ, ಸತು ಮತ್ತು ಮೆಗ್ನೀಷಿಯಂ",
            "ಮೆದುಳಿಗೆ ಪೋಷಣೆ ನೀಡಿ ಒತ್ತಡವನ್ನು ಕಡಿಮೆ ಮಾಡಲು ಸಹಾಯ ಮಾಡುತ್ತವೆ",
        ),
    },
    "Whole Grain": {
        "en": (
            "Slow-release complex carbs and B-vitamins",
            "prevent energy crashes and keep your mood steady",
        ),
        "hi": (
            "धीमी ऊर्जा वाले फाइबर और B-विटामिन्स",
            "थकान रोकते हैं और मूड को स्थिर रखने में मदद करते हैं",
        ),
        "kn": (
            "ನಿಧಾನವಾಗಿ ಶಕ್ತಿ ನೀಡುವ ನಾರು ಮತ್ತು B-ವಿಟಮಿನ್‌ಗಳು",
            "ಶಕ್ತಿ ಕುಸಿಯದಂತೆ ತಡೆದು ಮನಸ್ಥಿತಿಯನ್ನು ಸ್ಥಿರವಾಗಿಡುತ್ತವೆ",
        ),
    },
    "Dairy/Probiotic": {
        "en": (
            "Gut-friendly probiotics and nourishing protein",
            "support the gut-brain connection and emotional balance",
        ),
        "hi": (
            "प्रोबायोटिक्स और प्रोटीन",
            "गट-ब्रेन संबंध को मजबूत कर भावनात्मक संतुलन में मदद करते हैं",
        ),
        "kn": (
            "ಪ್ರೋಬಯಾಟಿಕ್‌ಗಳು ಮತ್ತು ಪ್ರೋಟೀನ್",
            "ಗಟ್-ಬ್ರೈನ್ ಸಂಪರ್ಕವನ್ನು ಬಲಪಡಿಸಿ ಭಾವನಾತ್ಮಕ ಸಮತೋಲನಕ್ಕೆ ನೆರವಾಗುತ್ತವೆ",
        ),
    },
    "Drink": {
        "en": (
            "Soothing hydration and calming warmth",
            "refresh your body and ease tension",
        ),
        "hi": (
            "ताज़गी भरा हाइड्रेशन और सुकून",
            "शरीर को तरोताज़ा रखते हैं और तनाव कम करते हैं",
        ),
        "kn": (
            "ಉಲ್ಲಾಸದಾಯಕ ನೀರಿನಾಂಶ ಮತ್ತು ಹಿತ",
            "ದೇಹವನ್ನು ತಾಜಾಗೊಳಿಸಿ ಒತ್ತಡವನ್ನು ತಗ್ಗಿಸುತ್ತವೆ",
        ),
    },
    "Snack": {
        "en": (
            "Mindful nourishment and antioxidants",
            "give a gentle boost without overwhelming your system",
        ),
        "hi": (
            "संतुलित पोषण और एंटीऑक्सीडेंट्स",
            "हल्की ऊर्जा देते हैं और मूड को बेहतर बनाते हैं",
        ),
        "kn": (
            "ಸಮತೋಲಿತ ಪೋಷಣೆ ಮತ್ತು ಆಂಟಿಆಕ್ಸಿಡೆಂಟ್‌ಗಳು",
            "ಮನಸ್ಸಿಗೆ ಹಿತವಾದ ಶಕ್ತಿ ಮತ್ತು ಉಲ್ಲಾಸ ನೀಡುತ್ತವೆ",
        ),
    },
}


def build_recovery_feedback(
    food_id: str | None,
    food_name: str,
    category: str,
    mood_context: str,
    lang: str = "en",
) -> tuple[str, str]:
    """Build (benefit_summary, encouraging_recovery_feedback) for a logged food."""
    norm_lang = normalize_lang(lang)
    item = _CATALOG_BY_ID.get(food_id) if food_id else None

    if item is not None:
        nutrients = item["nutrients"][norm_lang]
        benefit = item["benefit"][norm_lang]
        display_name = food_name or item["name"][norm_lang]
        benefit_summary = f"{nutrients} — {benefit}"

        if norm_lang == "hi":
            feedback = (
                f"{display_name} लेने के लिए बहुत बढ़िया! इसमें मौजूद {nutrients} आपके "
                f"मूड की रिकवरी में मदद करते हैं: {benefit}"
            )
        elif norm_lang == "kn":
            feedback = (
                f"{display_name} ಸೇವಿಸಿದ್ದಕ್ಕೆ ತುಂಬಾ ಸಂತೋಷ! ಇದರಲ್ಲಿರುವ {nutrients} ನಿಮ್ಮ "
                f"ಮನಸ್ಥಿತಿಯ ಚೇತರಿಕೆಗೆ ನೆರವಾಗುತ್ತವೆ: {benefit}"
            )
        else:
            feedback = (
                f"Great job taking {display_name}! Its {nutrients} support your mood recovery "
                f"— {benefit[0].lower() + benefit[1:]}"
            )
        return benefit_summary, feedback

    # Custom food entry
    cat_key = category if category in _CUSTOM_CATEGORY_BENEFITS else "Fruit"
    nutrients_text, action_text = _CUSTOM_CATEGORY_BENEFITS[cat_key][norm_lang]
    benefit_summary = f"{nutrients_text} — {action_text}"

    if norm_lang == "hi":
        feedback = (
            f"{food_name} चुनने के लिए शाबाश! इस {CATEGORY_LABELS.get(category, {}).get('hi', category)} में मौजूद "
            f"{nutrients_text} {action_text}।"
        )
    elif norm_lang == "kn":
        feedback = (
            f"{food_name} ಆಯ್ಕೆ ಮಾಡಿದ್ದಕ್ಕೆ ಅಭಿನಂದನೆಗಳು! ಇದರಲ್ಲಿರುವ {nutrients_text} "
            f"{action_text}."
        )
    else:
        feedback = (
            f"Great job taking {food_name}! Its {nutrients_text.lower()} {action_text} "
            "and nourish your mental wellbeing today."
        )
    return benefit_summary, feedback


def build_logs_summary_message(
    today_count: int,
    total_count: int,
    today_food_names: list[str],
    lang: str = "en",
) -> str:
    """Return an encouraging summary message based on today's logged foods."""
    norm_lang = normalize_lang(lang)

    if today_count == 0:
        if norm_lang == "hi":
            return (
                "आपने आज अभी तक कोई पौष्टिक भोजन दर्ज नहीं किया है। अपने मूड के अनुसार "
                "ऊपर से कोई एक फल या हल्का आहार चुनकर शुरुआत करें!"
            )
        if norm_lang == "kn":
            return (
                "ನೀವು ಇಂದು ಇನ್ನೂ ಯಾವುದೇ ಪೌಷ್ಟಿಕ ಆಹಾರವನ್ನು ದಾಖಲಿಸಿಲ್ಲ. ನಿಮ್ಮ ಮನಸ್ಥಿತಿಗೆ "
                "ಸರಿಹೊಂದುವ ಹಣ್ಣು ಅಥವಾ ಆರೋಗ್ಯಕರ ಆಹಾರದೊಂದಿಗೆ ಪ್ರಾರಂಭಿಸಿ!"
            )
        return (
            "You haven't logged a mood-supporting food today yet. Pick a small fruit, drink, "
            "or snack above to nourish your mind!"
        )

    highlights = ", ".join(today_food_names[:3])
    if norm_lang == "hi":
        return (
            f"बहुत बढ़िया! आपने आज {today_count} पौष्टिक आहार ({highlights}) दर्ज किए हैं—"
            "छोटे-छोटे स्वस्थ कदम मन और शरीर दोनों को संभालने में मदद करते हैं।"
        )
    if norm_lang == "kn":
        return (
            f"ಅದ್ಭುತ! ನೀವು ಇಂದು {today_count} ಆರೋಗ್ಯಕರ ಆಹಾರಗಳನ್ನು ({highlights}) ದಾಖಲಿಸಿದ್ದೀರಿ—"
            "ಇಂತಹ ಸಣ್ಣ ಕಾಳಜಿಯ ಹೆಜ್ಜೆಗಳು ನಿಮ್ಮ ಮನಸ್ಸು ಮತ್ತು ದೇಹಕ್ಕೆ ಬಲ ನೀಡುತ್ತವೆ."
        )
    plural = "food" if today_count == 1 else "foods"
    return (
        f"Nice care today! You logged {today_count} nourishing {plural} ({highlights}) — "
        "small daily choices add up for steady mood recovery."
    )

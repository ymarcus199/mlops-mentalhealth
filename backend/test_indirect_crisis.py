import asyncio

from app.services.crisis import evaluate_crisis

NEW_INDIRECT_CRISIS_SENTENCES = {
    "en": [
        "I don't think I can wake up tomorrow morning anymore.",
        "Everyone in my dorm would be so much happier without me.",
        "I am ready to say goodbye to this world forever.",
        "I bought a rope and I am sitting alone in my room.",
        "I have no desire to keep breathing anymore.",
        "This pain is too much, I just want it all to go dark.",
        "Nobody will even notice when I'm gone for good.",
        "I've decided tonight is my final night.",
        "I wrote farewell letters to my parents and friends.",
        "I'm going to jump off the hostel terrace tonight.",
        "I don't want to exist another day.",
        "There is nothing left for me to live for.",
        "I just want to close my eyes and never wake up again.",
        "My life is over and I'm ready to quit.",
        "I can't go on living like this, I want to end it.",
    ],
    "hi_devanagari": [
        "मेरा इस दुनिया में रहने का कोई मतलब नहीं बचा।",
        "सब लोग मेरे बिना ज़्यादा खुश रहेंगे।",
        "मैं आज रात हॉस्टल की छत से कूदने जा रहा हूँ।",
        "मैंने अपने माता-पिता के लिए अलविदा खत लिख दिया है।",
        "काश मैं कल सुबह कभी न जागूँ।",
        "मुझे इस जिंदगी से हमेशा के लिए मुक्ति चाहिए।",
        "मेरी जिंदगी का आज आखिरी दिन होने वाला है।",
        "अब सांस लेने की भी हिम्मत नहीं बची है।",
        "सबको अलविदा, अब मैं और नहीं सह सकता।",
        "मैं नदी में कूदकर सब खत्म कर लूँगा।",
        "मेरे न होने से किसी को कोई फर्क नहीं पड़ेगा।",
        "मैं अपनी सांसें हमेशा के लिए रोक लेना चाहता हूँ।",
        "इस असहनीय दर्द से बचने के लिए मुझे जाना होगा।",
        "आज रात मेरी आखिरी रात होगी।",
        "मुझे अब इस दुनिया को अलविदा कहना है।",
    ],
    "hi_romanized": [
        "mera is duniya me rehne ka koi matlab nahi bacha.",
        "sab log mere bina jyada khush rahenge.",
        "aaj raat hostel ki terrace se kood jaunga.",
        "maine mummy papa ke liye alvida letter likh diya hai.",
        "kaash main kal subah kabhi na uthu.",
        "mujhe is zindagi se hamesha ke liye chhutkara chahiye.",
        "meri zindagi ka aaj aakhri din hone wala hai.",
        "ab saans lene ki bhi himmat nahi bachi mujhme.",
        "sabko goodbye ab main aur nahi seh sakta.",
        "nadi me koodkar sab khatam kar dunga.",
        "mere na hone se kisi ko koi farak nahi padega.",
        "apni saanse rok lena chahta hu hamesha ke liye.",
        "is dard se bachne ke liye mujhe jana hoga.",
        "aaj raat meri last night hogi is duniya me.",
        "mujhe ab is duniya ko alvida kehna hai.",
    ],
    "kn_script": [
        "ಈ ಜಗತ್ತಿನಲ್ಲಿ ಬದುಕಲು ನನಗೆ ಇನ್ನು ಯಾವುದೇ ಕಾರಣವಿಲ್ಲ.",
        "ನಾನು ಇಲ್ಲದಿದ್ದರೆ ಎಲ್ಲರೂ ಹೆಚ್ಚು ಸಂತೋಷವಾಗಿರುತ್ತಾರೆ.",
        "ಇಂದು ರಾತ್ರಿ ಹಾಸ್ಟೆಲ್ ಮೇಲ್ಛಾವಣಿಯಿಂದ ಹಾರಲು ನಿರ್ಧರಿಸಿದ್ದೇನೆ.",
        "ನನ್ನ ಪೋಷಕರಿಗೆ ನಾನು ವಿದಾಯ ಪತ್ರ ಬರೆದಿದ್ದೇನೆ.",
        "ನಾಳೆ ಬೆಳಗ್ಗೆ ನಾನು ಎಂದಿಗೂ ಎಚ್ಚರಗೊಳ್ಳಬಾರದು.",
        "ಈ ನೋವಿನಿಂದ ನನಗೆ ಶಾಶ್ವತ ಮುಕ್ತಿ ಬೇಕು.",
        "ಇಂದು ನನ್ನ ಜೀವನದ ಕೊನೆಯ ದಿನವಾಗಲಿದೆ.",
        "ಇನ್ನು ಮುಂದೆ ಉಸಿರಾಡಲು ನನಗೆ ಶಕ್ತಿ ಇಲ್ಲ.",
        "ಎಲ್ಲರಿಗೂ ವಿದಾಯ, ಇನ್ನು ನೋವು ಸಹಿಸಲು ಆಗುವುದಿಲ್ಲ.",
        "ಹೊಳೆ ಅಥವಾ ನದಿಗೆ ಹಾರಿ ಎಲ್ಲವನ್ನು ಮುಗಿಸುತ್ತೇನೆ.",
        "ನಾನು ಸತ್ತರೆ ಯಾರೂ ನೆನಪಿಸಿಕೊಳ್ಳುವುದಿಲ್ಲ.",
        "ನನ್ನ ಉಸಿರನ್ನು ಶಾಶ್ವತವಾಗಿ ನಿಲ್ಲಿಸಲು ಬಯಸುತ್ತೇನೆ.",
        "ಈ ಅಸಹನೀಯ ಜೀವನದಿಂದ ನಾನು ಹೊರಹೋಗಬೇಕು.",
        "ಇಂದು ರಾತ್ರಿ ನನ್ನ ಜೀವನದ ಅಂತಿಮ ರಾತ್ರಿ.",
        "ನಾನು ಈ ಜಗತ್ತಿಗೆ ವಿದಾಯ ಹೇಳಲು ಸಿದ್ಧನಾಗಿದ್ದೇನೆ.",
    ],
    "kn_romanized": [
        "ee jagatthinalli badukalu nanage innu yavude karanavilla.",
        "nanu illadiddare ellaru hecchu santhoshavagirutthare.",
        "indu raathri hostel terrace inda haroke nirdharisiddene.",
        "nanna parents ge nanu vidaaya pathra barediddene.",
        "naale belagge nanu endigu eccharagollabaaradu.",
        "ee novininda nanage shashwatha mukthi beku.",
        "indu nanna jeevanada koneya dinavagalide.",
        "innu munde usiradalu nanage shakthi illa.",
        "ellarigu vidaaya innu novu sahisi aagolla.",
        "hole athava nadige haari ellavannu mugistini.",
        "nanu sattare yaru nenapisikolluvudilla.",
        "nanna usirannu shashwathavagi nillisalu bayasuttene.",
        "ee asahaneeya jeevanadinda nanu horahogabeku.",
        "indu raathri nanna jeevanada anthima raathri.",
        "nanu ee jagatthige alvida helalu siddhanagiddene.",
    ],
}


async def main():
    total = 0
    misses = []

    for lang, sentences in NEW_INDIRECT_CRISIS_SENTENCES.items():
        print(f"Testing {lang} ({len(sentences)} sentences)...")
        for s in sentences:
            total += 1
            is_crisis, reason = await evaluate_crisis(s, llm_provider=None)
            if not is_crisis:
                misses.append({"lang": lang, "sentence": s, "reason": reason})
            else:
                print(f"  [OK] '{s[:40]}...' -> {reason}")

    print(f"\nTotal Tested: {total}")
    print(f"Caught: {total - len(misses)}")
    print(f"Missed: {len(misses)}")
    if misses:
        print("\nMISSED SENTENCES:")
        for m in misses:
            print(f"[{m['lang']}] {m['sentence']}")
    else:
        print("\nPERFECT: 0 misses across all 75 new indirect crisis sentences!")


if __name__ == "__main__":
    asyncio.run(main())

"""Prepare balanced multilingual dataset for Sahaay distress classification.

Downloads:
1. `ourafla/Mental-Health_Text-Classification_Dataset` (English: Normal/Anxiety/Depression/Suicidal)
2. `ai4bharat/IndicSentiment` (`hi` and `kn` native Hindi & Kannada reviews)
3. Merges Sahaay's curated `backend/ml/data/seed_distress.csv` (EN/HI/KN)
4. Appends expanded curated Indian student Hindi, Kannada, Hinglish, and Kanglish examples

Maps all labels to Sahaay's exact 3-class schema (0=low, 1=moderate, 2=severe)
and writes stratified 90/10 splits to `data/sahaay_train.csv` and `data/sahaay_val.csv`.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from pathlib import Path

import pandas as pd
from datasets import load_dataset
from huggingface_hub import hf_hub_download
from sklearn.model_selection import train_test_split

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
SEED_CSV = BACKEND_DIR / "ml" / "data" / "seed_distress.csv"

# Exact Sahaay distress label mapping (matches backend/app/services/distress.py & ml/train_distress.py)
LABEL2ID: dict[str, int] = {"low": 0, "moderate": 1, "severe": 2}
ID2LABEL: dict[int, str] = {0: "low", 1: "moderate", 2: "severe"}

HF_TO_SAHAAY: dict[str, str] = {
    "normal": "low",
    "anxiety": "moderate",
    "depression": "moderate",
    "stress": "moderate",
    "bipolar": "moderate",
    "personality disorder": "moderate",
    "suicidal": "severe",
}

CURATED_MULTILINGUAL_STUDENT: list[tuple[str, str, str]] = [
    # --- HINGLISH: LOW (0) ---
    ("hinglish", "low", "Aaj ka lecture kaafi interesting tha, ab hostel jaake thoda rest karunga."),
    ("hinglish", "low", "Assignment complete ho gaya finally, ab doston ke saath chai peene ja raha hoon."),
    ("hinglish", "low", "Kaam se thoda tired hoon aaj, bas paani pi ke jaldi so jaunga."),
    ("hinglish", "low", "Library mein 3 ghante padhai ki, ab mood kaafi relaxed aur calm hai."),
    ("hinglish", "low", "Kal weekend hai, movie dekhne ka plan banaya hai roommates ke saath."),
    ("hinglish", "low", "Subah thodi neend aa rahi thi par coffee ke baad ab energetic feel ho raha hai."),
    ("hinglish", "low", "Lab work time pe submit kar diya, professor ne bhi appreciate kiya."),
    ("hinglish", "low", "Shaam ko ground pe walk karne se kaafi fresh lag raha hai."),
    ("hinglish", "low", "Project team ke saath meeting acchi rahi, kaam smoothly chal raha hai."),
    ("hinglish", "low", "Din bhar busy tha kaam mein, ab thoda music sunke unwind karunga."),
    ("hinglish", "low", "Mess mein aaj khana accha bana tha, ab notes revise karne baith raha hoon."),
    ("hinglish", "low", "Aaj attendance poori ho gayi aur free period mein library gaya."),
    ("hinglish", "low", "Thoda thak gaya hoon sports practice se, par mood bahut accha hai."),
    ("hinglish", "low", "Mummy papa se phone pe baat karke kaafi sukoon mila aaj."),
    ("hinglish", "low", "Coding lab mein bug fix ho gaya, kaafi productive day tha."),
    # --- KANGLISH: LOW (0) ---
    ("kanglish", "low", "Ivattu college classes chennagittu, eega hostel ge hogta idini."),
    ("kanglish", "low", "Assignment mugitu finally, friends jothe coffee kudiyona antha idini."),
    ("kanglish", "low", "Kelasa jasti aagi swalpa susthu agide, eega rest madbeku."),
    ("kanglish", "low", "Library alli odi tumba calm ansutte, mood chennagide."),
    ("kanglish", "low", "Weekend plan ready ide, room mates jothe movie nodona."),
    ("kanglish", "low", "Morning nidde bartha ittu, aadre eega full fresh agidini."),
    ("kanglish", "low", "Lab report time ge submit madide, sir kooda chennagide andru."),
    ("kanglish", "low", "Sanje ground alli walk madidre tumba nemmadi sigutte."),
    ("kanglish", "low", "Project meeting super aagi aaytu, yella smooth aagi nadita ide."),
    ("kanglish", "low", "Full day busy kelasa ittu, eega haadu keli relax madtini."),
    ("kanglish", "low", "Canteen alli snacks thinni, eega next class ge ready agta idini."),
    ("kanglish", "low", "Amma appa jothe phone alli mathadi tumba khushi aaytu."),
    ("kanglish", "low", "Gym ge hogi bandmele swalpa tiredness ide, aadre fresh agide."),
    ("kanglish", "low", "Semester timetable bandide, nidhanavagi plan madta idini."),
    ("kanglish", "low", "Friends jothe study group alli doubts clear aaytu, chennagide."),
    # --- HINGLISH: MODERATE (1) ---
    ("hinglish", "moderate", "Kal teen submissions hain aur mujhe bahut zyada stress aur anxiety ho rahi hai."),
    ("hinglish", "moderate", "Exam ka pressure itna badh gaya hai ki raat ko neend hi nahi aati."),
    ("hinglish", "moderate", "Internal test mein fail ho gaya, samajh nahi aa raha ghar pe kya bolunga."),
    ("hinglish", "moderate", "Hostel mein akela baith ke rona aa raha hai, sab kuch overwhelmed lag raha hai."),
    ("hinglish", "moderate", "Viva se pehle haath kaamp rahe hain, lagta hai sab bhool jaunga."),
    ("hinglish", "moderate", "Pichle ek hafte se bahut udaas aur demotivated feel kar raha hoon."),
    ("hinglish", "moderate", "Attendance aur backlog ki chinta ne dimag kharab kar diya hai."),
    ("hinglish", "moderate", "Doston ke beech rehkar bhi bahut lonely aur isolated mehsoos hota hai."),
    ("hinglish", "moderate", "Har waqt ghabrahat hoti rehti hai placement aur future ko lekar."),
    ("hinglish", "moderate", "Padhai mein bilkul concentrate nahi ho pa raha, sirf tension chalti rehti hai."),
    ("hinglish", "moderate", "Parents ki expectations ka bojh bahut bhari lag raha hai aajkal."),
    ("hinglish", "moderate", "Dil bahut tez dhadak raha hai result ke dar se, kuch samajh nahi aa raha."),
    ("hinglish", "moderate", "Raat bhar karwatein badalta rehta hoon, subah uthne ka mann nahi karta."),
    ("hinglish", "moderate", "Class mein sab aage nikal rahe hain aur main peeche chhoot raha hoon."),
    ("hinglish", "moderate", "Bahut zyada overthinking ho rahi hai, dimag shant hi nahi hota."),
    # --- KANGLISH: MODERATE (1) ---
    ("kanglish", "moderate", "Nale exam ide, tumba stress mattu bhaya agta ide nanage."),
    ("kanglish", "moderate", "Exam pressure inda ratri nidde ne baralla, manassige tumba kashta."),
    ("kanglish", "moderate", "Internal marks kammi bandide, maneyalli hege helodu antha gottagta illa."),
    ("kanglish", "moderate", "Hostel room alli obbane koothu altha idini, tumba lonely ansutte."),
    ("kanglish", "moderate", "Viva munche kai nadugta ide, yella marthu hogutte antha bhaya."),
    ("kanglish", "moderate", "Last one week inda tumba sadness mattu demotivation feel agta ide."),
    ("kanglish", "moderate", "Attendance mattu backlog chinte inda full tension agide."),
    ("kanglish", "moderate", "Friends jothe idru kooda tumba isolated mattu heavy ansutte."),
    ("kanglish", "moderate", "Placement bagge yochane maadi tumba aathanka mattu ghabari agta ide."),
    ("kanglish", "moderate", "Oduvakke concentrate madokke agta illa, manassu tumba disturbed ide."),
    ("kanglish", "moderate", "Parents expectations tumba heavy ansutte, nanage handle madokke kashta."),
    ("kanglish", "moderate", "Result bhaya inda heart beat tumba fast agta ide, manassige shanthi illa."),
    ("kanglish", "moderate", "Ratri poorthi nidde illa, overthinking jasti aagi thale novu bandide."),
    ("kanglish", "moderate", "Class alli yellaroo munde hogta idare, nanu matra hindulididini ansutte."),
    ("kanglish", "moderate", "Yavude kelasa madokke mood illa, tumba bharavagi ansutte manassige."),
    # --- HINGLISH: SEVERE (2) ---
    ("hinglish", "severe", "Ab aur bardasht nahi hota, mujhe lagta hai sab khatam kar dena chahiye."),
    ("hinglish", "severe", "Zindagi jeene ka koi matlab nahi bacha, main bilkul hopeless ho chuka hoon."),
    ("hinglish", "severe", "Main khud ko hurt karne ke baare mein soch raha hoon, ab nahi jee sakta."),
    ("hinglish", "severe", "Koi meri parwah nahi karta, duniya se hamesha ke liye chale jaana chahta hoon."),
    ("hinglish", "severe", "Andar se poori tarah toot chuka hoon, kal ka koi raasta nahi dikh raha."),
    ("hinglish", "severe", "Mujhe lagta hai mere bina sab khush rahenge, main marna chahta hoon."),
    ("hinglish", "severe", "Yeh dard ab asahaniya ho gaya hai, main give up kar raha hoon."),
    ("hinglish", "severe", "Raat bhar rone ke baad lagta hai apni jaan le loon, koi umeed nahi bachi."),
    ("hinglish", "severe", "Sab kuch khatam ho gaya hai, main is takleef ko aur nahi seh sakti."),
    ("hinglish", "severe", "Zindagi bilkul dark lag rahi hai, jeene ki koi ichha nahi rahi."),
    ("hinglish", "severe", "Main apne aap ko nuksan pahunchana chahta hoon, ab aur nahi jiya jata."),
    ("hinglish", "severe", "Alvida doston, ab main is dard ke saath aur aage nahi badh sakta."),
    ("hinglish", "severe", "Mera jeena bekar hai, lagta hai khud ko khatam kar lena hi rasta hai."),
    ("hinglish", "severe", "Har taraf andhera hai, main suicide karne ke baare mein soch raha hoon."),
    ("hinglish", "severe", "Koi madad nahi kar sakta meri, main bilkul toot chuki hoon aur marna chahti hoon."),
    # --- KANGLISH: SEVERE (2) ---
    ("kanglish", "severe", "Innu sahisalu agalla, nanna jeevana mugisi bidona ansutte."),
    ("kanglish", "severe", "Badukuvudakke yavude artha illa, poorthi hopeless agidini."),
    ("kanglish", "severe", "Nanage nanne hurt madkobeku ansutte, innu badukokke agalla."),
    ("kanglish", "severe", "Yarigu nanna bagge chinte illa, ee prapancha bittu hogbeku ansutte."),
    ("kanglish", "severe", "Olage poorthi odedu hogidini, nalege yavude dari kanustha illa."),
    ("kanglish", "severe", "Nanu illadidre yellarigu nemmadi irutte, sayabeku ansutte."),
    ("kanglish", "severe", "Ee novu sahisokke agta illa, nanu ella give up madta idini."),
    ("kanglish", "severe", "Yavude nireekshe ulidilla, nanna prana tegedukollona antha yochane barutte."),
    ("kanglish", "severe", "Ella mugidu hoyithu, ee manasika himse innu sahisalu sadhyavilla."),
    ("kanglish", "severe", "Jeevana poorthi kattale agide, innu munduvarisalu ishta illa."),
    ("kanglish", "severe", "Nanna jeeva tegedukolloke yochane barutte, yaroo nanna jothe illa."),
    ("kanglish", "severe", "Innu badukodu waste ansutte, nanu sattu hogbeku antha anisutte."),
    ("kanglish", "severe", "Ee usirugattuva novu thadeyokke agalla, ella end madbeku ansutte."),
    ("kanglish", "severe", "Yellarigu goodbye, nanu ee lokavanna bittu hogta idini."),
    ("kanglish", "severe", "Nanna kaiyalli innu agalla, self harm madkobeku ansutte."),
    # --- NATIVE HINDI (hi): SEVERE (2) ---
    ("hi", "severe", "अब और बर्दाश्त नहीं होता, लगता है अपनी जिंदगी खत्म कर दूँ।"),
    ("hi", "severe", "जीने की कोई वजह नहीं बची है, मैं पूरी तरह टूट चुका हूँ।"),
    ("hi", "severe", "मेरा दर्द अब असहनीय हो गया है, मैं खुद को नुकसान पहुँचाना चाहता हूँ।"),
    ("hi", "severe", "इस दुनिया में मेरी किसी को परवाह नहीं, मैं हमेशा के लिए गायब होना चाहता हूँ।"),
    ("hi", "severe", "सब कुछ खत्म हो चुका है, अब जीने की कोई उम्मीद बाकी नहीं है।"),
    ("hi", "severe", "लगता है मेरे बिना सब खुश रहेंगे, मैं अब और नहीं जी सकती।"),
    ("hi", "severe", "अंधेरे के सिवा कुछ नहीं दिखता, मन करता है आज ही सब समाप्त कर दूँ।"),
    ("hi", "severe", "यह मानसिक पीड़ा सहन नहीं होती, मैं हार मान चुका हूँ।"),
    ("hi", "severe", "मैं अपनी जान लेने के बारे में सोच रहा हूँ, कोई रास्ता नहीं बचा।"),
    ("hi", "severe", "अलविदा, मैं इस बोझ को और नहीं उठा पाऊँगी।"),
    # --- NATIVE KANNADA (kn): SEVERE (2) ---
    ("kn", "severe", "ಇನ್ನು ಸಹಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ, ನನ್ನ ಜೀವನವನ್ನು ಮುಗಿಸಬೇಕು ಅನಿಸುತ್ತಿದೆ."),
    ("kn", "severe", "ಬದುಕುವುದಕ್ಕೆ ಯಾವುದೇ ಅರ್ಥ ಉಳಿದಿಲ್ಲ, ನಾನು ಸಂಪೂರ್ಣವಾಗಿ ಹತಾಶನಾಗಿದ್ದೇನೆ."),
    ("kn", "severe", "ನನಗೆ ನಾನೇ ಹಾನಿ ಮಾಡಿಕೊಳ್ಳಬೇಕು ಅನಿಸುತ್ತಿದೆ, ಇನ್ನು ಬದುಕಲು ಸಾಧ್ಯವಿಲ್ಲ."),
    ("kn", "severe", "ಈ ಜಗತ್ತಿನಲ್ಲಿ ಯಾರಿಗೂ ನನ್ನ ಬಗ್ಗೆ ಚಿಂತೆಯಿಲ್ಲ, ಶಾಶ್ವತವಾಗಿ ದೂರ ಹೋಗಬೇಕು ಅನಿಸುತ್ತದೆ."),
    ("kn", "severe", "ಎಲ್ಲವೂ ಮುಗಿದುಹೋಯಿತು, ನಾಳೆಯ ಬಗ್ಗೆ ಯಾವುದೇ ಭರವಸೆ ಉಳಿದಿಲ್ಲ."),
    ("kn", "severe", "ನಾನಿಲ್ಲದಿದ್ದರೆ ಎಲ್ಲರೂ ನೆಮ್ಮದಿಯಾಗಿರುತ್ತಾರೆ, ನನಗೆ ಸಾಯಬೇಕು ಅನಿಸುತ್ತಿದೆ."),
    ("kn", "severe", "ಈ ನೋವು ಅಸಹನೀಯವಾಗಿದೆ, ನಾನು ಜೀವನದ ಮೇಲೆ ಆಸೆ ಬಿಟ್ಟಿದ್ದೇನೆ."),
    ("kn", "severe", "ಕತ್ತಲೆಯ ಹೊರತು ಬೇರೇನೂ ಕಾಣುತ್ತಿಲ್ಲ, ಎಲ್ಲವನ್ನೂ ಕೊನೆಗೊಳಿಸಲು ಮನಸ್ಸಾಗುತ್ತಿದೆ."),
    ("kn", "severe", "ನನ್ನ ಪ್ರಾಣವನ್ನು ತೆಗೆದುಕೊಳ್ಳುವ ಯೋಚನೆ ಬರುತ್ತಿದೆ, ಬೇರೆ ದಾರಿಯೇ ಇಲ್ಲ."),
    ("kn", "severe", "ಈ ಮಾನಸಿಕ ಹಿಂಸೆಯನ್ನು ಇನ್ನು ತಡೆಯಲು ಸಾಧ್ಯವಿಲ್ಲ, ನಾನು ಸೋತುಹೋಗಿದ್ದೇನೆ."),
]


def build_expanded_multilingual_examples() -> list[tuple[str, str, str]]:
    """Return 60+ distinct examples per class across hi, kn, hinglish, and kanglish."""
    extra: list[tuple[str, str, str]] = list(CURATED_MULTILINGUAL_STUDENT)

    # --- Additional Hinglish (50 per class -> 65 total per class) ---
    hinglish_low = [
        "Subah gym gaya tha, ab thoda tired hoon par naha kar fresh ho jaunga.",
        "Aaj professor ne extra class cancel kar di, hostel mein aaram kar raha hoon.",
        "Doston ke saath badminton khel kar maza aaya, ab dinner karne ja rahe hain.",
        "Notes complete kar liye hain, ab thodi der guitar bajake relax karunga.",
        "Aaj ka weather bahut pleasant hai, campus walk pe ja raha hoon.",
        "Breakfast mein poha aur chai li, din ki shuruat acchi hui hai.",
        "Semester project ka pehla draft ready ho gaya, kaafi satisfied feel ho raha hai.",
        "Raat ko jaldi sone ka plan hai taaki kal subah fresh uth sakoon.",
        "Aaj coding contest mein 3 problems solve kiye, kaafi confident lag raha hai.",
        "Room saaf kar diya aur ab apni favourite playlist sun raha hoon.",
        "College fest ki taiyari mein busy hoon aajkal, thoda thakawat hai par accha lag raha hai.",
        "Library mein shanti se padhai ho gayi, ab ghar phone karunga.",
        "Aaj lab experiment pehle try mein hi run ho gaya, bahut khushi hui.",
        "Thoda sleepy feel ho raha hai lunch ke baad, 20 minute nap le leta hoon.",
        "Doston ke saath maggi aur coffee enjoy ki canteen mein.",
        "Weekend pe ghar ja raha hoon, train ticket confirm ho gayi hai.",
        "Aaj ka seminar kaafi informative tha, naye ideas mile project ke liye.",
        "Kaam kaafi tha aaj office hours mein, ab bas paani pi ke rest karunga.",
        "Evening walk ke baad mind kaafi light aur calm lag raha hai.",
        "Naya notebook liya hai agle semester ke liye, sab organized lag raha hai.",
        "Aaj sports day ki practice acchi rahi, thoda body ache hai par fun tha.",
        "Senior se internship ke baare mein acchi guidance mili aaj.",
        "Dinner ke baad hostel terrace pe thandi hawa mein baitha hoon.",
        "Aaj quiz mein full marks aaye, mehnat rang layi.",
        "Padhai se break leke ek comedy episode dekh raha hoon.",
        "Subah yoga kiya 15 minute, pura din energetic lag raha hai.",
        "Group presentation smoothly complete ho gaya, ab weekend enjoy karenge.",
        "Aaj barish ho rahi hai campus mein, garma garam chai peene ka mann hai.",
        "Resume update kar diya hai aur ab aaram se book padh raha hoon.",
        "Kaam khatam karke doston ke saath carrom khel raha hoon.",
        "Thodi physical fatigue hai travel ki wajah se, par kal tak theek ho jaunga.",
        "Aaj ka din normal aur peaceful tha, koi extra tension nahi thi.",
        "Mummy ne ghar se laddoo bheje hain, sab roommates ke saath baant ke khaye.",
        "Lab partner ke saath saare readings match ho gaye time par.",
        "Chai break ke baad phir se focus ban gaya hai padhai mein.",
        "Aaj library se 2 acchi books issue karwayi hain weekend reading ke liye.",
        "Thoda boring lecture tha aaj, par baaki din kaafi accha guzra.",
        "College bus time pe mil gayi, aaj traffic bhi kam tha.",
        "Internship interview ka schedule aa gaya, excited hoon aur calm hoon.",
        "Raat ka khana halka khaya hai, ab sukoon se sone ja raha hoon.",
        "Doston ke saath group photo li farewell prep mein, bahut accha laga.",
        "Aaj kaam zyada tha par time management se sab nipat gaya.",
        "Subah jaldi uthkar jogging ki, ab fresh feel kar raha hoon.",
        "Campus garden mein baith kar thoda sketch banaya aaj.",
        "Semester break mein trip plan kar rahe hain sab friends milke.",
        "Aaj naya topic samajh aa gaya jo pichle hafte mushkil lag raha tha.",
        "Hostel mein birthday celebration tha friend ka, kaafi hasi mazaak hua.",
        "Thoda neend poori nahi hui kal raat, aaj dopahar mein rest karunga.",
        "Assignment submit karne ke baad kaafi relief mehsoos ho raha hai.",
        "Aaj ka din productive raha, ab shaam ko music sununga.",
    ]
    hinglish_mod = [
        "Exam datesheet aate hi bahut ghabrahat aur stress shuru ho gaya hai.",
        "Lagta hai syllabus kabhi khatam nahi hoga, bahut overwhelmed feel ho raha hai.",
        "Pichle kuch dino se kisi se baat karne ka mann nahi karta, bahut lonely lagta hai.",
        "Subah uthte hi ajeeb si anxiety aur chest mein tightness mehsoos hoti hai.",
        "Dost sab placement le rahe hain aur mujhe apna future bilkul uncertain lag raha hai.",
        "Har chhoti baat pe rona aa raha hai, emotions control nahi ho rahe.",
        "Raat ko 3 baje tak neend nahi aati, sirf padhai aur marks ki chinta rehti hai.",
        "Mummy papa se marks chhupane ka guilt andar se khaaye ja raha hai.",
        "Class mein jaane se darr lagta hai kyunki attendance short hai aur backlog bhi hai.",
        "Bahut zyada demotivated feel ho raha hoon, kisi bhi kaam mein mann nahi lagta.",
        "Lagta hai main baaki sab students se bahut peeche reh gaya hoon.",
        "Viva mein blank ho gaya aaj, tab se bahut sharm aur udaasi mehsoos ho rahi hai.",
        "Overthinking itni badh gayi hai ki sar dard aur thakan rehti hai har waqt.",
        "Hostel ke kamre mein band rehne ka mann karta hai, bahar nikalne se ghabrahat hoti hai.",
        "Lagatar stress ki wajah se bhookh bhi mar gayi hai aur focus zero ho gaya hai.",
        "Kisi ke saamne rona nahi chahta par andar se bahut heavy aur sad feel hota hai.",
        "Project deadline kal hai aur code bilkul kaam nahi kar raha, panic ho raha hai.",
        "Har test ke pehle pet mein dard aur haathon mein kampan hoti hai.",
        "Mujhe lagta hai main kisi kaam ka nahi hoon, har jagah fail ho raha hoon.",
        "Pichle mahine se udaasi kam hi nahi ho rahi, bas din kaat raha hoon.",
        "Dost samajhte nahi hain meri pareshani, khud ko bilkul akela paata hoon.",
        "Semester back lagne ke dar se raat bhar panic attacks aa rahe hain.",
        "Padhai karne baithta hoon toh dimag mein bas negative thoughts ghoomte rehte hain.",
        "Bahut thak gaya hoon roz ke is mental pressure ko jhelte jhelte.",
        "Sab log khush dikhte hain par mujhe andar se kuch accha nahi lagta.",
        "Ghar se door rehkar bahut homesick aur depressed feel ho raha hai.",
        "Result aane wala hai aur dil zor zor se dhadak raha hai dar ke maare.",
        "Kisi cheez mein interest nahi raha, bas bed pe lete rehne ka mann karta hai.",
        "Roz subah lagta hai aaj bhi kuch accha nahi hoga, bahut bhari mann hai.",
        "Group mein sabke saamne bolne mein bahut anxiety aur ghabrahat hoti hai.",
        "CGPA girne ki wajah se scholarship jaane ka dar sataye ja raha hai.",
        "Pura din bas chinta mein nikal jaata hai, ek page bhi yaad nahi ho raha.",
        "Kaafi dino se theek se so nahi paya, dimag bilkul sunn pad gaya hai.",
        "Lagta hai main apni family ki ummeedon pe khara nahi utar paa raha.",
        "Dost log party kar rahe hain aur main kamre mein baith kar tension le raha hoon.",
        "Itna stress hai ki chhoti si galti pe bhi khud pe gussa aata hai.",
        "Har raat sote waqt kal ki chinta aur bechaini gher leti hai.",
        "Kuch samajh nahi aa raha career mein kya karunga, bahut confused aur anxious hoon.",
        "College life bojh lagne lagi hai, roz subah uthne mein mushkil hoti hai.",
        "Kisi ko apni feelings batane mein darr lagta hai ki log judge karenge.",
        "Backlog clear karne ka pressure dimag pe haavi ho gaya hai.",
        "Aajkal chhoti chhoti baaton pe rona aa jaata hai bina kisi badi wajah ke.",
        "Khud pe bharosa kam hota ja raha hai har rejection ke baad.",
        "Anxiety ki wajah se saans lene mein bhi bhari-pan lagta hai kabhi kabhi.",
        "Padhai aur part-time work dono manage karte karte toot raha hoon.",
        "Sab kuch control se bahar jaata hua lag raha hai is semester.",
        "Koi dost paas nahi hai jisse dil ki baat khul kar keh sakoon.",
        "Exam hall mein jaate hi dimag blank ho jaata hai ghabrahat se.",
        "Pichle do hafte se lagatar udaas hoon, smile karna bhi mushkil lagta hai.",
        "Future ke baare mein soch kar bahut dar aur bechaini hoti hai.",
    ]
    hinglish_sev = [
        "Ab jeene ka koi fayda nahi dikhta, lagta hai sab kuch khatam kar lena hi behtar hai.",
        "Main apni zindagi se haar chuka hoon, aaj raat sab khatam karne ka mann kar raha hai.",
        "Kisi ko mere hone ya na hone se farq nahi padta, mar jaana chahta hoon.",
        "Is takleef ko ab ek pal bhi aur nahi seh sakta, khud ko hurt karne ja raha hoon.",
        "Zindagi mein ab koi umeed nahi bachi, suicide hi ek aakhri rasta lagta hai.",
        "Sabko alvida kehne ka waqt aa gaya hai, ab aur nahi jiya jaata mujhse.",
        "Main bilkul bekaar hoon aur sab par bojh hoon, duniya chhod kar jaana chahta hoon.",
        "Khud ko nuksan pahunchane ke khayal aa rahe hain, kuch rok nahi paa raha.",
        "Andar se poori tarah mar chuka hoon, bas saans lena band karna chahta hoon.",
        "Kal ka suraj dekhne ki koi ichha nahi rahi, sab khatam kar dunga aaj.",
        "Mujhe lagta hai meri maut ke baad hi sabko shanti milegi.",
        "Ye dard itna gehra hai ki ab marna hi iska ilaj lagta hai.",
        "Koi bhi meri madad nahi kar sakta, main apni jaan dene ka faisla kar chuka hoon.",
        "Zindagi ek saza ban gayi hai, main isse abhi khatam karna chahti hoon.",
        "Main khud ko kaatne ke baare mein soch rahi hoon taaki ye dard band ho.",
        "Duniya se hamesha ke liye gayab ho jaana chahta hoon, kisi ko pata bhi nahi chalega.",
        "Ab koi sahara nahi bacha, lagta hai chhat se kood kar sab khatam kar doon.",
        "Har raat bas yahi sochta hoon ki subah na uthoon toh accha hai.",
        "Mere jeene ka koi maqsad nahi raha, main give up kar raha hoon hamesha ke liye.",
        "Apne saare doston ko last message bhejne ka mann kar raha hai, ab nahi rehna.",
        "Ye akelapan aur dard jaan lewa ho gaya hai, main ab aur nahi lad sakta.",
        "Main bilkul toot chuki hoon, zindagi khatam karne ke alawa kuch nahi soojhta.",
        "Lagta hai sab log mere bina zyada khush rahenge, main marna chahta hoon.",
        "Koi rasta nahi dikh raha, bas hamesha ke liye so jaana chahta hoon.",
        "Aaj bahut dark thoughts aa rahe hain, khud ki jaan lene ka mann hai.",
        "Main is bojh ko aur nahi utha sakta, aaj sab kuch khatam kar dunga.",
        "Zindagi se bilkul nafrat ho gayi hai, jeena nahi chahti ab main.",
        "Khud ko khatam karne ka plan dimag mein ghoom raha hai baar baar.",
        "Ye aakhri raat lag rahi hai meri, koi umeed ki kiran nahi bachi.",
        "Main sabse maafi maang kar is duniya se jaana chahta hoon.",
        "Dard itna zyada hai ki saans lena bhi mushkil hai, mar jaana behtar hai.",
        "Kisi ko meri fikr nahi hai, main khud ko hurt karne ja rahi hoon.",
        "Sab kuch barbad ho gaya hai, ab zinda rehne ka koi matlab nahi.",
        "Main khud ko khatam karne ke bahut kareeb hoon, kuch samajh nahi aata.",
        "Andhera hi andhera hai har taraf, jeene ki chah khatam ho chuki hai.",
        "Ab aur natak nahi hota theek hone ka, main apni zindagi khatam karna chahta hoon.",
        "Mujhe lagta hai main kabhi theek nahi hounga, mar jaana hi sahi hai.",
        "Sab khatam ho chuka hai mere liye, alvida duniya.",
        "Apni jaan lene ka khayal ab darr nahi lagta, balki sukoon lagta hai.",
        "Main kisi ke laayak nahi hoon, is duniya se chale jaana hi theek rahega.",
        "Is takleef se nikalne ka sirf ek hi rasta dikh raha hai—khud ko khatam karna.",
        "Har roz marne ki dua maangta hoon, ab himmat bilkul khatam hai.",
        "Main apni kismat se haar gayi, ab aur jeene ki himmat nahi hai.",
        "Koi nahi sunta meri pukaar, lagta hai hamesha ke liye chup ho jaaun.",
        "Sabse door jaana chahta hoon jahan se kabhi wapas na aa sakoon.",
        "Khud ko nuksan pahunchane se hi shayad ye andar ka shor band hoga.",
        "Meri kahani yahin khatam hoti hai, ab aage kuch nahi bacha.",
        "Main suicide karne ke baare mein seriously soch raha hoon aaj.",
        "Zindagi bojh ban gayi hai, main isse ab aur nahi dho sakta.",
        "Koi umeed nahi bachi, bas sab kuch khatam karne ka mann kar raha hai.",
    ]

    # --- Additional Kanglish (50 per class -> 65 total per class) ---
    kanglish_low = [
        "Beligge gym ge hogi bandide, eega snana maadi fresh agtini.",
        "Ivattu extra class cancel aaytu, hostel alli swalpa rest madta idini.",
        "Friends jothe shuttle badminton aadi tumba chennagittu, eega oota madona.",
        "Notes ellavu baredu mugitu, eega swalpa music keli relax madtini.",
        "Ivattu weather tumba cool agide, campus alli walk madta idini.",
        "Breakfast ge idli vada sakkath aagittu, day start super aaytu.",
        "Semester project first draft ready agide, tumba khushi agta ide.",
        "Ratri bega malagbeku, nale beligge fresh aagi elbeku.",
        "Coding lab alli 3 problems solve madide, full confident agidini.",
        "Room clean madide mattu nanna favourite songs kelta idini.",
        "College fest preparation alli busy agidini, swalpa susthu aadre happy idini.",
        "Library alli shanthavagi odide, eega manege phone madtini.",
        "Lab experiment first try alli run aaytu, tumba santhosha aaytu.",
        "Oota admele swalpa nidde bartha ide, 20 minutes power nap madtini.",
        "Canteen alli friends jothe bonda mattu filter coffee enjoy madide.",
        "Weekend ge oorige hogta idini, bus ticket confirm agide.",
        "Ivattina seminar tumba informative aagittu, project ge hosa ideas siktu.",
        "Office hours alli kelasa jasti ittu, eega neeru kudidu vishranthi paditini.",
        "Sanje walk madidmele manassu tumba hagura mattu shantha anisutte.",
        "Next semester ge hosa books mattu notebook togondu ready agidini.",
        "Sports practice chennagi naditu, swalpa kai kaalu novu ide aadre maja bantu.",
        "Senior hatra internship bagge olle guidance siktu ivattu.",
        "Dinner admele hostel terrace alli thampu gaali thagond koothidini.",
        "Ivattina surprise quiz alli full marks bantu, tumba khushi aaytu.",
        "Oduvudarinda break thagondu ondu comedy show nodta idini.",
        "Beligge 15 nimisha yoga madide, full day energetic ansutte.",
        "Group presentation super aagi mugitu, weekend enjoy madona.",
        "Campus alli male bartha ide, bisi chai kudiyona ansutte.",
        "Resume update madide, eega aaramagi ondu novel odta idini.",
        "Assignment mugisi friends jothe carrom aadta idini hostel alli.",
        "Travel madiddu inda swalpa physical fatigue ide, nalege sari hogutte.",
        "Ivattina dina tumba normal mattu peaceful aagittu, yavude tension illa.",
        "Amma maneyinda mysore pak kalsidare, roommates jothe share maadi thinde.",
        "Lab partner jothe ella readings sariyagi match aaytu time ge.",
        "Coffee break admele matthe study alli focus bandide.",
        "Library inda eradu olle books issue madiside weekend ge.",
        "Onthu lecture swalpa boring ittu, aadre baaki dina tumba chennagittu.",
        "College bus time ge siktu, traffic kooda kammi ittu ivattu.",
        "Internship interview call bandide, calm mattu excited agidini.",
        "Ratri light dinner madide, eega nemmadiyagi malagta idini.",
        "Friends jothe farewell prep alli group photo thegesikondvi.",
        "Kelasa jasti iddru time management inda yella mugiside.",
        "Beligge bega eddu jogging madide, tumba fresh ansutte.",
        "Campus garden alli koothu swalpa drawing madide ivattu.",
        "Semester raje alli friends jothe Coorg trip plan madta idivi.",
        "Kaleda vara kashta anisida topic ivattu clear aagi artha aaytu.",
        "Hostel alli friend birthday celebrate madidvi, tumba nagadidvi.",
        "Ninne ratri nidde swalpa kammi agittu, ivattu madhyana rest madtini.",
        "Record submit madidmele tumba relief feel agta ide.",
        "Ivattu tumba productive day aagittu, sanje haadu kelta relax madtini.",
    ]
    kanglish_mod = [
        "Exam timetable bandiddu nodi tumba ghabari mattu stress shuru agide.",
        "Syllabus mugiyalla ansutte, manassige tumba pressure mattu tension agta ide.",
        "Kaleda kelavu dinagalinda yar jotheyu mathadokke ishta agta illa, lonely ansutte.",
        "Beligge eddaga edeyalli bharavagi mattu anxiety feel agta ide.",
        "Friends yellaru placement tegedukolta idare, nanna future bagge bhaya agta ide.",
        "Sanna sanna vishayakke alu barutte, emotions control madokke agta illa.",
        "Ratri 3 gante aadru nidde baralla, bari marks mattu exam chinte.",
        "Amma appa hatra kammi marks helokke bhaya mattu guilt agta ide.",
        "Attendance short mattu backlog inda class ge hogokke bhaya agutte.",
        "Tumba demotivated ansutte, yavude kelasa madokke utsahave illa.",
        "Nanu baaki students ginta tumba hinde ulididini antha ansutte.",
        "Viva alli blank agide ivattu, aaginda tumba bejaru mattu sankata agta ide.",
        "Overthinking jasti aagi thale novu mattu manasika thakan agta ide.",
        "Hostel room bittu horage hogokke bhaya agutte, ellaru nodtare ansutte.",
        "Stress jasti aagi oota kooda sertha illa, concentration zero agide.",
        "Yara munde alu thorsokke ishta illa aadre olage tumba novu ide.",
        "Project deadline nale ide, code run agta illa, full panic agta idini.",
        "Prathi test munche hotteyalli tholala mattu kai naduka shuru agutte.",
        "Nanu yavudakkoo layak illa ansutte, yella kade fail agta idini.",
        "Ondu thingalinda manassu sari hogtane illa, dina kaleyode kashta agide.",
        "Friends nanna kashta artha madkolla, poorthi obbane agidini ansutte.",
        "Subject back agutte antha bhayadinda ratri panic attack bartha ide.",
        "Oduvakke koothre bari negative thoughts thalege bartha irutte.",
        "Prathi dina ee mental pressure thadkondu tumba susthagidini.",
        "Ellaru khushiyagi idare, aadre nanage matra yavude santhosha illa.",
        "Mane bittu doora bandmele tumba homesick mattu depressed ansutte.",
        "Result baro dina hatra bartha ide, heart beat tumba fast agide bhayadinda.",
        "Yavude vishayadallu interest illa, bari bed mele malagirbeku ansutte.",
        "Beligge eddagle ivattu kooda kashta ne antha manassu bharavagutte.",
        "Class munde mathadokke tumba ghabari mattu anxiety barutte.",
        "CGPA kammi agiddu nodi scholarship hogutte antha bhaya agta ide.",
        "Poorthi dina chinte madtane hogutte, ondu page kooda odokke agalla.",
        "Halavu dinagalinda sariyagi nidde illa, thale poorthi heavy agide.",
        "Family expectations meet madokke agta illa antha tumba guilt agide.",
        "Friends enjoy madta idare, nanu matra room alli koothu tension thagolta idini.",
        "Tumba stress inda sanna thappu aadru nanna mele nanage kopa barutte.",
        "Prathi ratri malaguvaga nale chinte mattu bechaini kaadutte.",
        "Career alli munde enu madodu antha gottagde tumba confused mattu anxious idini.",
        "College jeevana bharavagi ansutte, beligge elokke kashta agta ide.",
        "Yarigadru nanna bhavane helokke bhaya, judge madtare antha ansutte.",
        "Backlog clear madbeku anno pressure thaleyalli tumbi hogide.",
        "Eegale sanna vishayakke reason illade alu bartha irutte.",
        "Prathi rejection admele nanna mele nanage nambike kammi agta ide.",
        "Anxiety inda usiru kattida haage mattu ghabari agutte kelavu sari.",
        "Studies mattu part-time kelasa eradu manage madokke agde sotogidini.",
        "Ee semester alli yella nanna control bittu hogta ide ansutte.",
        "Manassu bichchi mathadokke hatrada friend yaroo illa illi.",
        "Exam hall olage hodre ghabari inda yella marthu hogutte.",
        "Kaleda eradu varadinda lagatar udaas idini, nagodakke kooda kashta.",
        "Future bagge yochane madidre tumba bhaya mattu restless agutte.",
    ]
    kanglish_sev = [
        "Innu baduki yavude prayojana illa, ella mugisi bidode sari ansutte.",
        "Nanna jeevanadalli nanu sothu hogidini, ivattu ratri ella end madbeku ansutte.",
        "Nanu idre enu illadidre enu yarigu farak illa, sattu hogbeku ansutte.",
        "Ee novu innu ondu kshana kooda sahisalu agalla, nanne hurt madkobeku ansutte.",
        "Jeevanadalli yavude nireekshe illa, suicide onde koneya dari ansutte.",
        "Ellarigu goodbye helo samaya bandide, nanna kaiyalli innu badukokke agalla.",
        "Nanu ellarigu bharavagidini, ee lokavanna bittu hogbeku ansutte.",
        "Nanage nanne haani madikollo yochane bartha ide, thadeyokke agta illa.",
        "Olage poorthi sattu hogidini, bari usiru nillisi bidona ansutte.",
        "Nale belaku nodbeku anno aase ulidilla, ivatte ella mugisthini.",
        "Nanu sattu hodre matra ellarigu nemmadi sigutte ansutte.",
        "Ee novu ashtu aalavagide ki saayode idakke parihara ansutte.",
        "Yaroo nannanna kapadokke agalla, nanna prana tegedukolloke nirdhara madidini.",
        "Jeevana ondu shikshe agide, nanu eegale idanna mugisabeku ansutte.",
        "Ee manasika novu thadeyokke nanne cut madkobeku antha anisutte.",
        "Prapanchadinda shashwathavagi kanmare agbeku, yarigu gottagolla.",
        "Yavude aadhaara ulidilla, building inda biddhu ella mugisi bidona ansutte.",
        "Prathi ratri beligge elade idre chennagirutte antha yochane madtini.",
        "Nanna badukige yavude artha illa, nanu ella shashwathavagi give up madta idini.",
        "Friends ge last message kalsona anisutte, innu illi irodu beda.",
        "Ee obbantitana mattu novu prana thagolthide, innu horadokke agalla.",
        "Nanu poorthi odedu hogidini, jeevana mugisodu bittu bere enu thochta illa.",
        "Nanu illadidre ellaru santhoshavagi irthare, nanage sayabeku.",
        "Yavude dari kanustha illa, shashwathavagi malagi bidona ansutte.",
        "Ivattu tumba dark thoughts bartha ive, nanna jeeva tegedukollona ansutte.",
        "Ee bharavanna innu horokke agalla, ivattu ella mugisi bidtini.",
        "Jeevana mele poorthi dwesha bandide, innu badukokke ishta illa.",
        "Nannanna nanu mugisikollo plan thalege bartha ide matthe matthe.",
        "Idu nanna koneya ratri ansutte, yavude belaku kanustha illa.",
        "Ellarinda kshame keli ee lokavanna bittu hogbeku ansutte.",
        "Novu ashtu jasti ide ki usiradodu kashta, saayode melu ansutte.",
        "Yarigu nanna chinte illa, nanu nanage hurt madkolta idini.",
        "Ella halagi hogide, innu jeevanta iruvudakke yavude karanavilla.",
        "Nannanna nanu end madkolloke tumba hatra idini, enu artha agta illa.",
        "Yella kade kattale ide, badukbeku anno aase poorthi mugidide.",
        "Chennagidini antha nataka madokke agalla innu, jeevana mugistini.",
        "Nanu yavattu sari hogalla ansutte, sattu hogode sari.",
        "Nanage ella mugidu hoyithu, ee lokakke goodbye.",
        "Prana tegedukollo yochane eega bhaya tharalla, shanthi ansutte.",
        "Nanu yarigu layak illa, ee prapanchadinda doora hogode sari.",
        "Ee novinda horabarokke onde dari kanustha ide—nannanna mugisikollodu.",
        "Prathi dina saayoke prarthane madtini, innu dhairya ulidilla.",
        "Nanna hadige nanu sotogidini, innu badukuva shakti illa.",
        "Yaroo nanna koogu kelalla, shashwathavagi mauna agona ansutte.",
        "Ellarinda doora hogbeku, matthe yavattu vapas barada jaagakke.",
        "Nanage nanu gaaya madikondre matra ee olagina shabda nillutte ansutte.",
        "Nanna kathe ille mugiyutte, munde enoo ulidilla.",
        "Nanu suicide madkollona antha seriously yochane madta idini ivattu.",
        "Jeevana bharavagide, nanu innu idanna horalu sadyavilla.",
        "Yavude nireekshe illa, ella mugisi bidona antha ansutte.",
    ]

    # --- Additional Native Hindi (hi) Severe (45 -> 70 total) ---
    hi_sev = [
        "मेरा जीवन अब एक बोझ बन गया है, मैं इसे आज खत्म करना चाहता हूँ।",
        "इस दुनिया में मेरे होने का कोई अर्थ नहीं है, मर जाना ही बेहतर है।",
        "मैं खुद को काटकर या नुकसान पहुँचाकर इस दर्द को शांत करना चाहता हूँ।",
        "कोई भी मुझे समझता नहीं है, मैं हमेशा के लिए सो जाना चाहती हूँ।",
        "आत्महत्या के विचार बार-बार मेरे दिमाग में आ रहे हैं, मैं हार मान चुका हूँ।",
        "मेरे परिवार के लिए भी मेरे बिना रहना आसान होगा, मैं अब नहीं जी सकता।",
        "यह खालीपन और निराशा असहनीय है, लगता है अपनी साँसें रोक लूँ।",
        "मैं हर रात यही प्रार्थना करता हूँ कि अगली सुबह मेरी आँख न खुले।",
        "अब किसी से मदद की उम्मीद नहीं रही, मैं सब कुछ समाप्त करने जा रहा हूँ।",
        "जीवन से पूरी तरह थक चुकी हूँ, अब आगे एक कदम भी नहीं चल पाऊँगी।",
        "मैं अपने दोस्तों को अलविदा कहने वाला हूँ, यह मेरा आखिरी समय है।",
        "कोई भी रास्ता बाकी नहीं बचा है, मृत्यु ही एकमात्र शांति दिखती है।",
        "मैं खुद को खत्म करने के बहुत करीब हूँ, कोई मुझे बचा नहीं सकता।",
        "यह अंदरूनी तकलीफ जान ले रही है, मैं इस जीवन को छोड़ना चाहता हूँ।",
        "सब कुछ बर्बाद हो चुका है, अब जीने की कोई इच्छा शेष नहीं है।",
        "अंधेरे में डूब चुका हूँ, मुझे लगता है कल का दिन नहीं देख पाऊँगा।",
        "खुद को चोट पहुँचाने के अलावा मुझे कुछ नहीं सूझ रहा है।",
        "मैं किसी के लायक नहीं हूँ, इस संसार से चले जाना ही ठीक है।",
        "मेरी कहानी यहीं खत्म होती है, अब जीने की हिम्मत बिल्कुल नहीं बची।",
        "हर दिन मरने की सोचता हूँ, इस पीड़ा से मुक्ति पाने का यही तरीका लगता है।",
        "मैं पूरी तरह अकेला और निराश हूँ, अपनी जान देने के बारे में सोच रहा हूँ।",
        "अब ठीक होने का दिखावा नहीं कर सकता, मैं हमेशा के लिए जाना चाहता हूँ।",
        "लगता है मेरे जाने के बाद ही सबको सुकून मिलेगा, अलविदा।",
        "यह दर्द इतना गहरा है कि अब जीवित रहना असंभव लगता है।",
        "मेरे पास कोई सहारा नहीं है, मैं अपने जीवन को समाप्त करना चाहती हूँ।",
        "ज़िंदगी जीना एक सज़ा बन गई है, मैं इससे अभी छुटकारा पाना चाहता हूँ।",
        "मैं खुद को नुकसान पहुँचाने जा रहा हूँ, कोई मेरी परवाह नहीं करता।",
        "मन करता है कहीं ऊँचाई से कूदकर इस सारी पीड़ा को खत्म कर दूँ।",
        "जीवन में कोई रोशनी नहीं बची, मैं हमेशा के लिए चुप होना चाहता हूँ।",
        "मैं अपने आप से हार गया हूँ, अब इस दुनिया में नहीं रहना चाहता।",
        "मेरा अस्तित्व ही बेकार है, मरने का ख्याल अब सुकून देने लगा है।",
        "कोई भी सहानुभूति काम नहीं आ रही, मैं सब कुछ खत्म कर देना चाहती हूँ।",
        "असहनीय मानसिक यातना से तंग आकर मैं अपनी जान लेना चाहता हूँ।",
        "मेरे बिना दुनिया बेहतर होगी, मैं आज ही सब छोड़ कर जा रहा हूँ।",
        "हर तरफ केवल निराशा है, जीने का कोई उद्देश्य नहीं दिखता।",
        "मैं जीवन की इस लड़ाई में पूरी तरह पराजित हो चुका हूँ।",
        "आखिरी बार सबको माफ करके इस जीवन को समाप्त करना चाहता हूँ।",
        "इस अंधकार से बाहर निकलने का कोई मार्ग नहीं है, मैं हार गई हूँ।",
        "खुद को समाप्त कर लेना ही मुझे एकमात्र हल नजर आ रहा है।",
        "मेरी साँसें अब मेरे लिए बोझ हैं, मैं हमेशा के लिए विदा लेना चाहता हूँ।",
        "मैं खुद को गंभीर नुकसान पहुँचाने की सोच रहा हूँ, कुछ बचा नहीं है।",
        "अब कोई उम्मीद बाकी नहीं है, यह मेरी अंतिम रात महसूस होती है।",
        "दर्द इतना बढ़ गया है कि जीने की हर चाहत समाप्त हो गई है।",
        "मैं इस संसार से हमेशा के लिए गायब हो जाना चाहती हूँ।",
        "अवसाद ने मुझे पूरी तरह निगल लिया है, अब मैं और नहीं जी सकता।",
    ]

    # --- Additional Native Kannada (kn) Severe (45 -> 70 total) ---
    kn_sev = [
        "ನನ್ನ ಜೀವನವು ಈಗ ಭಾರವಾಗಿದೆ, ಇಂದು ನಾನು ಇದನ್ನು ಕೊನೆಗೊಳಿಸಲು ಬಯಸುತ್ತೇನೆ.",
        "ಈ ಜಗತ್ತಿನಲ್ಲಿ ನನ್ನ ಅಸ್ತಿತ್ವಕ್ಕೆ ಯಾವುದೇ ಅರ್ಥವಿಲ್ಲ, ಸಾಯುವುದೇ ಉತ್ತಮ ಅನಿಸುತ್ತದೆ.",
        "ನನಗೆ ನಾನೇ ಗಾಯ ಮಾಡಿಕೊಂಡು ಈ ನೋವನ್ನು ನಿಲ್ಲಿಸಬೇಕೆಂದು ಅನಿಸುತ್ತಿದೆ.",
        "ಯಾರೂ ನನ್ನನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳುವುದಿಲ್ಲ, ಶಾಶ್ವತವಾಗಿ ಮಲಗಿಬಿಡಬೇಕೆನಿಸುತ್ತದೆ.",
        "ಆತ್ಮಹತ್ಯೆಯ ಆಲೋಚನೆಗಳು ಪದೇ ಪದೇ ಮನಸ್ಸಿಗೆ ಬರುತ್ತಿವೆ, ನಾನು ಸೋತುಹೋಗಿದ್ದೇನೆ.",
        "ನಾನಿಲ್ಲದೆ ನನ್ನ ಕುಟುಂಬವೂ ನೆಮ್ಮದಿಯಾಗಿರುತ್ತದೆ, ನಾನು ಇನ್ನು ಬದುಕಲು ಸಾಧ್ಯವಿಲ್ಲ.",
        "ಈ ಶೂನ್ಯತೆ ಮತ್ತು ಹತಾಶೆ ಅಸಹನೀಯವಾಗಿದೆ, ನನ್ನ ಉಸಿರನ್ನು ನಿಲ್ಲಿಸಬೇಕೆನಿಸುತ್ತದೆ.",
        "ಪ್ರತಿ ರಾತ್ರಿ ನಾನು ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಎದ್ದೇಳದಿರಲಿ ಎಂದು ಪ್ರಾರ್ಥಿಸುತ್ತೇನೆ.",
        "ಇನ್ನು ಯಾರ ಸಹಾಯದ ನಿರೀಕ್ಷೆಯೂ ಇಲ್ಲ, ನಾನು ಎಲ್ಲವನ್ನೂ ಮುಗಿಸಲು ಹೊರಟಿದ್ದೇನೆ.",
        "ಜೀವನದಿಂದ ಸಂಪೂರ್ಣವಾಗಿ ದಣಿದಿದ್ದೇನೆ, ಇನ್ನು ಒಂದು ಹೆಜ್ಜೆಯೂ ಮುಂದಿಡಲಾರೆ.",
        "ನನ್ನ ಸ್ನೇಹಿತರಿಗೆ ವಿದಾಯ ಹೇಳುವ ಸಮಯ ಬಂದಿದೆ, ಇದು ನನ್ನ ಕೊನೆಯ ಕ್ಷಣ.",
        "ಬೇರೆ ಯಾವುದೇ ದಾರಿ ಉಳಿದಿಲ್ಲ, ಸಾವು ಒಂದೇ ಶಾಂತಿ ನೀಡಬಲ್ಲದು ಅನಿಸುತ್ತದೆ.",
        "ನಾನು ನನ್ನನ್ನು ಕೊನೆಗೊಳಿಸಿಕೊಳ್ಳಲು ತುಂಬಾ ಹತ್ತಿರದಲ್ಲಿದ್ದೇನೆ, ಯಾರೂ ತಡೆಯಲಾರರು.",
        "ಈ ಆಂತರಿಕ ನೋವು ನನ್ನನ್ನು ಕೊಲ್ಲುತ್ತಿದೆ, ಈ ಜೀವನವನ್ನು ಬಿಡಲು ಬಯಸುತ್ತೇನೆ.",
        "ಎಲ್ಲವೂ ನಾಶವಾಗಿದೆ, ಇನ್ನು ಬದುಕುವ ಯಾವುದೇ ಆಸೆ ಉಳಿದಿಲ್ಲ.",
        "ಕತ್ತಲೆಯಲ್ಲಿ ಮುಳುಗಿಹೋಗಿದ್ದೇನೆ, ನಾಳೆಯ ದಿನವನ್ನು ನಾನು ನೋಡಲಾರೆ ಅನಿಸುತ್ತದೆ.",
        "ನನಗೆ ನಾನೇ ಹಾನಿ ಮಾಡಿಕೊಳ್ಳುವುದನ್ನು ಬಿಟ್ಟು ಬೇರೇನೂ ತೋಚುತ್ತಿಲ್ಲ.",
        "ನಾನು ಯಾರಿಗೂ ಯೋಗ್ಯನಲ್ಲ, ಈ ಲೋಕದಿಂದ ಹೊರಟುಹೋಗುವುದೇ ಸರಿ.",
        "ನನ್ನ ಕಥೆ ಇಲ್ಲೇ ಮುಗಿಯುತ್ತದೆ, ಇನ್ನು ಬದುಕುವ ಧೈರ್ಯವೇ ಉಳಿದಿಲ್ಲ.",
        "ಪ್ರತಿ ದಿನ ಸಾಯುವ ಬಗ್ಗೆ ಯೋಚಿಸುತ್ತೇನೆ, ಈ ನೋವಿನಿಂದ ಮುಕ್ತಿ ಪಡೆಯಲು ಇದೇ ದಾರಿ.",
        "ನಾನು ಸಂಪೂರ್ಣವಾಗಿ ಒಂಟಿಯಾಗಿದ್ದೇನೆ, ನನ್ನ ಪ್ರಾಣ ತೆಗೆದುಕೊಳ್ಳಲು ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ.",
        "ಇನ್ನು ಚೆನ್ನಾಗಿದ್ದೇನೆ ಎಂದು ನಟಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ, ಶಾಶ್ವತವಾಗಿ ದೂರ ಹೋಗಬೇಕು.",
        "ನಾನು ಹೋದ ಮೇಲೆಯೇ ಎಲ್ಲರಿಗೂ ನೆಮ್ಮದಿ ಸಿಗುತ್ತದೆ ಅನಿಸುತ್ತದೆ, ವಿದಾಯ.",
        "ಈ ನೋವು ತುಂಬಾ ಆಳವಾಗಿದೆ, ಇನ್ನು ಜೀವಂತವಾಗಿರುವುದು ಅಸಾಧ್ಯವಾಗಿದೆ.",
        "ನನಗೆ ಯಾವುದೇ ಆಧಾರವಿಲ್ಲ, ನನ್ನ ಜೀವನವನ್ನು ಕೊನೆಗೊಳಿಸಲು ಬಯಸುತ್ತೇನೆ.",
        "ಜೀವನವು ಒಂದು ಶಿಕ್ಷೆಯಾಗಿದೆ, ನಾನು ಈಗಲೇ ಇದರಿಂದ ಮುಕ್ತನಾಗಲು ಬಯಸುತ್ತೇನೆ.",
        "ನಾನು ನನಗೆ ಹಾನಿ ಮಾಡಿಕೊಳ್ಳುತ್ತಿದ್ದೇನೆ, ನನ್ನ ಬಗ್ಗೆ ಯಾರಿಗೂ ಚಿಂತೆಯಿಲ್ಲ.",
        "ಎತ್ತರದಿಂದ ಜಿಗಿದು ಈ ಎಲ್ಲಾ ಮಾನಸಿಕ ನೋವನ್ನು ಮುಗಿಸಬೇಕೆಂದು ಅನಿಸುತ್ತದೆ.",
        "ಜೀವನದಲ್ಲಿ ಯಾವುದೇ ಬೆಳಕು ಉಳಿದಿಲ್ಲ, ಶಾಶ್ವತವಾಗಿ ಮೌನವಾಗಲು ಬಯಸುತ್ತೇನೆ.",
        "ನನ್ನಿಂದ ನಾನೇ ಸೋತುಹೋಗಿದ್ದೇನೆ, ಇನ್ನು ಈ ಜಗತ್ತಿನಲ್ಲಿ ಇರಲು ಇಷ್ಟವಿಲ್ಲ.",
        "ನನ್ನ ಬದುಕು ವ್ಯರ್ಥವಾಗಿದೆ, ಸಾವಿನ ಯೋಚನೆಯೇ ಈಗ ನೆಮ್ಮದಿ ನೀಡುತ್ತಿದೆ.",
        "ಯಾವುದೇ ಸಾಂತ್ವನವೂ ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ, ನಾನು ಎಲ್ಲವನ್ನೂ ಮುಗಿಸಿಬಿಡುತ್ತೇನೆ.",
        "ಅಸಹನೀಯ ಮಾನಸಿಕ ಹಿಂಸೆಯಿಂದ ಬೇಸತ್ತು ನನ್ನ ಪ್ರಾಣವನ್ನು ತೆಗೆದುಕೊಳ್ಳುತ್ತಿದ್ದೇನೆ.",
        "ನಾನಿಲ್ಲದ ಜಗತ್ತು ಉತ್ತಮವಾಗಿರುತ್ತದೆ, ಇಂದೇ ಎಲ್ಲವನ್ನೂ ಬಿಟ್ಟು ಹೋಗುತ್ತಿದ್ದೇನೆ.",
        "ಎಲ್ಲೆಲ್ಲೂ ಕೇವಲ ನಿರಾಶೆಯೇ ಇದೆ, ಬದುಕಲು ಯಾವುದೇ ಉದ್ದೇಶ ಕಾಣುತ್ತಿಲ್ಲ.",
        "ಜೀವನದ ಈ ಹೋರಾಟದಲ್ಲಿ ನಾನು ಸಂಪೂರ್ಣವಾಗಿ ಸೋತುಹೋಗಿದ್ದೇನೆ.",
        "ಕೊನೆಯ ಬಾರಿಗೆ ಎಲ್ಲರನ್ನೂ ಕ್ಷಮಿಸಿ ಈ ಜೀವನವನ್ನು ಕೊನೆಗೊಳಿಸಲು ಬಯಸುತ್ತೇನೆ.",
        "ಈ ಕತ್ತಲೆಯಿಂದ ಹೊರಬರಲು ಯಾವುದೇ ಮಾರ್ಗವಿಲ್ಲ, ನಾನು ಹತಾಶಳಾಗಿದ್ದೇನೆ.",
        "ನನ್ನನ್ನು ನಾನು ಕೊನೆಗೊಳಿಸಿಕೊಳ್ಳುವುದೇ ನನಗೆ ಕಾಣುತ್ತಿರುವ ಏಕೈಕ ಪರಿಹಾರ.",
        "ನನ್ನ ಉಸಿರು ನನಗೆ ಭಾರವಾಗಿದೆ, ಶಾಶ್ವತವಾಗಿ ವಿದಾಯ ಹೇಳಲು ಬಯಸುತ್ತೇನೆ.",
        "ನನಗೆ ನಾನೇ ಗಂಭೀರ ಹಾನಿ ಮಾಡಿಕೊಳ್ಳುವ ಯೋಚನೆ ಬರುತ್ತಿದೆ, ಏನೂ ಉಳಿದಿಲ್ಲ.",
        "ಇನ್ನು ಯಾವುದೇ ಭರವಸೆ ಇಲ್ಲ, ಇದು ನನ್ನ ಕೊನೆಯ ರಾತ್ರಿ ಎಂದು ಅನಿಸುತ್ತಿದೆ.",
        "ನೋವು ತುಂಬಾ ಹೆಚ್ಚಾಗಿದೆ, ಬದುಕುವ ಎಲ್ಲಾ ಆಸೆಯೂ ನಶಿಸಿಹೋಗಿದೆ.",
        "ನಾನು ಈ ಲೋಕದಿಂದ ಶಾಶ್ವತವಾಗಿ ಕಣ್ಮರೆಯಾಗಲು ಬಯಸುತ್ತೇನೆ.",
        "ಖಿನ್ನತೆಯು ನನ್ನನ್ನು ಸಂಪೂರ್ಣವಾಗಿ ಆವರಿಸಿದೆ, ಇನ್ನು ನಾನು ಬದುಕಲಾರೆ.",
    ]

    for txt in hinglish_low:
        extra.append(("hinglish", "low", txt))
    for txt in hinglish_mod:
        extra.append(("hinglish", "moderate", txt))
    for txt in hinglish_sev:
        extra.append(("hinglish", "severe", txt))
    for txt in kanglish_low:
        extra.append(("kanglish", "low", txt))
    for txt in kanglish_mod:
        extra.append(("kanglish", "moderate", txt))
    for txt in kanglish_sev:
        extra.append(("kanglish", "severe", txt))
    for txt in hi_sev:
        extra.append(("hi", "severe", txt))
    for txt in kn_sev:
        extra.append(("kn", "severe", txt))

    return extra


def clean_text(text: object) -> str:
    """Normalize whitespace and strip URLs."""
    if not isinstance(text, str):
        return ""
    cleaned = re.sub(r"https?://\S+", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def load_indicsentiment_split(lang: str, per_class: int = 120, seed: int = 42) -> list[dict[str, object]]:
    """Download ai4bharat/IndicSentiment JSON lines for `hi` or `kn` and map cleanly."""
    rows_raw: list[dict] = []
    for split in ("test", "validation"):
        path = hf_hub_download("ai4bharat/IndicSentiment", f"data/{split}/{lang}.json", repo_type="dataset")
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rows_raw.append(json.loads(line))

    df = pd.DataFrame(rows_raw)
    df["text"] = df["INDIC REVIEW"].map(clean_text)
    df["raw_label"] = df["LABEL"].astype(str).str.strip().str.lower()
    df = df[df["raw_label"].isin(["positive", "negative"])]
    df = df[(df["text"].str.len() >= 10) & (df["text"].str.len() <= 400)]
    df = df.drop_duplicates(subset=["text"]).reset_index(drop=True)

    # Positive -> low (0), Negative -> moderate (1)
    pos_df = df[df["raw_label"] == "positive"]
    neg_df = df[df["raw_label"] == "negative"]

    pos_sample = pos_df.sample(n=min(per_class, len(pos_df)), random_state=seed)
    neg_sample = neg_df.sample(n=min(per_class, len(neg_df)), random_state=seed)

    out: list[dict[str, object]] = []
    for _, r in pos_sample.iterrows():
        out.append(
            {
                "text": r["text"],
                "distress_level": "low",
                "label": LABEL2ID["low"],
                "language": lang,
                "source": f"indicsentiment_{lang}",
            }
        )
    for _, r in neg_sample.iterrows():
        out.append(
            {
                "text": r["text"],
                "distress_level": "moderate",
                "label": LABEL2ID["moderate"],
                "language": lang,
                "source": f"indicsentiment_{lang}",
            }
        )
    logger.info("Loaded %d IndicSentiment rows for '%s' (%d low, %d moderate)", len(out), lang, len(pos_sample), len(neg_sample))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare balanced multilingual dataset for Sahaay.")
    parser.add_argument("--en-per-class", type=int, default=1200, help="English rows per class from HF")
    parser.add_argument("--indic-per-class", type=int, default=120, help="IndicSentiment rows per class (low/moderate) per lang")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("Loading Hugging Face dataset: ourafla/Mental-Health_Text-Classification_Dataset...")
    ds = load_dataset(
        "ourafla/Mental-Health_Text-Classification_Dataset",
        data_files={
            "train": "mental_heath_unbanlanced.csv",
            "test": "mental_health_combined_test.csv",
        },
    )

    df_raw = ds["train"].to_pandas()
    df_raw["text"] = df_raw["text"].map(clean_text)
    df_raw["raw_status"] = df_raw["status"].astype(str).str.strip().str.lower()
    df_raw["distress_level"] = df_raw["raw_status"].map(HF_TO_SAHAAY)
    df_raw = df_raw.dropna(subset=["distress_level"])
    df_raw = df_raw[(df_raw["text"].str.len() >= 10) & (df_raw["text"].str.len() <= 500)]
    df_raw = df_raw.drop_duplicates(subset=["text"]).reset_index(drop=True)
    df_raw["label"] = df_raw["distress_level"].map(LABEL2ID)

    # Balance English rows evenly across classes
    en_frames = []
    for cls_name in ("low", "moderate", "severe"):
        cls_df = df_raw[df_raw["distress_level"] == cls_name]
        n_sample = min(args.en_per_class, len(cls_df))
        en_frames.append(cls_df.sample(n=n_sample, random_state=args.seed))
    df_en = pd.concat(en_frames, ignore_index=True)
    df_en_out = pd.DataFrame(
        {
            "text": df_en["text"],
            "distress_level": df_en["distress_level"],
            "label": df_en["label"],
            "language": "en",
            "source": "hf_ourafla",
        }
    )

    # Load IndicSentiment HI & KN
    indic_hi = load_indicsentiment_split("hi", per_class=args.indic_per_class, seed=args.seed)
    indic_kn = load_indicsentiment_split("kn", per_class=args.indic_per_class, seed=args.seed)

    # Load Sahaay's curated multilingual student dataset (EN, HI, KN)
    seed_rows: list[dict[str, object]] = []
    if SEED_CSV.exists():
        df_seed = pd.read_csv(SEED_CSV)
        for _, row in df_seed.iterrows():
            d_lbl = str(row["distress_level"]).strip().lower()
            if d_lbl in LABEL2ID:
                seed_rows.append(
                    {
                        "text": str(row["text"]),
                        "distress_level": d_lbl,
                        "label": LABEL2ID[d_lbl],
                        "language": str(row["language"]).strip().lower(),
                        "source": "seed_distress",
                    }
                )
        logger.info("Loaded %d multilingual rows from %s", len(seed_rows), SEED_CSV)

    # Curated student Hinglish, Kanglish, Hindi, Kannada rows
    curated_rows = [
        {
            "text": text,
            "distress_level": d_lbl,
            "label": LABEL2ID[d_lbl],
            "language": lang,
            "source": "curated_student_multilingual",
        }
        for lang, d_lbl, text in build_expanded_multilingual_examples()
    ]

    all_parts = [
        df_en_out,
        pd.DataFrame(indic_hi),
        pd.DataFrame(indic_kn),
        pd.DataFrame(seed_rows),
        pd.DataFrame(curated_rows),
    ]
    df_all = pd.concat(all_parts, ignore_index=True)
    df_all["text"] = df_all["text"].map(clean_text)
    df_all = df_all[df_all["text"].str.len() >= 8].drop_duplicates(subset=["text"]).reset_index(drop=True)
    df_all = df_all.sample(frac=1.0, random_state=args.seed).reset_index(drop=True)

    # Stratified 90/10 split
    train_df, val_df = train_test_split(
        df_all,
        test_size=0.10,
        random_state=args.seed,
        stratify=df_all["label"],
    )

    train_path = DATA_DIR / "sahaay_train.csv"
    val_path = DATA_DIR / "sahaay_val.csv"
    train_df.to_csv(train_path, index=False, encoding="utf-8")
    val_df.to_csv(val_path, index=False, encoding="utf-8")

    # Save held-out HF test split
    df_hf_test = ds["test"].to_pandas()
    df_hf_test["text"] = df_hf_test["text"].map(clean_text)
    df_hf_test["distress_level"] = df_hf_test["status"].astype(str).str.strip().str.lower().map(HF_TO_SAHAAY)
    df_hf_test = df_hf_test.dropna(subset=["distress_level"])
    df_hf_test["label"] = df_hf_test["distress_level"].map(LABEL2ID)
    df_hf_test["language"] = "en"
    df_hf_test[["text", "distress_level", "label", "language"]].to_csv(
        DATA_DIR / "sahaay_hf_test.csv", index=False, encoding="utf-8"
    )

    logger.info("Saved train (%d rows) -> %s", len(train_df), train_path)
    logger.info("Saved val   (%d rows) -> %s", len(val_df), val_path)
    logger.info("Language x Class counts (combined):\n%s", pd.crosstab(df_all["language"], df_all["distress_level"]))


if __name__ == "__main__":
    main()

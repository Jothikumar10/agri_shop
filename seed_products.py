"""Seed MongoDB with 100 curated agriculture products mapped to all 28 YOLO classes.

Generates clean, crisp local product packaging images (PNG) in static/uploads/
so every product renders reliably offline with zero external image failures.
Idempotent: running multiple times updates existing products instead of duplicating.
"""

import os
import re
from pathlib import Path
from pymongo import MongoClient
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")

# Exact disease class groups from data.yaml
APPLE_SCAB = "Apple Scab Leaf"
APPLE_RUST = "Apple rust leaf"
BELL_SPOT = "Bell_pepper leaf spot"
CORN_GRAY = "Corn Gray leaf spot"
CORN_BLIGHT = "Corn leaf blight"
CORN_RUST = "Corn rust leaf"
POTATO_EARLY = "Potato leaf early blight"
POTATO_LATE = "Potato leaf late blight"
SQUASH_MILDEW = "Squash Powdery mildew leaf"
TOMATO_EARLY = "Tomato Early blight leaf"
TOMATO_SEPTORIA = "Tomato Septoria leaf spot"
TOMATO_BACTERIAL = "Tomato leaf bacterial spot"
TOMATO_LATE = "Tomato leaf late blight"
TOMATO_MOSAIC = "Tomato leaf mosaic virus"
TOMATO_YELLOW = "Tomato leaf yellow virus"
TOMATO_MOLD = "Tomato mold leaf"
GRAPE_BLACK_ROT = "grape leaf black rot"

ALL_DISEASE_CLASSES = [
    APPLE_SCAB, APPLE_RUST, BELL_SPOT, CORN_GRAY, CORN_BLIGHT, CORN_RUST,
    POTATO_EARLY, POTATO_LATE, SQUASH_MILDEW, TOMATO_EARLY, TOMATO_SEPTORIA,
    TOMATO_BACTERIAL, TOMATO_LATE, TOMATO_MOSAIC, TOMATO_YELLOW, TOMATO_MOLD,
    GRAPE_BLACK_ROT,
]

HEALTHY_CLASSES = [
    "Apple leaf", "Bell_pepper leaf", "Blueberry leaf", "Cherry leaf",
    "Peach leaf", "Potato leaf", "Raspberry leaf", "Soyabean leaf",
    "Strawberry leaf", "Tomato leaf", "grape leaf",
]

# Category styling (primary, dark, light, badge text, packaging shape)
CATEGORY_STYLES = {
    "Fungicide":      {"c1": (16, 128, 61),   "c2": (6, 78, 59),     "bg": (232, 248, 238), "accent": (245, 158, 11), "shape": "bottle",  "ta": "பூஞ்சைக் கொல்லி"},
    "Bactericide":    {"c1": (2, 132, 199),   "c2": (7, 89, 133),    "bg": (224, 242, 254), "accent": (56, 189, 248), "shape": "bottle",  "ta": "பாக்டீரியா கொல்லி"},
    "Vector Control": {"c1": (217, 119, 6),   "c2": (146, 64, 14),   "bg": (254, 243, 199), "accent": (239, 68, 68),  "shape": "bottle",  "ta": "பூச்சி & வைரஸ் கட்டுப்பாடு"},
    "Organic Care":   {"c1": (22, 163, 74),   "c2": (20, 83, 45),    "bg": (220, 252, 231), "accent": (132, 204, 22), "shape": "pouch",   "ta": "இயற்கை பராமரிப்பு"},
    "Fertilizer":     {"c1": (79, 70, 229),   "c2": (49, 46, 129),   "bg": (224, 231, 255), "accent": (251, 191, 36), "shape": "bag",     "ta": "உரம்"},
    "Micronutrient":  {"c1": (13, 148, 136),  "c2": (17, 94, 89),    "bg": (204, 251, 241), "accent": (250, 204, 21), "shape": "pouch",   "ta": "நுண்ணூட்டச்சத்து"},
    "Seeds":          {"c1": (180, 83, 9),    "c2": (120, 53, 15),   "bg": (254, 243, 199), "accent": (34, 197, 94),  "shape": "packet",  "ta": "விதைகள்"},
    "Equipment":      {"c1": (51, 65, 85),    "c2": (15, 23, 42),    "bg": (226, 232, 240), "accent": (34, 197, 94),  "shape": "box",     "ta": "விவசாயக் கருவி"},
}

# Tuple format: (name, price, category, size_label, description, target_diseases, name_ta)
PRODUCTS = [
    # --- 1. FUNGICIDES (28 products) ---
    ("Mancozeb 75% WP Fungicide", 420, "Fungicide", "500 g",
     "Broad-spectrum contact fungicide controlling early blight, late blight, scab, rust, and leaf spots across vegetables and fruits.",
     [TOMATO_EARLY, TOMATO_LATE, POTATO_EARLY, POTATO_LATE, APPLE_SCAB, APPLE_RUST, CORN_BLIGHT, CORN_RUST, GRAPE_BLACK_ROT],
     "மான்கோசெப் 75% WP பூஞ்சைக் கொல்லி"),
    ("Azoxystrobin 23% SC", 890, "Fungicide", "250 ml",
     "Systemic strobilurin fungicide protecting tomato, potato, corn, and grape crops from blights, rusts, and mildew.",
     [TOMATO_EARLY, TOMATO_LATE, TOMATO_SEPTORIA, POTATO_EARLY, POTATO_LATE, CORN_GRAY, CORN_RUST, GRAPE_BLACK_ROT],
     "அசோக்சிஸ்ட்ரோபின் 23% SC"),
    ("Chlorothalonil 75% WP", 540, "Fungicide", "500 g",
     "Protective multi-site fungicide effective against Septoria leaf spot, early blight, mold, and late blight.",
     [TOMATO_SEPTORIA, TOMATO_EARLY, TOMATO_LATE, TOMATO_MOLD, POTATO_EARLY, POTATO_LATE, APPLE_SCAB],
     "குளோரோதலோனில் 75% WP"),
    ("Captan 50% WP Fungicide", 480, "Fungicide", "500 g",
     "Trusted protective fungicide specially formulated for apple scab, grape black rot, and fruit leaf blights.",
     [APPLE_SCAB, GRAPE_BLACK_ROT, APPLE_RUST, TOMATO_EARLY],
     "கேப்டன் 50% WP பூஞ்சைக் கொல்லி"),
    ("Myclobutanil 10% WP", 620, "Fungicide", "250 g",
     "Systemic triazole fungicide providing curative control for apple scab, cedar-apple rust, black rot, and powdery mildew.",
     [APPLE_SCAB, APPLE_RUST, GRAPE_BLACK_ROT, SQUASH_MILDEW],
     "மைக்ளோபுடானில் 10% WP"),
    ("Propiconazole 25% EC", 670, "Fungicide", "500 ml",
     "Fast-acting systemic fungicide targeting corn gray leaf spot, northern corn leaf blight, and cereal rust diseases.",
     [CORN_GRAY, CORN_BLIGHT, CORN_RUST, APPLE_RUST],
     "புரோப்பிகோனசோல் 25% EC"),
    ("Tebuconazole 25.9% EC", 740, "Fungicide", "500 ml",
     "Dual-action systemic fungicide against rusts, blights, powdery mildew, and grape black rot.",
     [CORN_RUST, CORN_BLIGHT, CORN_GRAY, APPLE_RUST, SQUASH_MILDEW, GRAPE_BLACK_ROT],
     "டெபுகோனசோல் 25.9% EC"),
    ("Metalaxyl-M 4% + Mancozeb 64%", 590, "Fungicide", "500 g",
     "Gold-standard systemic plus contact treatment for aggressive potato and tomato late blight infections.",
     [POTATO_LATE, TOMATO_LATE, POTATO_EARLY, TOMATO_EARLY],
     "மெட்டலாக்சில் + மான்கோசெப் பூஞ்சைக் கொல்லி"),
    ("Cymoxanil 8% + Mancozeb 64%", 640, "Fungicide", "500 g",
     "Curative anti-blight formula that stops late blight spore spread inside tomato and potato foliage within hours.",
     [POTATO_LATE, TOMATO_LATE, TOMATO_MOLD, GRAPE_BLACK_ROT],
     "சைமோக்சானில் + மான்கோசெப்"),
    ("Difenoconazole 25% EC", 920, "Fungicide", "250 ml",
     "Premium systemic fungicide delivering long-lasting control against apple scab, early blight, and leaf spot.",
     [APPLE_SCAB, TOMATO_EARLY, POTATO_EARLY, TOMATO_SEPTORIA, APPLE_RUST],
     "டிஃபெனோகோனசோல் 25% EC"),
    ("Wettable Sulfur 80% WDG", 280, "Fungicide", "1 kg",
     "Classic preventive fungicide and miticide for powdery mildew on squash, grapes, and apples.",
     [SQUASH_MILDEW, APPLE_SCAB, GRAPE_BLACK_ROT],
     "நனையும் கந்தகம் 80% WDG"),
    ("Carbendezim 50% WP", 360, "Fungicide", "500 g",
     "Versatile systemic benzimidazole fungicide controlling leaf spots, scab, blight, and fungal molds.",
     [APPLE_SCAB, TOMATO_SEPTORIA, TOMATO_MOLD, GRAPE_BLACK_ROT, CORN_GRAY],
     "கார்பென்டாசிம் 50% WP"),
    ("Hexaconazole 5% SC", 450, "Fungicide", "500 ml",
     "Systemic eradicant fungicide effective against powdery mildew, rusts, and leaf spot diseases.",
     [SQUASH_MILDEW, APPLE_RUST, CORN_RUST, GRAPE_BLACK_ROT],
     "ஹெக்சாகோனசோல் 5% SC"),
    ("Zineb 75% WP Fungicide", 390, "Fungicide", "500 g",
     "Contact protectant fungicide for tomato leaf mold, early blight, and potato foliar fungal diseases.",
     [TOMATO_MOLD, TOMATO_EARLY, POTATO_EARLY, TOMATO_SEPTORIA],
     "சைனெப் 75% WP பூஞ்சைக் கொல்லி"),
    ("Thiophenate Methyl 70% WP", 530, "Fungicide", "500 g",
     "Systemic preventive and curative fungicide for apple scab, leaf spots, and grape black rot.",
     [APPLE_SCAB, GRAPE_BLACK_ROT, TOMATO_SEPTORIA, TOMATO_MOLD],
     "தியோபனேட் மெத்தில் 70% WP"),
    ("Pyraclostrobin 20% WG", 980, "Fungicide", "250 g",
     "Next-gen strobilurin fungicide boosting plant vigor while controlling corn leaf blight, gray spot, and rust.",
     [CORN_GRAY, CORN_BLIGHT, CORN_RUST, POTATO_EARLY, TOMATO_EARLY],
     "பைராகுளோஸ்ட்ரோபின் 20% WG"),
    ("Dimethomorph 50% WP", 810, "Fungicide", "250 g",
     "Targeted oomycete fungicide providing strong antisporulant action against late blight on tomato and potato.",
     [TOMATO_LATE, POTATO_LATE, GRAPE_BLACK_ROT],
     "டைமெதோமார்ப் 50% WP"),
    ("Fluopyram + Tebuconazole SC", 1150, "Fungicide", "250 ml",
     "Dual-mode systemic fungicide controlling stubborn powdery mildew, tomato leaf mold, and early blight.",
     [SQUASH_MILDEW, TOMATO_MOLD, TOMATO_EARLY, APPLE_SCAB],
     "ஃப்ளூபைராம் + டெபுகோனசோல்"),
    ("Mandipropamid 23.4% SC", 960, "Fungicide", "250 ml",
     "Rainfast preventive fungicide locking onto waxy leaf surfaces to stop late blight infection.",
     [TOMATO_LATE, POTATO_LATE],
     "மாண்டிபுரோபமைட் 23.4% SC"),
    ("Boscalid + Pyraclostrobin WG", 1240, "Fungicide", "250 g",
     "Broad-spectrum premium fungicide against apple scab, powdery mildew, early blight, and black rot.",
     [APPLE_SCAB, SQUASH_MILDEW, TOMATO_EARLY, POTATO_EARLY, GRAPE_BLACK_ROT],
     "போஸ்காலிட் + பைராகுளோஸ்ட்ரோபின்"),
    ("Trifloxystrobin 50% WG", 1090, "Fungicide", "100 g",
     "Mesostemic fungicide delivering high protection against apple rust, scab, powdery mildew, and grape rot.",
     [APPLE_RUST, APPLE_SCAB, SQUASH_MILDEW, GRAPE_BLACK_ROT, CORN_GRAY],
     "டிரைஃப்ளோக்சிஸ்ட்ரோபின் 50% WG"),
    ("Kresoxim-Methyl 44.3% SC", 860, "Fungicide", "250 ml",
     "Effective strobilurin control for squash powdery mildew, apple scab, and tomato leaf spot.",
     [SQUASH_MILDEW, APPLE_SCAB, TOMATO_SEPTORIA, GRAPE_BLACK_ROT],
     "கிரெசாக்சிம் மெத்தில் 44.3% SC"),
    ("Chlorothalonil + Metalaxyl WP", 720, "Fungicide", "500 g",
     "Combined systemic and contact shield tailored for high-humidity tomato late blight and leaf mold.",
     [TOMATO_LATE, POTATO_LATE, TOMATO_MOLD, TOMATO_SEPTORIA],
     "குளோரோதலோனில் + மெட்டலாக்சில்"),
    ("Cyazofamid 34.5% SC", 1040, "Fungicide", "200 ml",
     "Highly selective late blight specialist safe for beneficial insects and strong against wet-weather outbreaks.",
     [POTATO_LATE, TOMATO_LATE],
     "சயாசோஃபாமிட் 34.5% SC"),
    ("Propineb 70% WP Fungicide", 440, "Fungicide", "500 g",
     "Zinc-enriched contact fungicide protecting apples, tomatoes, potatoes, and grapes from blight and scab.",
     [APPLE_SCAB, TOMATO_EARLY, POTATO_EARLY, GRAPE_BLACK_ROT, TOMATO_SEPTORIA],
     "புரோபினெப் 70% WP பூஞ்சைக் கொல்லி"),
    ("Ziram 27% SC Fungicide", 410, "Fungicide", "500 ml",
     "Liquid protective fungicide ideal for preventing grape black rot, apple scab, and foliar blights.",
     [GRAPE_BLACK_ROT, APPLE_SCAB, TOMATO_EARLY, POTATO_EARLY],
     "சைராம் 27% SC பூஞ்சைக் கொல்லி"),
    ("Dinocap 48% EC Mildew Guard", 560, "Fungicide", "250 ml",
     "Specialized eradicant fungicide for fast knockdown of powdery mildew on squash and vine crops.",
     [SQUASH_MILDEW, GRAPE_BLACK_ROT],
     "டைனோகேப் 48% EC பூஞ்சைக் கொல்லி"),
    ("Potassium Bicarbonate 85% SP", 340, "Fungicide", "500 g",
     "Low-residue contact spray halting active powdery mildew colonies on squash and fruiting plants.",
     [SQUASH_MILDEW, TOMATO_MOLD, APPLE_SCAB],
     "பொட்டாசியம் பைகார்பனேட் 85%"),

    # --- 2. BACTERICIDES (10 products) ---
    ("Copper Oxychloride 50% WP", 460, "Bactericide", "500 g",
     "Broad-spectrum copper bactericide and fungicide for bacterial leaf spot, bell pepper spot, and blights.",
     [TOMATO_BACTERIAL, BELL_SPOT, TOMATO_LATE, POTATO_LATE, GRAPE_BLACK_ROT, TOMATO_SEPTORIA],
     "காப்பர் ஆக்ஸிகுளோரைடு 50% WP"),
    ("Copper Hydroxide 77% WP", 580, "Bactericide", "500 g",
     "Ultra-fine copper shield delivering superior adhesion to fight bacterial spots on tomato and bell pepper.",
     [TOMATO_BACTERIAL, BELL_SPOT, APPLE_SCAB, GRAPE_BLACK_ROT],
     "காப்பர் ஹைட்ராக்சைடு 77% WP"),
    ("Streptocycline Bactericide", 180, "Bactericide", "60 g",
     "Systemic antibacterial powder controlling bacterial leaf spot in bell pepper and tomato fields.",
     [TOMATO_BACTERIAL, BELL_SPOT],
     "ஸ்ட்ரெப்டோசைக்ளின் பாக்டீரியா கொல்லி"),
    ("Kasugamycin 3% SL", 520, "Bactericide", "500 ml",
     "Low-toxicity bio-derived bactericide effective against bacterial spot and tomato leaf mold.",
     [TOMATO_BACTERIAL, BELL_SPOT, TOMATO_MOLD],
     "காசுகாமைசின் 3% SL"),
    ("Bordeaux Mixture Ready Pack", 350, "Bactericide", "1 kg",
     "Traditional copper-lime protective spray preventing bacterial spots, grape black rot, and late blight.",
     [GRAPE_BLACK_ROT, BELL_SPOT, TOMATO_BACTERIAL, POTATO_LATE, TOMATO_LATE],
     "போர்டோ கலவை பாதுகாப்பு பொடி"),
    ("Validamycin 3% L", 410, "Bactericide", "500 ml",
     "Antibiotic fungicide-bactericide halting foliar blight and bacterial spot spread during monsoon.",
     [CORN_BLIGHT, TOMATO_BACTERIAL, BELL_SPOT],
     "வலிடாமைசின் 3% L"),
    ("Bronopol 95% Antibacterial", 290, "Bactericide", "100 g",
     "Seed and foliar bactericide suppressing Xanthomonas bacterial spot in peppers and tomatoes.",
     [BELL_SPOT, TOMATO_BACTERIAL],
     "புரோனோபால் 95% பாக்டீரியா கொல்லி"),
    ("Copper Sulfate Pentahydrate", 320, "Bactericide", "1 kg",
     "Agricultural-grade copper sulfate for preparing protective orchard sprays against scab and black rot.",
     [GRAPE_BLACK_ROT, APPLE_SCAB, BELL_SPOT, TOMATO_BACTERIAL],
     "காப்பர் சல்பேட் படிகம்"),
    ("Copper Octanoate Liquid Soap", 490, "Bactericide", "500 ml",
     "Gentle organic-approved liquid copper spray targeting bacterial leaf spot, mildew, and early blight.",
     [TOMATO_BACTERIAL, BELL_SPOT, SQUASH_MILDEW, TOMATO_EARLY],
     "காப்பர் ஆக்டனோயேட் திரவ சோப்பு"),
    ("Silver Hydrogen Peroxide Shield", 680, "Bactericide", "500 ml",
     "Residue-free surface sterilant suppressing bacterial spots, fungal mold, and foliar rot.",
     [TOMATO_BACTERIAL, BELL_SPOT, TOMATO_MOLD, TOMATO_SEPTORIA],
     "சில்வர் ஹைட்ரஜன் பெராக்சைடு"),

    # --- 3. VECTOR CONTROL / VIRUS DEFENSE (12 products) ---
    ("Imidacloprid 17.8% SL", 460, "Vector Control", "250 ml",
     "Systemic insecticide controlling whiteflies and aphids that transmit tomato yellow leaf curl and mosaic virus.",
     [TOMATO_YELLOW, TOMATO_MOSAIC],
     "இமிடாகுளோப்ரிட் 17.8% SL"),
    ("Thiamethoxam 25% WG", 510, "Vector Control", "250 g",
     "Fast systemic sucking-pest control protecting tomato leaves from virus-carrying whiteflies and thrips.",
     [TOMATO_YELLOW, TOMATO_MOSAIC],
     "தியாமெதோக்சாம் 25% WG"),
    ("Acetamiprid 20% SP", 430, "Vector Control", "250 g",
     "Targeted whitefly and aphid killer halting the field spread of tomato yellow virus.",
     [TOMATO_YELLOW, TOMATO_MOSAIC],
     "அசிடாமிப்ரிட் 20% SP"),
    ("Diafenthiuron 50% WP", 690, "Vector Control", "250 g",
     "Dual-action miticide and whitefly specialist safeguarding tomato crops from leaf curl virus.",
     [TOMATO_YELLOW, TOMATO_MOSAIC],
     "டையபென்தியூரான் 50% WP"),
    ("Pyriproxyfen 10% EC", 620, "Vector Control", "250 ml",
     "Insect growth regulator breaking whitefly life cycles to prevent tomato yellow leaf curl virus outbreaks.",
     [TOMATO_YELLOW],
     "பைரிப்ராக்சிபென் 10% EC"),
    ("Flonicamid 50% WG", 780, "Vector Control", "150 g",
     "Selective anti-feeding control for aphids and whiteflies that spread viral mosaic symptoms.",
     [TOMATO_MOSAIC, TOMATO_YELLOW],
     "ஃப்ளோனிகாமிட் 50% WG"),
    ("Spiromesifen 22.9% SC", 940, "Vector Control", "200 ml",
     "Long-residual whitefly and mite controller stopping viral vector pressure in tomato greenhouses.",
     [TOMATO_YELLOW, TOMATO_MOSAIC],
     "ஸ்பைரோமெசிஃபென் 22.9% SC"),
    ("Yellow Sticky Traps (20 Pack)", 260, "Vector Control", "20 pcs",
     "Chemical-free UV yellow glue traps capturing whiteflies, aphids, and leafminers early.",
     [TOMATO_YELLOW, TOMATO_MOSAIC, BELL_SPOT],
     "மஞ்சள் ஒட்டும் பொறிகள் (20)"),
    ("Blue Sticky Traps (20 Pack)", 270, "Vector Control", "20 pcs",
     "High-attraction blue traps reducing thrips and vector populations in pepper and tomato plots.",
     [TOMATO_MOSAIC, TOMATO_YELLOW, BELL_SPOT],
     "நீல ஒட்டும் பொறிகள் (20)"),
    ("Bio-Virucide Plant Immunity Booster", 580, "Vector Control", "500 ml",
     "Botanical antiviral formula strengthening plant defenses against mosaic and yellow leaf curl viruses.",
     [TOMATO_MOSAIC, TOMATO_YELLOW],
     "வைரஸ் எதிர்ப்பு தாவர ஊக்கி"),
    ("Chitosan Oligosaccharide Antiviral", 640, "Vector Control", "250 ml",
     "Triggers systemic acquired resistance helping crops recover from viral stress and leaf curling.",
     [TOMATO_MOSAIC, TOMATO_YELLOW, TOMATO_BACTERIAL],
     "கைடோசன் வைரஸ் தடுப்பு திரவம்"),
    ("Insect Proof Net 40 Mesh", 1350, "Vector Control", "3m x 10m",
     "Fine protective crop mesh physically blocking whiteflies and aphids carrying tomato viruses.",
     [TOMATO_YELLOW, TOMATO_MOSAIC],
     "பூச்சி தடுப்பு வலை 40 மெஷ்"),

    # --- 4. ORGANIC & BIO-CONTROL (14 products) ---
    ("Cold-Pressed Neem Oil 1500 PPM", 360, "Organic Care", "1 L",
     "Pure organic neem extract controlling powdery mildew, whiteflies, aphids, and early fungal spots.",
     [SQUASH_MILDEW, TOMATO_YELLOW, TOMATO_MOSAIC, TOMATO_EARLY, BELL_SPOT, APPLE_SCAB],
     "குளிர் அழுத்த வேப்ப எண்ணெய் 1500 PPM"),
    ("Trichoderma Viride Bio-Fungicide", 290, "Organic Care", "1 kg",
     "Beneficial fungal antagonist protecting roots and foliage against blight, rot, and soil-borne pathogens.",
     [TOMATO_EARLY, POTATO_EARLY, TOMATO_LATE, POTATO_LATE, GRAPE_BLACK_ROT, CORN_BLIGHT],
     "டிரைக்கோடெர்மா விரிடி உயிர் பூஞ்சைக் கொல்லி"),
    ("Pseudomonas Fluorescens Bio-Shield", 310, "Organic Care", "1 L",
     "Eco-friendly bacterial bio-control fighting leaf spots, bacterial blight, and fungal wilt.",
     [TOMATO_BACTERIAL, BELL_SPOT, TOMATO_SEPTORIA, APPLE_SCAB, TOMATO_EARLY],
     "சூடோமோனாஸ் ஃப்ளோரசன்ஸ் உயிர் பாதுகாப்பு"),
    ("Bacillus Subtilis Bio-Fungicide", 440, "Organic Care", "500 ml",
     "Organic foliar spray suppressing powdery mildew, leaf mold, gray leaf spot, and bacterial spots.",
     [SQUASH_MILDEW, TOMATO_MOLD, TOMATO_BACTERIAL, BELL_SPOT, CORN_GRAY],
     "பேசில்லஸ் சப்டிலிஸ் உயிர் பூஞ்சைக் கொல்லி"),
    ("Beauveria Bassiana Bio-Insecticide", 340, "Organic Care", "500 g",
     "Organic entomopathogenic fungus managing whiteflies and aphids that vector plant viruses.",
     [TOMATO_YELLOW, TOMATO_MOSAIC],
     "பியூவேரியா பாசியானா உயிர் பூச்சிக்கொல்லி"),
    ("Verticillium Lecanii Bio-Control", 360, "Organic Care", "500 ml",
     "Natural fungus targeting whiteflies, aphids, and thrips in humid vegetable crops.",
     [TOMATO_YELLOW, TOMATO_MOSAIC],
     "வெர்டிசில்லியம் லெக்கானி"),
    ("Panchagavya Organic Growth Tonic", 260, "Organic Care", "1 L",
     "Traditional fermented organic booster enhancing leaf immunity, soil microbes, and flowering.",
     HEALTHY_CLASSES + [TOMATO_MOSAIC, TOMATO_EARLY],
     "பஞ்சகவ்யா இயற்கை வளர்ச்சி ஊக்கி"),
    ("Garlic & Chili Bio-Spray", 240, "Organic Care", "500 ml",
     "Botanical repellent deterring sucking pests, leaf-curling vectors, and mild fungal spores.",
     [TOMATO_YELLOW, TOMATO_MOSAIC, SQUASH_MILDEW],
     "பூண்டு மிளகாய் இயற்கை தெளிப்பான்"),
    ("Horsetail Silica Leaf Strengthener", 410, "Organic Care", "500 ml",
     "Organic silica extract thickening leaf cuticles to resist rust, mildew, and scab penetration.",
     [APPLE_RUST, APPLE_SCAB, CORN_RUST, SQUASH_MILDEW],
     "சிலிக்கா இலை வலுப்படுத்தும் திரவம்"),
    ("Horticultural Mineral Spray Oil", 380, "Organic Care", "1 L",
     "Suffocates powdery mildew hyphae, scale insects, and virus-transmitting aphids safely.",
     [SQUASH_MILDEW, TOMATO_YELLOW, APPLE_SCAB],
     "தோட்டக்கலை கனிம எண்ணெய் தெளிப்பு"),
    ("Ampelomyces Quisqualis Bio-Guard", 550, "Organic Care", "250 g",
     "Beneficial fungus that naturally parasitizes and destroys powdery mildew on squash and grapes.",
     [SQUASH_MILDEW, GRAPE_BLACK_ROT],
     "ஆம்பெலோமைசஸ் பூஞ்சை தடுப்பு"),
    ("Azadirachtin 10000 PPM Concentrate", 590, "Organic Care", "250 ml",
     "High-strength organic neem concentrate controlling tough whitefly, aphid, and vector attacks.",
     [TOMATO_YELLOW, TOMATO_MOSAIC, BELL_SPOT],
     "அசாடிராக்டின் 10000 PPM"),
    ("Wood Vinegar Bio-Fungicide", 320, "Organic Care", "1 L",
     "Natural pyroligneous acid improving plant vigor while discouraging leaf mold and fungal spots.",
     [TOMATO_MOLD, TOMATO_SEPTORIA, APPLE_SCAB],
     "மர வினிகர் இயற்கை திரவம்"),
    ("Seaweed + Neem Dual Tonic", 470, "Organic Care", "500 ml",
     "Two-in-one organic immune builder supporting recovery after leaf blight or viral damage.",
     HEALTHY_CLASSES + [TOMATO_EARLY, POTATO_EARLY, TOMATO_MOSAIC],
     "கடல்பாசி + வேம்பு இரட்டை டானிக்"),

    # --- 5. FERTILIZERS (14 products) ---
    ("NPK 19-19-19 Water Soluble", 340, "Fertilizer", "1 kg",
     "Balanced foliar fertilizer supporting rapid recovery and lush healthy leaf development.",
     HEALTHY_CLASSES + [TOMATO_EARLY, POTATO_EARLY, CORN_BLIGHT],
     "NPK 19-19-19 நீரில் கரையும் உரம்"),
    ("NPK 00-52-34 Bloom Booster", 390, "Fertilizer", "1 kg",
     "High-phosphorus and potassium formula strengthening stems, flowers, and fruit set.",
     HEALTHY_CLASSES + [GRAPE_BLACK_ROT, APPLE_SCAB],
     "NPK 00-52-34 பூ வளர்ச்சி உரம்"),
    ("NPK 13-00-45 Potassium Nitrate", 370, "Fertilizer", "1 kg",
     "Improves crop disease tolerance, fruit firmness, and sugar accumulation in fruiting crops.",
     HEALTHY_CLASSES + [TOMATO_LATE, POTATO_LATE, GRAPE_BLACK_ROT],
     "NPK 13-00-45 பொட்டாசியம் நைட்ரேட்"),
    ("NPK 12-61-00 MAP Starter", 360, "Fertilizer", "1 kg",
     "Root-establishing phosphorus fertilizer ideal for young tomato, pepper, and corn seedlings.",
     HEALTHY_CLASSES + [CORN_BLIGHT, BELL_SPOT],
     "NPK 12-61-00 வேர் வளர்ச்சி உரம்"),
    ("Enriched Vermicompost", 220, "Fertilizer", "5 kg",
     "Nutrient-rich organic earthworm compost rebuilding soil structure and beneficial microbes.",
     HEALTHY_CLASSES,
     "செறிவூட்டப்பட்ட மண்புழு உரம்"),
    ("Neem Coated Urea 46% N", 270, "Fertilizer", "5 kg",
     "Slow-release nitrogen fertilizer promoting vigorous vegetative canopy growth.",
     HEALTHY_CLASSES + [CORN_BLIGHT, CORN_GRAY],
     "வேம்பு பூசப்பட்ட யூரியா"),
    ("DAP 18-46-0 Granular Fertilizer", 450, "Fertilizer", "5 kg",
     "Classic basal phosphorus and nitrogen fertilizer for strong root architecture.",
     HEALTHY_CLASSES,
     "DAP 18-46-0 அடி உரம்"),
    ("MOP Muriate of Potash 60%", 390, "Fertilizer", "5 kg",
     "Boosts drought resistance, stalk strength, and fungal disease immunity across crops.",
     HEALTHY_CLASSES + [CORN_RUST, POTATO_EARLY],
     "MOP பொட்டாஷ் 60%"),
    ("Organic Bone Meal Fertilizer", 310, "Fertilizer", "2 kg",
     "Slow-release organic phosphorus and calcium for fruit trees, berries, and flowering crops.",
     HEALTHY_CLASSES + [APPLE_SCAB, APPLE_RUST],
     "இயற்கை எலும்பு தூள் உரம்"),
    ("Humic Acid 98% Flakes", 420, "Fertilizer", "500 g",
     "Stimulates deep root growth and enhances nutrient uptake in stressed plants.",
     HEALTHY_CLASSES + [TOMATO_MOSAIC, TOMATO_YELLOW],
     "ஹியூமிக் அமிலம் 98%"),
    ("Fulvic Acid Bio-Stimulant", 480, "Fertilizer", "500 ml",
     "Rapidly absorbed foliar chelator reviving foliage after pest or disease stress.",
     HEALTHY_CLASSES + [TOMATO_EARLY, TOMATO_SEPTORIA, POTATO_EARLY],
     "ஃபுல்விக் அமிலம் உயிர் ஊக்கி"),
    ("Amino Acid Liquid Fertilizer", 460, "Fertilizer", "500 ml",
     "Concentrated plant amino acids accelerating leaf regeneration and chlorosis recovery.",
     HEALTHY_CLASSES + [TOMATO_YELLOW, TOMATO_MOSAIC, CORN_BLIGHT],
     "அமினோ அமில திரவ உரம்"),
    ("Cold-Water Seaweed Extract", 510, "Fertilizer", "500 ml",
     "Rich in natural cytokinins and trace elements for stronger, healthier leaves and higher yield.",
     HEALTHY_CLASSES + [APPLE_SCAB, GRAPE_BLACK_ROT, SQUASH_MILDEW],
     "கடல்பாசி சாறு வளர்ச்சி ஊக்கி"),
    ("Mustard Cake Organic Manure", 250, "Fertilizer", "2 kg",
     "Protein-rich organic soil amendment improving fertility and suppressing soil nematodes.",
     HEALTHY_CLASSES,
     "கடுகு பிண்ணாக்கு இயற்கை உரம்"),

    # --- 6. MICRONUTRIENTS (8 products) ---
    ("Chelated Zinc EDTA 12%", 390, "Micronutrient", "250 g",
     "Corrects zinc deficiency yellowing and boosts immune enzyme production in corn and tomato.",
     HEALTHY_CLASSES + [CORN_BLIGHT, CORN_GRAY, TOMATO_YELLOW],
     "சிலேட்டட் ஜிங்க் EDTA 12%"),
    ("Calcium Nitrate + Boron", 350, "Micronutrient", "1 kg",
     "Prevents blossom end rot and strengthens cell walls against fungal and bacterial invasion.",
     HEALTHY_CLASSES + [TOMATO_BACTERIAL, BELL_SPOT, APPLE_SCAB, TOMATO_LATE],
     "கால்சியம் நைட்ரேட் + போரான்"),
    ("Solubor Boron 20% Powder", 290, "Micronutrient", "250 g",
     "Improves pollination, fruit retention, and healthy growing tips in grapes and apples.",
     HEALTHY_CLASSES + [GRAPE_BLACK_ROT, APPLE_SCAB],
     "சோலுபோர் போரான் 20%"),
    ("Chelated Iron Fe-EDTA 12%", 410, "Micronutrient", "250 g",
     "Rapidly fixes interveinal leaf yellowing and restores vibrant green chlorophyll.",
     HEALTHY_CLASSES + [TOMATO_YELLOW, CORN_GRAY],
     "சிலேட்டட் இரும்பு Fe-EDTA 12%"),
    ("Magnesium Sulfate (Epsom Salt)", 190, "Micronutrient", "1 kg",
     "Essential magnesium boost for lush foliage and strong photosynthesis in tomatoes and peppers.",
     HEALTHY_CLASSES + [TOMATO_EARLY, BELL_SPOT],
     "மக்னீசியம் சல்பேட் (எப்சம் உப்பு)"),
    ("Multi-Micronutrient Foliar Mix", 360, "Micronutrient", "500 g",
     "Balanced blend of Zn, Fe, Mn, Cu, B, and Mo preventing hidden crop deficiencies.",
     HEALTHY_CLASSES + [TOMATO_SEPTORIA, POTATO_EARLY],
     "பல்நுண்ணூட்டச்சத்து கலவை"),
    ("Potassium Silicate Liquid", 540, "Micronutrient", "500 ml",
     "Builds tough silicon-reinforced leaf surfaces that deter powdery mildew, rust, and sucking insects.",
     [SQUASH_MILDEW, CORN_RUST, APPLE_RUST, TOMATO_YELLOW, TOMATO_MOLD],
     "பொட்டாசியம் சிலிகேட் திரவம்"),
    ("Liquid Calcium + Magnesium", 430, "Micronutrient", "500 ml",
     "Prevents tip burn, cracking, and cell weakness in high-yield tomato, berry, and grape crops.",
     HEALTHY_CLASSES + [TOMATO_LATE, BELL_SPOT, GRAPE_BLACK_ROT],
     "திரவ கால்சியம் + மக்னீசியம்"),

    # --- 7. DISEASE-RESISTANT SEEDS (6 products) ---
    ("Hybrid Tomato Seeds (Blight Tolerant)", 320, "Seeds", "10 g",
     "High-yielding determinate tomato seeds bred with strong resistance to early blight and yellow leaf curl virus.",
     [TOMATO_EARLY, TOMATO_LATE, TOMATO_YELLOW, TOMATO_MOSAIC, "Tomato leaf"],
     "கலப்பின தக்காளி விதைகள் (நோய் எதிர்ப்பு)"),
    ("Bell Pepper F1 Hybrid Seeds", 380, "Seeds", "10 g",
     "Uniform thick-walled capsicum seeds offering tolerance to bacterial leaf spot and heat stress.",
     [BELL_SPOT, "Bell_pepper leaf"],
     "குடைமிளகாய் F1 கலப்பின விதைகள்"),
    ("Sweet Corn Hybrid Seeds", 290, "Seeds", "250 g",
     "Vigorous hybrid maize seeds with improved resistance against corn leaf blight and rust.",
     [CORN_BLIGHT, CORN_GRAY, CORN_RUST],
     "இனிப்பு சோளம் கலப்பின விதைகள்"),
    ("Certified Potato Seed Tubers", 460, "Seeds", "2 kg",
     "Disease-free certified seed potatoes bred for lower susceptibility to early and late blight.",
     [POTATO_EARLY, POTATO_LATE, "Potato leaf"],
     "சான்றளிக்கப்பட்ட உருளைக்கிழங்கு விதைகள்"),
    ("Squash Zucchini Hybrid Seeds", 240, "Seeds", "20 g",
     "Productive squash seeds with enhanced tolerance to powdery mildew infection.",
     [SQUASH_MILDEW],
     "பூசணி கலப்பின விதைகள்"),
    ("Soyabean High-Yield Seeds", 310, "Seeds", "1 kg",
     "Inoculated soyabean seeds delivering high germination and healthy canopy vigor.",
     ["Soyabean leaf"],
     "அதிக மகசூல் சோயாபீன் விதைகள்"),

    # --- 8. FARM EQUIPMENT & SPRAYERS (8 products) ---
    ("16L Manual Knapsack Sprayer", 1650, "Equipment", "16 L",
     "Ergonomic high-pressure backpack sprayer with brass nozzle for uniform fungicide and nutrient coverage.",
     ALL_DISEASE_CLASSES + HEALTHY_CLASSES,
     "16L கையேடு தெளிப்பான்"),
    ("16L Battery Power Sprayer", 3250, "Equipment", "16 L",
     "Rechargeable lithium battery sprayer delivering effortless, fine-mist coverage for large farms.",
     ALL_DISEASE_CLASSES + HEALTHY_CLASSES,
     "16L பேட்டரி மின் தெளிப்பான்"),
    ("Fine Mist Cone Nozzle Set", 240, "Equipment", "4 pcs",
     "Hollow-cone brass nozzles maximizing underside leaf coverage against mold, mildew, and blight.",
     [TOMATO_MOLD, SQUASH_MILDEW, POTATO_LATE, TOMATO_LATE, APPLE_SCAB],
     "நுண் தெளிப்பு முனை தொகுப்பு"),
    ("Bypass Pruning Shears", 480, "Equipment", "8 inch",
     "High-carbon steel shears for clean removal of infected leaves and black-rot grape clusters.",
     [GRAPE_BLACK_ROT, APPLE_SCAB, TOMATO_EARLY, TOMATO_SEPTORIA],
     "கத்தரிக்கும் கத்தரிக்கோல்"),
    ("3-in-1 Soil pH, Moisture & Light Meter", 590, "Equipment", "1 unit",
     "Instant probe reading soil acidity, water levels, and sunlight to prevent root stress and disease.",
     HEALTHY_CLASSES + [POTATO_LATE, TOMATO_LATE],
     "3-in-1 மண் pH & ஈரப்பதம் அளவி"),
    ("Protective Spray Mask & Gloves Kit", 420, "Equipment", "1 kit",
     "Essential PPE including respirator mask, nitrile gloves, and safety goggles for safe chemical spraying.",
     ALL_DISEASE_CLASSES,
     "பாதுகாப்பு தெளிப்பு கவச தொகுப்பு"),
    ("Drip Irrigation Kit (50 Plants)", 1290, "Equipment", "50 kit",
     "Keeps foliage dry by watering directly at roots—dramatically cutting blight, mold, and leaf spot risk.",
     [TOMATO_LATE, POTATO_LATE, TOMATO_MOLD, TOMATO_SEPTORIA, BELL_SPOT, TOMATO_BACTERIAL],
     "சொட்டு நீர் பாசன தொகுப்பு"),
    ("Graduated Chemical Measuring Cup", 150, "Equipment", "500 ml",
     "Accurate chemical-resistant dosing jug ensuring exact dilution ratios for fungicides and fertilizers.",
     ALL_DISEASE_CLASSES,
     "மருந்து அளக்கும் கோப்பை 500ml"),
]


def load_font(size, bold=False):
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def wrap_text(draw, text, font, max_width, max_lines=3):
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: max(0, len(lines[-1]) - 3)] + "..."
    return lines


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def draw_product_image(path, name, category, size_label, price):
    """Render a crisp 480x480 packaging card image for an agriculture product."""
    style = CATEGORY_STYLES[category]
    c1, c2, bg, accent = style["c1"], style["c2"], style["bg"], style["accent"]
    shape = style["shape"]

    W, H = 480, 480
    img = Image.new("RGBA", (W, H), (*bg, 255))
    draw = ImageDraw.Draw(img)

    # Subtle radial glow behind product
    for r in range(210, 20, -14):
        alpha = int(28 * (1 - r / 220))
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.ellipse((W // 2 - r, H // 2 - r - 10, W // 2 + r, H // 2 + r - 10), fill=(*c1, alpha))
        img = Image.alpha_composite(img, overlay)
    draw = ImageDraw.Draw(img)

    # Floor shadow ellipse
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse((135, 392, 345, 424), fill=(15, 23, 42, 42))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    # Draw packaging silhouette
    if shape == "bottle":
        # Cap & neck
        draw.rounded_rectangle((196, 62, 284, 96), radius=10, fill=c2)
        draw.rounded_rectangle((208, 92, 272, 128), radius=8, fill=c1)
        # Body
        draw.rounded_rectangle((146, 122, 334, 400), radius=34, fill=c1)
        # 3D right shade
        draw.rounded_rectangle((276, 126, 334, 396), radius=24, fill=c2)
        # Highlight stripe
        draw.rounded_rectangle((164, 146, 184, 378), radius=10, fill=(255, 255, 255, 55))
        label_box = (158, 178, 322, 356)
    elif shape == "pouch":
        draw.polygon([(142, 92), (338, 92), (358, 396), (122, 396)], fill=c1)
        draw.polygon([(278, 92), (338, 92), (358, 396), (294, 396)], fill=c2)
        draw.rounded_rectangle((142, 82, 338, 114), radius=6, fill=c2)
        # Seal line
        draw.line((154, 128, 326, 128), fill=(255, 255, 255, 130), width=3)
        label_box = (152, 162, 328, 350)
    elif shape == "bag":
        draw.rounded_rectangle((132, 98, 348, 400), radius=26, fill=c1)
        draw.rounded_rectangle((280, 102, 348, 396), radius=22, fill=c2)
        draw.rounded_rectangle((148, 84, 332, 112), radius=8, fill=c2)
        label_box = (152, 152, 328, 356)
    elif shape == "packet":
        draw.rounded_rectangle((148, 86, 332, 398), radius=14, fill=c1)
        draw.rounded_rectangle((276, 86, 332, 398), radius=12, fill=c2)
        draw.rounded_rectangle((148, 86, 332, 118), radius=8, fill=accent)
        label_box = (160, 148, 320, 352)
    else:  # box / equipment
        draw.rounded_rectangle((112, 122, 368, 394), radius=22, fill=c1)
        draw.rounded_rectangle((296, 122, 368, 394), radius=18, fill=c2)
        draw.rounded_rectangle((164, 92, 316, 132), radius=10, fill=c2)
        draw.rounded_rectangle((130, 140, 148, 376), radius=9, fill=(255, 255, 255, 45))
        label_box = (132, 162, 348, 352)

    # White product label card on front
    draw.rounded_rectangle(label_box, radius=16, fill=(255, 255, 255, 248))
    lx0, ly0, lx1, ly1 = label_box
    draw.rounded_rectangle((lx0, ly0, lx1, ly0 + 14), radius=6, fill=accent)

    font_brand = load_font(15, bold=True)
    font_title = load_font(18, bold=True)
    font_size = load_font(15, bold=True)
    font_cat = load_font(14, bold=True)

    # Brand line
    draw.text((lx0 + 14, ly0 + 24), "AGRONEST", fill=c1, font=font_brand)

    # Wrapped product name
    lines = wrap_text(draw, name, font_title, (lx1 - lx0) - 24, max_lines=3)
    ty = ly0 + 52
    for line in lines:
        draw.text((lx0 + 14, ty), line, fill=(20, 38, 28), font=font_title)
        ty += 24

    # Size pill at bottom of label
    pill_w = min((lx1 - lx0) - 28, 108)
    px0 = lx0 + 14
    py0 = ly1 - 40
    draw.rounded_rectangle((px0, py0, px0 + pill_w, py0 + 26), radius=13, fill=c1)
    sb = draw.textbbox((0, 0), size_label, font=font_size)
    draw.text((px0 + (pill_w - (sb[2] - sb[0])) // 2, py0 + 4), size_label, fill=(255, 255, 255), font=font_size)

    # Top-left Category chip
    cb = draw.textbbox((0, 0), category.upper(), font=font_cat)
    cw = (cb[2] - cb[0]) + 26
    draw.rounded_rectangle((22, 22, 22 + cw, 54), radius=16, fill=c1)
    draw.text((35, 30), category.upper(), fill=(255, 255, 255), font=font_cat)

    # Top-right badge (dot + verified icon)
    price_txt = f"Rs.{price}"
    pb = draw.textbbox((0, 0), price_txt, font=font_cat)
    pw = (pb[2] - pb[0]) + 24
    draw.rounded_rectangle((W - 22 - pw, 22, W - 22, 54), radius=16, fill=(255, 255, 255, 235), outline=c1, width=2)
    draw.text((W - 22 - pw + 12, 30), price_txt, fill=c2, font=font_cat)

    img.convert("RGB").save(path, "PNG", optimize=True)


def main():
    assert len(PRODUCTS) == 100, f"Expected 100 products, got {len(PRODUCTS)}"

    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client["agri_shop_db"]

    upserted = 0
    for idx, (name, price, category, size_label, description, targets, name_ta) in enumerate(PRODUCTS, start=1):
        filename = f"prod_{idx:03d}_{slugify(name)[:42]}.png"
        real_filename = f"prod_{idx:03d}_{slugify(name)[:42]}_real.jpg"
        if (UPLOAD_DIR / real_filename).exists():
            # Preserve downloaded real product photos across re-seeds
            filename = real_filename
        else:
            filepath = UPLOAD_DIR / filename
            draw_product_image(filepath, name, category, size_label, price)

        doc = {
            "name": name,
            "name_ta": name_ta,
            "price": float(price),
            "category": category,
            "size": size_label,
            "description": description,
            "description_ta": description,
            "target_diseases": list(dict.fromkeys(targets)),
            "image": filename,
        }
        db.products.update_one({"name": name}, {"$set": doc}, upsert=True)
        upserted += 1

    total = db.products.count_documents({})
    print(f"Seeded/updated {upserted} products. Total products in DB: {total}")

    # Verify every disease class has matching products
    for d in ALL_DISEASE_CLASSES:
        count = db.products.count_documents({"target_diseases": d})
        print(f"  {d:30s} -> {count:2d} recommended products")


if __name__ == "__main__":
    main()

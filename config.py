# ============================================================
# Blinkit AI-Powered Discovery Engine — Configuration
# ============================================================

import os
from pathlib import Path

# ── Base Paths ──────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
OUTPUTS_DIR = DATA_DIR / "outputs"
DB_PATH = DATA_DIR / "blinkit_discovery.db"

# Create all directories on import (safely handle read-only filesystems)
for d in [RAW_DIR, PROCESSED_DIR, OUTPUTS_DIR]:
    try:
        d.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

# ── Data Ingestion ──────────────────────────────────────────
PLAY_STORE_APP_ID = "com.grofers.customerapp"       # Blinkit's package name
PLAY_STORE_REVIEW_COUNT = 500                        # reviews to fetch per run
REDDIT_SUBREDDITS = ["blinkit", "india", "bangalore", "mumbai", "delhi", "zepto"]
REDDIT_SEARCH_QUERIES = [
    "blinkit new category",
    "blinkit shopping experience",
    "blinkit discovery",
    "quick commerce explore",
    "blinkit app review",
    "blinkit same products every time",
]
REDDIT_POST_LIMIT = 100
SIMULATED_REVIEW_COUNT = 600                         # synthetic reviews to generate

# ── Reddit API (free tier — no auth needed for public posts) ─
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT = "BlinkitDiscoveryEngine/1.0"

# ── Groq API (free tier LLM) ────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")        # Set via env variable
GROQ_MODEL = "llama3-8b-8192"                        # Free tier model
GROQ_MAX_TOKENS = 1024
GROQ_TEMPERATURE = 0.3

# ── NLP Models ──────────────────────────────────────────────
SPACY_MODEL = "en_core_web_sm"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"               # sentence-transformers
SENTIMENT_MODEL = "distilbert-base-uncased-finetuned-sst-2-english"

# ── Topic Modeling ──────────────────────────────────────────
BERTOPIC_MIN_TOPIC_SIZE = 5                          # min docs per topic
BERTOPIC_NR_TOPICS = "auto"                          # auto-detect
BERTOPIC_TOP_N_WORDS = 10

# ── Insight Mapping: 8 Research Questions ───────────────────
RESEARCH_QUESTIONS = {
    "Q1": "Why do users repeatedly buy from the same categories?",
    "Q2": "What prevents users from exploring new categories?",
    "Q3": "How do users discover products today?",
    "Q4": "What role do habits play in shopping behavior?",
    "Q5": "What information do users need before trying a new category?",
    "Q6": "What frustrations emerge repeatedly?",
    "Q7": "Which user segments are more likely to experiment?",
    "Q8": "What unmet needs emerge consistently across discussions?",
}

# ── Theme → Question Mapping Keywords ───────────────────────
QUESTION_KEYWORDS = {
    "Q1": ["habit", "routine", "always", "same", "usual", "stick", "familiar", "repeat", "every week"],
    "Q2": ["afraid", "hesitate", "trust", "new", "risk", "unknown", "unfamiliar", "avoid", "barrier"],
    "Q3": ["found", "saw", "recommended", "suggested", "banner", "notification", "friend", "social", "searched"],
    "Q4": ["automatic", "muscle memory", "reflex", "default", "without thinking", "mindlessly"],
    "Q5": ["reviews", "rating", "ingredients", "details", "description", "more info", "unsure", "need to know"],
    "Q6": ["frustrat", "disappoint", "bad", "poor", "issue", "problem", "complaint", "worst", "slow"],
    "Q7": ["tried", "experimenting", "curious", "explore", "adventurous", "love trying", "new things"],
    "Q8": ["wish", "need", "want", "would like", "missing", "not available", "should have", "better if"],
}

# ── Blinkit Categories ───────────────────────────────────────
BLINKIT_CATEGORIES = [
    "Fruits & Vegetables", "Dairy & Breakfast", "Munchies", "Cold Drinks & Juices",
    "Instant & Frozen Food", "Tea, Coffee & Health Drinks", "Bakery & Biscuits",
    "Sweet Tooth", "Atta, Rice & Dal", "Dry Fruits & Cereals", "Sauces & Spreads",
    "Chicken, Meat & Fish", "Paan Corner", "Pet Care", "Baby Care",
    "Pharma & Wellness", "Cleaning Essentials", "Home & Office", "Personal Care",
    "Beauty & Grooming", "Electronics & Electrical", "Books & Stationery",
    "Toys, Games & Sports", "Kitchenware", "Puja Needs",
]

# ── Validation Thresholds ────────────────────────────────────
MIN_COHERENCE_SCORE = 0.42      # BERTopic c_v threshold (demo: ~0.43, full: ~0.52+)
MIN_COVERAGE_PERCENT = 80       # % of reviews mapped to a theme
MIN_INSIGHT_CONFIDENCE = 0.55   # confidence score threshold

# ── Dashboard ────────────────────────────────────────────────
DASHBOARD_HOST = "0.0.0.0"
DASHBOARD_PORT = 8050
DASHBOARD_DEBUG = True

# ── Logging ──────────────────────────────────────────────────
LOG_LEVEL = "INFO"
LOG_FILE = BASE_DIR / "pipeline.log"

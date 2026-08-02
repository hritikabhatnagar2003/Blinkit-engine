"""
ingestion/review_simulator.py
-------------------------------
Generates a high-quality synthetic product review corpus.
Simulates reviews across all Blinkit categories with realistic
behavioral signals tied to the 8 research questions.
No external API needed — fully deterministic.
"""

import random
import logging
from datetime import datetime, timedelta
from typing import List, Dict

logger = logging.getLogger(__name__)

# ── Persona archetypes ────────────────────────────────────────
PERSONAS = {
    "loyalist": {
        "weight": 0.35,
        "templates": [
            "Always order {product} from Blinkit. Never tried {other_category} though, "
            "not sure I need to.",
            "This is my weekly staple. I've been ordering {product} for months. "
            "Comfortable with what I know.",
            "Reliable as always. Don't fix what's not broken — {product} works for me "
            "and I don't need to explore more.",
            "My go-to. Never thought about trying {other_category} honestly.",
            "5 stars as always. Same order every week. Blinkit is my habit now.",
        ],
    },
    "cautious_explorer": {
        "weight": 0.20,
        "templates": [
            "First time trying {category}. Was nervous but quality was okay. "
            "Needed more product info before ordering though.",
            "Hesitated to try {product} for weeks. Finally did. Wish there were "
            "more reviews to help me decide.",
            "Tried {category} for the first time. Would have liked better descriptions "
            "and ingredients info upfront.",
            "Took me a while to trust Blinkit for {category}. The reviews section "
            "needs improvement.",
            "Not sure how I found this. Needed reassurance before ordering. "
            "Turned out fine but the info was lacking.",
        ],
    },
    "frustrated_user": {
        "weight": 0.20,
        "templates": [
            "App never suggests {category} to me even though I'd be interested. "
            "Discovery is zero on this app.",
            "Why is {product} so hard to find? Search is terrible for non-grocery items.",
            "Ordered {product} and the quality was disappointing. "
            "Sticking to just groceries from now on.",
            "Homepage shows me the same stuff every day. Zero personalization. "
            "I didn't even know about {category}.",
            "Return policy for {category} is unclear. Too risky to experiment.",
        ],
    },
    "adventurous_explorer": {
        "weight": 0.15,
        "templates": [
            "Love discovering new things on Blinkit! Just tried {product} for the first time. "
            "Absolutely love it!",
            "Third category I've explored this month. {category} has some great options!",
            "Blinkit keeps surprising me. Found {product} while browsing and it's amazing.",
            "Always exploring new categories. {category} is my new favourite!",
            "Ordered on a whim. SO glad I did. Why wasn't I buying from {category} earlier?",
        ],
    },
    "habit_aware": {
        "weight": 0.10,
        "templates": [
            "I realized I only ever buy groceries from Blinkit. Need to try {category} sometime.",
            "Same cart every week. Thinking about branching out to {category} but "
            "it feels unnecessary.",
            "My wife suggested I try {category}. Might do it next order.",
            "Habit is strong. I auto-open the dairy section every time. "
            "Should probably explore more.",
            "10 minute delivery made me lazy. I order the same things on autopilot now.",
        ],
    },
    "unmet_needs": {
        "weight": 0.10,
        "templates": [
            "Wish Blinkit had better curation for {category}. So many options with no guidance.",
            "Would love personalized recommendations based on my past {category} orders.",
            "A 'try something new' discount would push me to explore {other_category}.",
            "Blinkit should have recipe-based bundles. Would make me buy from more categories.",
            "If there were better reviews and ratings for {category}, I'd explore more.",
        ],
    },
}

CATEGORIES = [
    ("Fruits & Vegetables", ["fresh tomatoes", "organic spinach", "seasonal mangoes"]),
    ("Dairy & Breakfast", ["Amul milk", "Greek yogurt", "paneer"]),
    ("Munchies", ["Lay's chips", "protein bars", "trail mix"]),
    ("Cold Drinks & Juices", ["Real fruit juice", "coconut water", "kombucha"]),
    ("Instant & Frozen Food", ["Maggi noodles", "frozen parathas", "ready-to-eat biryani"]),
    ("Tea, Coffee & Health Drinks", ["Nescafé", "green tea", "protein shake"]),
    ("Bakery & Biscuits", ["whole wheat bread", "digestive biscuits", "croissants"]),
    ("Sweet Tooth", ["Cadbury Dairy Milk", "artisan chocolates", "rasgulla"]),
    ("Atta, Rice & Dal", ["Aashirvaad atta", "basmati rice", "masoor dal"]),
    ("Dry Fruits & Cereals", ["almonds", "granola", "muesli"]),
    ("Sauces & Spreads", ["peanut butter", "salsa sauce", "honey"]),
    ("Chicken, Meat & Fish", ["fresh chicken breast", "salmon fillet", "mutton keema"]),
    ("Pet Care", ["Royal Canin dog food", "cat litter", "pet vitamin chews"]),
    ("Baby Care", ["Pampers diapers", "baby wipes", "infant formula"]),
    ("Pharma & Wellness", ["vitamin D supplements", "paracetamol", "whey protein"]),
    ("Cleaning Essentials", ["Harpic toilet cleaner", "Vim dishwash", "floor cleaner"]),
    ("Personal Care", ["face wash", "moisturizer", "sunscreen SPF 50"]),
    ("Beauty & Grooming", ["beard trimmer", "lipstick", "hair serum"]),
    ("Electronics & Electrical", ["phone charger cable", "LED bulb", "power bank"]),
    ("Kitchenware", ["silicone spatula", "pressure cooker", "non-stick pan"]),
    ("Home & Office", ["sticky notes", "ballpoint pens", "printer paper"]),
    ("Toys, Games & Sports", ["Rubik's cube", "badminton racket", "yoga mat"]),
    ("Puja Needs", ["agarbatti", "diyas", "puja thali"]),
]

RATINGS_BY_PERSONA = {
    "loyalist": [4, 5],
    "cautious_explorer": [3, 4],
    "frustrated_user": [1, 2, 2],
    "adventurous_explorer": [4, 5, 5],
    "habit_aware": [3, 4],
    "unmet_needs": [3, 3, 4],
}


def generate_synthetic_reviews(count: int = 600) -> List[Dict]:
    """
    Generate `count` synthetic product reviews with realistic
    persona diversity and category spread.
    """
    random.seed(2024)
    results = []

    # Build weighted persona list
    persona_pool = []
    for persona_name, info in PERSONAS.items():
        n = int(info["weight"] * 1000)
        persona_pool.extend([persona_name] * n)

    start_date = datetime(2023, 6, 1)
    date_range = 365 * 2   # 2 years of reviews

    for i in range(count):
        persona_name = random.choice(persona_pool)
        persona = PERSONAS[persona_name]

        category, products = random.choice(CATEGORIES)
        other_cat = random.choice([c[0] for c in CATEGORIES if c[0] != category])
        product = random.choice(products)

        template = random.choice(persona["templates"])
        text = template.format(
            category=category,
            other_category=other_cat,
            product=product,
        )

        # Add occasional extra context
        extras = [
            f" Ordered from {category} section.",
            f" Delivery was super fast as always.",
            f" Blinkit never disappoints on delivery speed.",
            f" Would recommend to friends.",
            "",
        ]
        text += random.choice(extras)

        rating = float(random.choice(RATINGS_BY_PERSONA[persona_name]))
        review_date = start_date + timedelta(days=random.randint(0, date_range))

        results.append({
            "source": "product_review",
            "external_id": f"pr_{i:05d}",
            "text": text.strip(),
            "rating": rating,
            "author": f"{persona_name}_user_{i}",
            "date": review_date.strftime("%Y-%m-%d"),
            "url": f"https://blinkit.com/prn/{product.replace(' ', '-').lower()}",
            "raw_json": {
                "persona": persona_name,
                "category": category,
                "product": product,
            },
            "language": "en",
        })

    logger.info(f"Generated {len(results)} synthetic product reviews")
    return results


def generate_social_media_posts(count: int = 200) -> List[Dict]:
    """
    Generate Twitter/social-media-style short posts about Blinkit
    to simulate conversation data.
    """
    random.seed(999)
    templates = [
        "blinkit in 10 mins for {product}? still can't believe this is real life 🤯",
        "ok why did nobody tell me blinkit has {category} now?? ordering immediately",
        "the problem with blinkit is i always end up buying the same things smh",
        "blinkit suggestion to improve: show me what people in my area are buying new 👀",
        "tried {product} from blinkit for the first time. {reaction} would recommend!",
        "blinkit needs a 'surprise me' button for random category deals. would use daily",
        "3 years of blinkit and i've only ever ordered groceries lmao. brand new to me",
        "just discovered blinkit has {category}. my life is complete",
        "wish blinkit had better product info. how am I supposed to know if {product} is good?",
        "blinkit's homepage is boring. same categories, same banners. personalize please!",
        "someone please explain why blinkit doesn't suggest {other_category} based on my buys",
        "blinkit loyalty points for trying new categories would be 🔥",
        "my blinkit order is so predictable my roommate can guess it. need to explore more!",
        "blinkit quick question: where are your reviews for non-grocery items??",
        "the {category} section on blinkit is 💎. more people should know about it",
    ]

    reactions = ["loved it!", "it's okay.", "disappointed tbh.", "actually amazing!", "meh."]

    results = []
    for i in range(count):
        category, products = random.choice(CATEGORIES)
        other_cat = random.choice([c[0] for c in CATEGORIES if c[0] != category])
        product = random.choice(products)

        template = random.choice(templates)
        text = template.format(
            category=category,
            other_category=other_cat,
            product=product,
            reaction=random.choice(reactions),
        )

        results.append({
            "source": "social_media",
            "external_id": f"sm_{i:04d}",
            "text": text,
            "rating": None,
            "author": f"twitter_user_{i}",
            "date": f"2024-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
            "url": "https://twitter.com",
            "raw_json": {"platform": "twitter"},
            "language": "en",
        })

    logger.info(f"Generated {len(results)} social media posts")
    return results

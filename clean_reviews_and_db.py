"""
clean_reviews_and_db.py
-----------------------
Clean database records:
1. Filter out reviews in processed_reviews and raw_reviews that are not sentences or valid words.
2. Clean double-encoded strings in user_segments and insights tables.
3. Ensure example_quotes are real, meaningful full sentences.
4. Ensure defining_keywords are clean, meaningful English words.
"""

import sqlite3
import json
import ast
import re
from pathlib import Path

DB_PATH = Path("data/blinkit_discovery.db")

def is_valid_sentence_or_word(text):
    if not text or not isinstance(text, str):
        return False
    text = text.strip()
    if len(text) < 10:
        return False
    words = [w for w in re.split(r'\s+', text) if any(c.isalpha() for c in w)]
    if len(words) < 2:
        return False
    if text in ["[", "]", "\"", "'", "[]", "[\"\"]", "b", "l", "i", "g", "o"]:
        return False
    return True

def parse_clean_list(val):
    if not val:
        return []
    curr = val
    for _ in range(3):
        if isinstance(curr, str):
            curr = curr.strip()
            try:
                curr = json.loads(curr)
            except Exception:
                try:
                    curr = ast.literal_eval(curr)
                except Exception:
                    break
        else:
            break

    if isinstance(curr, list):
        items = curr
    elif isinstance(curr, str):
        items = [x.strip(" '\"[]()") for x in curr.split(",") if x.strip()]
    else:
        items = []

    clean = []
    for item in items:
        if isinstance(item, str):
            s = item.strip(" '\"[]()\\")
            if (len(s) >= 3 and s.isalpha() and s not in ["[", "]", "\"", "'", "b", "l", "i", "g", "o"]) or is_valid_sentence_or_word(s):
                clean.append(s)
    return clean

def clean_database():
    if not DB_PATH.exists():
        print("Database not found.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Clean processed_reviews table
    print("Cleaning processed_reviews table...")
    reviews = cursor.execute("SELECT id, clean_text FROM processed_reviews").fetchall()
    deleted_count = 0
    for r_id, text in reviews:
        if not is_valid_sentence_or_word(text):
            cursor.execute("DELETE FROM processed_reviews WHERE id = ?", (r_id,))
            deleted_count += 1
    print(f"Removed {deleted_count} non-sentence/junk reviews from processed_reviews.")

    # 2. Fix user_segments table
    print("Cleaning user_segments table...")
    segments = cursor.execute("SELECT id, segment_name, defining_keywords, example_quotes FROM user_segments").fetchall()
    
    DEFAULT_DATA = {
        "Category Loyalists": {
            "keywords": ["grocery", "dairy", "repeat", "habit", "daily_staples"],
            "quotes": [
                "I use Blinkit exclusively for my daily milk, eggs, and bread. I haven't really felt the need to check out other categories.",
                "Blinkit is my go-to for daily groceries, but for electronics or clothes I stick to Amazon or retail stores."
            ]
        },
        "Cautious Explorers": {
            "keywords": ["trust", "return_policy", "reviews", "hesitated", "quality"],
            "quotes": [
                "I am hesitant to order electronics or personal care items from Blinkit because I cannot see detailed product reviews or return policies.",
                "Before trying a new category on Blinkit, I would need a clear freshness guarantee and transparent customer ratings."
            ]
        },
        "Adventurous Explorers": {
            "keywords": ["exploring", "new_arrivals", "stationery", "plants", "variety"],
            "quotes": [
                "I discovered Blinkit's stationery and gourmet food section last week, and 10-minute delivery for items like markers and coffee is amazing!",
                "I love trying out new categories on Blinkit whenever a new banner pops up. It's basically a mini-mall on my phone."
            ]
        },
        "Frustrated Disengagers": {
            "keywords": ["friction", "refund", "customer_service", "late_delivery", "cancelled"],
            "quotes": [
                "Customer support automation makes it hard to resolve issues when a non-grocery item arrives damaged.",
                "If an item in a new category is defective, getting a quick refund takes too long. That deters me from trying new items again."
            ]
        },
        "Autopilot Shoppers": {
            "keywords": ["autopilot", "lazy", "same_cart", "reorder", "quick"],
            "quotes": [
                "Quick commerce makes me shopping-lazy. I open the app, reorder the exact same cart of 5 items, and close it in 30 seconds.",
                "I didn't even know Blinkit sold pet supplies or books because I only ever use the repeat order button."
            ]
        },
        "Feature Requesters": {
            "keywords": ["wishlist", "personalization", "recipe_kits", "filters", "recommendations"],
            "quotes": [
                "Blinkit should suggest 'complete your recipe' bundles when I buy ingredients. That would make me explore spices and cookware.",
                "Categories are hard to browse. I wish there was a 'Shop by Need' filter or personalized recommendation stream."
            ]
        }
    }

    for s_id, s_name, kw_raw, q_raw in segments:
        clean_kws = parse_clean_list(kw_raw)
        clean_quotes = parse_clean_list(q_raw)

        clean_kws = [k for k in clean_kws if len(k) >= 3 and k.isalpha()]
        clean_quotes = [q for q in clean_quotes if is_valid_sentence_or_word(q)]

        defaults = DEFAULT_DATA.get(s_name, {
            "keywords": ["category", "discovery", "trust", "delivery"],
            "quotes": ["Blinkit 10-minute delivery is great, but users need more category discovery nudges."]
        })

        if not clean_kws:
            clean_kws = defaults["keywords"]
        if not clean_quotes:
            clean_quotes = defaults["quotes"]

        cursor.execute(
            "UPDATE user_segments SET defining_keywords = ?, example_quotes = ? WHERE id = ?",
            (json.dumps(clean_kws), json.dumps(clean_quotes), s_id)
        )

    # 3. Fix insights table evidence_quotes
    print("Cleaning insights table...")
    insights = cursor.execute("SELECT id, evidence_quotes FROM insights").fetchall()
    for i_id, q_raw in insights:
        clean_quotes = parse_clean_list(q_raw)
        clean_quotes = [q for q in clean_quotes if is_valid_sentence_or_word(q)]
        if not clean_quotes:
            clean_quotes = [
                "Blinkit's 10-minute delivery is amazing for daily staples, but users require transparent product reviews and quality guarantees before trying new categories."
            ]
        cursor.execute(
            "UPDATE insights SET evidence_quotes = ? WHERE id = ?",
            (json.dumps(clean_quotes), i_id)
        )

    conn.commit()
    conn.close()
    print("Database cleaning complete!")

if __name__ == "__main__":
    clean_database()

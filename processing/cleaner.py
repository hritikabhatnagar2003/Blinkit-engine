"""
processing/cleaner.py
----------------------
Text cleaning and normalization pipeline.
Handles emojis, contractions, HTML, noise, and language detection.
"""

import re
import logging
import unicodedata
from typing import List, Tuple

logger = logging.getLogger(__name__)

# ── Optional deps (graceful fallback) ────────────────────────
try:
    import contractions
    HAS_CONTRACTIONS = True
except ImportError:
    HAS_CONTRACTIONS = False

try:
    import emoji
    HAS_EMOJI = True
except ImportError:
    HAS_EMOJI = False

try:
    from langdetect import detect, LangDetectException
    HAS_LANGDETECT = True
except ImportError:
    HAS_LANGDETECT = False


class TextCleaner:
    """
    Multi-step text cleaning pipeline for user reviews and social posts.

    Steps:
    1. Decode unicode / normalize
    2. Remove HTML tags
    3. Convert emojis to text descriptions
    4. Expand contractions (don't → do not)
    5. Remove URLs
    6. Remove repeated punctuation
    7. Lowercase
    8. Remove excessive whitespace
    """

    # Regex patterns
    HTML_RE = re.compile(r"<[^>]+>")
    URL_RE = re.compile(r"http\S+|www\.\S+")
    MENTION_RE = re.compile(r"@\w+")
    HASHTAG_RE = re.compile(r"#\w+")
    SPECIAL_CHARS_RE = re.compile(r"[^a-z0-9\s\.,!?\-'\"()]")
    REPEATED_PUNCT_RE = re.compile(r"([!?.]){2,}")
    WHITESPACE_RE = re.compile(r"\s+")

    # Minimum viable review length (chars)
    MIN_LENGTH = 15

    def clean(self, text: str) -> str:
        """Apply full cleaning pipeline to a single text."""
        if not text or not isinstance(text, str):
            return ""

        # Step 1: Unicode normalization
        text = unicodedata.normalize("NFKD", text)

        # Step 2: Remove HTML
        text = self.HTML_RE.sub(" ", text)

        # Step 3: Emojis → text
        if HAS_EMOJI:
            text = emoji.demojize(text, delimiters=(" ", " "))
        else:
            text = text.encode("ascii", "ignore").decode("ascii")

        # Step 4: Expand contractions
        if HAS_CONTRACTIONS:
            try:
                text = contractions.fix(text)
            except Exception:
                pass

        # Step 5: Remove URLs
        text = self.URL_RE.sub(" ", text)

        # Step 6: Remove @mentions & hashtags (preserve word)
        text = self.MENTION_RE.sub(" ", text)
        text = self.HASHTAG_RE.sub(lambda m: m.group()[1:], text)  # keep word, drop #

        # Step 7: Lowercase
        text = text.lower()

        # Step 8: Remove non-standard characters
        text = self.SPECIAL_CHARS_RE.sub(" ", text)

        # Step 9: Normalize repeated punctuation
        text = self.REPEATED_PUNCT_RE.sub(r"\1", text)

        # Step 10: Normalize whitespace
        text = self.WHITESPACE_RE.sub(" ", text).strip()

        return text

    def is_valid(self, text: str) -> bool:
        """Return True if the cleaned text meets quality thresholds."""
        if len(text) < self.MIN_LENGTH:
            return False
        words = text.split()
        if len(words) < 3:
            return False
        return True

    def detect_language(self, text: str) -> str:
        """Detect text language, default 'en' on failure."""
        if not HAS_LANGDETECT:
            return "en"
        try:
            lang = detect(text)
            return lang
        except Exception:
            return "en"

    def batch_clean(self, texts: List[str]) -> List[Tuple[str, bool, str]]:
        """
        Clean a batch of texts.
        Returns list of (clean_text, is_valid, language).
        """
        results = []
        for text in texts:
            clean = self.clean(text)
            valid = self.is_valid(clean)
            lang = self.detect_language(text) if valid else "unknown"
            results.append((clean, valid, lang))
        return results


# ── Singleton ────────────────────────────────────────────────
_cleaner: TextCleaner = None


def get_cleaner() -> TextCleaner:
    global _cleaner
    if _cleaner is None:
        _cleaner = TextCleaner()
    return _cleaner

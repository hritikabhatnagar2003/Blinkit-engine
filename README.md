# Blinkit AI-Powered Discovery Engine

## Problem Statement
Increase the percentage of Monthly Active Customers who purchase products from at least one new category every month on Blinkit.

## What This Engine Does

This system analyzes user feedback at scale — from Play Store reviews, product reviews, and social media conversations — to surface deep behavioral insights about why users stay in familiar categories and what would motivate category exploration.

## Research Questions Answered
1. Why do users repeatedly buy from the same categories?
2. What prevents users from exploring new categories?
3. How do users discover products today?
4. What role do habits play in shopping behavior?
5. What information do users need before trying a new category?
6. What frustrations emerge repeatedly?
7. Which user segments are more likely to experiment?
8. What unmet needs emerge consistently across discussions?

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 2. Run the Full Pipeline
```bash
python run_pipeline.py
```

### 3. Launch the Dashboard
```bash
python dashboard/app.py
```
Open: http://localhost:8050

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    DATA SOURCES                                   │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────────┐  │
│  │  Play Store  │ │    Reddit    │ │  Simulated Product      │  │
│  │   Reviews    │ │ Discussions  │ │     Reviews             │  │
│  └──────┬───────┘ └──────┬───────┘ └───────────┬─────────────┘  │
└─────────┼────────────────┼─────────────────────┼────────────────┘
          │                │                     │
          ▼                ▼                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                  INGESTION LAYER                                  │
│     Scrapers → Normalize → Deduplicate → SQLite Storage          │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                  NLP PROCESSING PIPELINE                          │
│   Clean → Detect Language → NER → Sentiment → ABSA → Keywords   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   THEME DISCOVERY ENGINE                          │
│   MiniLM Embeddings → BERTopic Clustering → Theme Mapping        │
│   → 8 Research Question Alignment → Prevalence Scoring          │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   INSIGHT GENERATION                              │
│   LLM Narrative Synthesis → Segment Analysis → Recommendation    │
│   Cards → Evidence Chains → Confidence Scoring                   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   VALIDATION LAYER                                │
│   Topic Coherence (c_v) → Coverage Analysis → Confidence Bands  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│               INTERACTIVE DASH DASHBOARD                          │
│   Overview | Themes | Insights | Segments | Validation           │
└─────────────────────────────────────────────────────────────────┘
```

## Zero-Cost Tool Stack

| Layer | Tool | Version |
|---|---|---|
| Core Language | Python | 3.11+ |
| Web Scraping | google-play-scraper, praw | Latest |
| NLP | spaCy, NLTK | en_core_web_sm |
| Embeddings | sentence-transformers | all-MiniLM-L6-v2 |
| Topic Modeling | BERTopic | Latest |
| Sentiment | transformers (distilbert) | Latest |
| LLM Insights | Groq API (free tier) | Latest |
| Storage | SQLite | Built-in |
| Dashboard | Plotly Dash | Latest |
| Testing | pytest | Latest |

## Directory Structure
```
Blinkit engine/
├── requirements.txt
├── config.py
├── run_pipeline.py
├── README.md
├── architecture.md
├── ingestion/
│   ├── play_store_scraper.py
│   ├── reddit_scraper.py
│   ├── social_scraper.py
│   └── review_simulator.py
├── processing/
│   ├── cleaner.py
│   ├── sentiment_analyzer.py
│   ├── entity_extractor.py
│   └── aspect_analyzer.py
├── engine/
│   ├── embedder.py
│   ├── topic_modeler.py
│   ├── insight_generator.py
│   ├── segment_analyzer.py
│   └── validator.py
├── storage/
│   ├── database.py
│   └── schema.sql
├── dashboard/
│   ├── app.py
│   ├── layouts/
│   └── assets/
└── data/
    ├── raw/
    ├── processed/
    └── outputs/
```

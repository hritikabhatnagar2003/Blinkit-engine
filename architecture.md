# Blinkit AI-Powered Discovery Engine
## Architecture & Technical Design

**Problem:** Increase % of Monthly Active Customers who purchase from at least one new category every month.

---

## System Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                         DATA SOURCES                                  │
│                                                                        │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐  │
│  │ Play Store │  │ App Store  │  │   Reddit   │  │ Consumer   │  │
│  │ Reviews    │  │ Reviews    │  │ Posts      │  │ Complaints │  │
│  │(google-play│  │(app-store- │  │(praw / free│  │(web        │  │
│  │  scraper)  │  │  scraper)  │  │   API)     │  │  scraper)  │  │
│  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  │
└────────┼───────────────┼───────────────┼───────────────┼──────────┘
         └───────────────┴───────┬───────┴───────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      INGESTION LAYER                                   │
│                                                                        │
│   ┌──────────────────────────────────────────────────────────────┐   │
│   │  Normalize → Deduplicate (external_id) → SQLite Insert       │   │
│   │  Schema: raw_reviews (source, text, rating, date, url)       │   │
│   └──────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────┬───────────────────────────┘
                                           │
                                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│                    NLP PROCESSING PIPELINE                             │
│                                                                        │
│  ┌──────────┐  ┌───────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │  Text     │  │ Language  │  │  Sentiment   │  │ Entity / NER   │  │
│  │ Cleaner  │→ │ Detection │→ │  Analysis    │→ │ Extraction     │  │
│  │(emoji,   │  │(langdetect│  │(DistilBERT   │  │(spaCy NER +    │  │
│  │ HTML,    │  │)          │  │ → TextBlob   │  │ Category alias  │  │
│  │ contrac- │  └───────────┘  │ → VADER)     │  │ matching)      │  │
│  │ tions)   │                 └──────────────┘  └────────────────┘  │
│  └──────────┘                                                         │
│                                                                        │
│  ┌──────────────────────────────────────────────────────────────┐    │
│  │  Aspect-Based Sentiment Analysis (ABSA)                       │    │
│  │  Aspects: delivery | pricing | discovery | trust |            │    │
│  │           product_quality | app_experience | service |        │    │
│  │           category_exploration                                 │    │
│  └──────────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────┬───────────────────────────┘
                                           │
                                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│                     THEME DISCOVERY ENGINE                             │
│                                                                        │
│  ┌──────────────────┐   ┌────────────────┐   ┌────────────────────┐  │
│  │  Embeddings       │   │ Dimensionality │   │   Clustering       │  │
│  │  all-MiniLM-L6-v2│→  │ Reduction      │→  │   HDBSCAN          │  │
│  │  (384-dim)        │   │ UMAP           │   │   (auto # topics)  │  │
│  │  sentence-        │   │ (5D)           │   │                    │  │
│  │  transformers     │   └────────────────┘   └────────────────────┘  │
│  └──────────────────┘                                                  │
│                              ↓                                         │
│  ┌──────────────────────────────────────────────────────────────┐    │
│  │  BERTopic → c-TF-IDF Topic Words → Label Generation          │    │
│  │  Research Question Mapping (Q1-Q8) via keyword scoring        │    │
│  │  Topic Enrichment: doc_count, avg_sentiment, coherence_score  │    │
│  └──────────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────┬───────────────────────────┘
                                           │
                                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      INSIGHT GENERATION                                │
│                                                                        │
│  ┌────────────────────────────────────────────────────────────┐      │
│  │  For each Research Question (Q1-Q8):                        │      │
│  │  1. Map best-fit topic cluster                              │      │
│  │  2. Extract evidence quotes (top 6 reviews)                 │      │
│  │  3. Call Groq LLaMA 3 API (free tier) with structured prompt│      │
│  │     OR generate template-based insight (offline fallback)   │      │
│  │  4. Parse: INSIGHT paragraph + RECOMMENDATION               │      │
│  │  5. Score: confidence = f(doc_count, sentiment, quotes)     │      │
│  └────────────────────────────────────────────────────────────┘      │
│                                                                        │
│  ┌────────────────────────────────────────────────────────────┐      │
│  │  User Segment Analysis                                      │      │
│  │  6 archetypes: Loyalists | Cautious | Explorers |           │      │
│  │               Frustrated | Autopilot | Feature Requesters   │      │
│  │  Classification via keyword scoring + rating alignment       │      │
│  └────────────────────────────────────────────────────────────┘      │
└──────────────────────────────────────────┬───────────────────────────┘
                                           │
                                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│                       VALIDATION LAYER                                 │
│                                                                        │
│  ✓ Topic Coherence (c_v ≥ 0.45)     — gensim CoherenceModel          │
│  ✓ Review Coverage (≥ 80%)          — % assigned to valid topic       │
│  ✓ Sentiment Accuracy (≥ 75%)       — spot-check vs. star ratings     │
│  ✓ Insight Confidence (avg ≥ 0.60)  — composite evidence score        │
│  ✓ Cross-Source Consistency (≥ 50%) — themes across 2+ sources        │
│  ✓ RQ Coverage (100%)               — all 8 questions answered        │
└──────────────────────────────────────────┬───────────────────────────┘
                                           │
                                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│                   INTERACTIVE DASH DASHBOARD                           │
│                    http://localhost:8050                               │
│                                                                        │
│  Tab 1: Overview      — Stats, sources, sentiment, RQ coverage        │
│  Tab 2: Themes        — Topic scatter, heatmap, topic cards           │
│  Tab 3: Insights      — 8 RQ answer cards + recommendations           │
│  Tab 4: Segments      — Radar, bars, profile cards                    │
│  Tab 5: Validation    — Gauge, radar, metric detail rows              │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Phase-by-Phase Breakdown

### Phase 1 — Data Ingestion
| Component | Tool | Data Volume | Cost |
|---|---|---|---|
| Play Store Scraper | google-play-scraper | Real user reviews | Free |
| App Store Scraper | requests / BeautifulSoup | Real app reviews | Free |
| Reddit Scraper | praw | Real posts & comments | Free API |
| Consumer Complaints Scraper | BeautifulSoup | Real complaint threads | Free |
| Social Scraper | snscrape / targeted scraper | Real social posts | Free |
| Storage | SQLite | All real sources | Free |

**Total corpus:** Real customer feedback scraped across live web & app store sources

### Phase 2 — NLP Processing
| Step | Tool | Output |
|---|---|---|
| Cleaning | contractions + emoji + regex | Normalized text |
| Language Detection | langdetect | lang field |
| Sentiment | DistilBERT → TextBlob → VADER | label, score (-1 to 1) |
| NER | spaCy en_core_web_sm | entities |
| Category Detection | alias mapping (25 categories) | categories_mentioned |
| Keywords | frequency scoring | top 15 keywords |
| ABSA | rule-based + model | 8 aspect sentiments |

### Phase 3 — Theme Discovery
| Step | Tool | Config |
|---|---|---|
| Embeddings | all-MiniLM-L6-v2 | 384-dim, normalized |
| UMAP | umap-learn | n_components=5, cosine metric |
| Clustering | HDBSCAN | min_cluster_size=5, auto |
| Topic Representation | BERTopic c-TF-IDF | top 10 words |
| RQ Mapping | keyword scoring | Q1-Q8 alignment |
| Fallback | K-Means (sklearn) | if BERTopic unavailable |

### Phase 4 — Insight Generation
| Component | Tool | Details |
|---|---|---|
| LLM Narratives | Groq LLaMA3-8b (free tier) | 512 tokens, T=0.3 |
| Fallback | Template engine | Always available |
| Confidence Scoring | Composite formula | doc_count + sentiment + quotes |
| Segment Classification | Rule-based keyword scoring | 6 archetypes |

### Phase 5 — Validation
| Metric | Method | Threshold |
|---|---|---|
| Topic Coherence | gensim c_v | ≥ 0.45 |
| Review Coverage | count query | ≥ 80% |
| Sentiment Accuracy | spot-check sample | ≥ 75% |
| Insight Confidence | avg composite score | ≥ 0.60 |
| Cross-Source Consistency | topic-source overlap | ≥ 50% |
| RQ Coverage | set membership check | 100% |

### Phase 6 — Dashboard
| Tab | Charts | Purpose |
|---|---|---|
| Overview | 3 donuts, bar, RQ grid | High-level summary |
| Themes | Scatter, heatmap, pie, cards | Topic exploration |
| Insights | 8 answer cards, conf chart | Research answers |
| Segments | Radar, bars, profile cards | User archetypes |
| Validation | Gauge, radar, metric rows | Quality assurance |

---

## Tool Stack (All Free)

| Category | Tool | Version | License |
|---|---|---|---|
| Runtime | Python | 3.11+ | PSF |
| Web Scraping | google-play-scraper | 1.2+ | MIT |
| Reddit API | praw | 7.7+ | BSD-2 |
| Social | snscrape | 0.7+ | MIT |
| NLP | spaCy | 3.7+ | MIT |
| Lexicon | NLTK + VADER | 3.8+ | Apache |
| Embeddings | sentence-transformers | 2.7+ | Apache |
| Topic Modeling | BERTopic | 0.16+ | MIT |
| Sentiment DL | transformers (DistilBERT) | 4.40+ | Apache |
| Clustering | hdbscan + umap-learn | Latest | BSD |
| LLM | Groq API (free tier) | Latest | Free tier |
| Storage | SQLite | Built-in | Public Domain |
| Dashboard | Plotly Dash | 2.17+ | MIT |
| ML Utils | scikit-learn | 1.4+ | BSD |
| Validation | gensim | 4.3+ | LGPL |
| Testing | pytest | 8.2+ | MIT |

---

## Research Questions Answered

| # | Question | Primary Signal | Key Segment |
|---|---|---|---|
| Q1 | Why same categories repeatedly? | Habit/routine keywords, high repeat patterns | Category Loyalists (35%) |
| Q2 | What prevents exploration? | Trust deficit, info gap signals | Cautious Explorers (20%) |
| Q3 | How do users discover? | Discovery channel mentions | All users |
| Q4 | Role of habits? | Autopilot/muscle memory language | Autopilot Shoppers (30%) |
| Q5 | Info needed before trying? | Review/detail request mentions | Information-Driven Buyers |
| Q6 | Repeated frustrations? | Negative sentiment clusters | Frustrated Disengagers |
| Q7 | Explorer segments? | High positive + exploration signals | Adventurous Explorers (15%) |
| Q8 | Unmet needs? | Wish/want/need language | Feature Requesters (10%) |

---

## Quick Start

```bash
# Install
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# Run full pipeline
python run_pipeline.py

# Fast demo (smaller dataset, no API needed)
python run_pipeline.py --demo

# Launch dashboard
python dashboard/app.py
# → http://localhost:8050
```

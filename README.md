# Redrob Candidate Discovery & Ranking Engine — Team Antigravity

This repository contains the source code, interactive dashboard, and metadata for our submission to the Intelligent Candidate Discovery & Ranking Challenge. 

Our solution ranks 100,000 candidate profiles against the Senior AI Engineer (Founding Team) job description, successfully avoiding keyword stuffing traps and filtering out simulated honeypots.

---

## 🚀 Key Features

1. **Multi-Stage Scoring Model**:
   * **Title Relevance**: Filters out irrelevant professions (e.g. HR, Marketing, Sales) by prioritizing Software, ML, Data, and AI engineering roles.
   * **Trust-Weighted Skills**: Verifies if listed skills are actually used in job history descriptions to defeat keyword stuffing.
   * **Behavioral Multipliers**: Dynamically penalizes candidates with long notice periods (>90 days), low recruiter response rates (<40%), or platform inactivity (>180 days).
   * **Location Fit**: Factors in proximity to Noida/Pune offices and relocation willingness.
2. **Honeypot Filtering**: Implements 4 distinct logic and timeline heuristics to detect and prune scrambled or impossible profiles (19,130 profiles filtered).
3. **Factual Reasoning Generation**: Generates 1-2 sentence justifications without static templates, citing specific candidate metrics and potential concerns.
4. **Deterministic Tie-Breaking**: Ranks candidates based on rounded score (4 decimals) descending and then lexicographically by `candidate_id` ascending.

---

## 🛠 Setup & Usage

### Prerequisites
- Python 3.10+ installed.
- Candidate dataset `candidates.jsonl` placed in this directory.

### Installation
Install dependencies:
```bash
pip install -r requirements.txt
```

### Run the Ranking Script
To generate the submission CSV (`team_antigravity.csv`):
```bash
python rank.py --candidates ./candidates.jsonl --out ./team_antigravity.csv
```
*Note: The script processes 100,000 candidates and completes in under 12 seconds on a single-core CPU.*

### Run the Format Validator
To verify the output file format:
```bash
python validate_submission.py team_antigravity.csv
```

### Launch the Interactive UI Dashboard
We built a beautiful local web interface to visualize the shortlist, inspect candidate profiles in detail, and download outputs:
```bash
python -m streamlit run app.py
```
Open **[http://localhost:8501](http://localhost:8501)** in your browser.

---

## 🎯 Top Selected Profiles

Our ranker correctly prioritizes top-tier engineering talent over keyword stuffers:
*   **Rank 1: Arjun Khanna (`CAND_0081846`)** — Ph.D. in Computer Engineering from IIT Delhi, ex-Lead AI Engineer at Razorpay. Shipped large-scale hybrid search and RAG matching pipelines.
*   **Rank 2: Vikram Banerjee (`CAND_0052328`)** — Stanford M.Tech CS, ex-Recommendation Systems Engineer at Amazon. Shipped production scale LLM fine-tuning and retrieval.

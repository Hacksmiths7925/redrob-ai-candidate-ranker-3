import streamlit as st
import json
import pandas as pd
import os
import math
from datetime import datetime

# Import ranking logic directly from rank.py
try:
    from rank import (
        is_honeypot_or_scrambled,
        evaluate_title_relevance,
        evaluate_skills,
        evaluate_yoe,
        evaluate_career_relevance,
        evaluate_location,
        get_behavioral_signals,
        evaluate_education,
        generate_reasoning,
        CURRENT_DATE
    )
except ImportError:
    st.error("Could not import rank.py ranking logic. Please ensure rank.py is in the same directory.")

# Page config
st.set_page_config(
    page_title="Redrob AI Candidate Ranking Hub",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium Style overrides
st.markdown("""
<style>
    .main {
        background-color: #0e1117;
        color: #c9d1d9;
    }
    .stButton>button {
        background-color: #ff4b4b;
        color: white;
        border-radius: 6px;
        padding: 0.5rem 1rem;
        font-weight: bold;
    }
    .metric-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 1rem;
        margin-bottom: 1rem;
    }
    .candidate-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #58a6ff;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.title("🎯 Redrob AI Candidate Discovery & Ranking Hub")
st.markdown("---")

# Load candidate pool helper
@st.cache_data(show_spinner="Loading candidate pool...")
def load_candidates_sample(file_path, limit=5000):
    candidates = []
    if not os.path.exists(file_path):
        return []
    with open(file_path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if not line.strip():
                continue
            candidates.append(json.loads(line))
            if len(candidates) >= limit:
                break
    return candidates

# Load all 100 candidates helper
@st.cache_data(show_spinner="Running ranking engine...")
def run_full_ranking(file_path):
    candidates_scored = []
    if not os.path.exists(file_path):
        return []
        
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            cid = cand.get("candidate_id")
            
            is_hp, reason = is_honeypot_or_scrambled(cand)
            if is_hp:
                candidates_scored.append({
                    "candidate_id": cid,
                    "score": 0.0,
                    "reasoning": f"Filtered: {reason}.",
                    "matched_core": [],
                    "matched_sec": [],
                    "record": cand,
                    "is_honeypot": True
                })
                continue
                
            title_score = evaluate_title_relevance(cand)
            skills_score, matched_core, matched_sec = evaluate_skills(cand)
            yoe_score = evaluate_yoe(cand)
            career_score = evaluate_career_relevance(cand)
            location_score = evaluate_location(cand)
            
            base_score = (
                title_score * 0.35 + 
                skills_score * 0.25 + 
                career_score * 0.20 + 
                yoe_score * 0.10 + 
                location_score * 0.10
            )
            
            behavior_mult = get_behavioral_signals(cand)
            edu_mult = evaluate_education(cand)
            final_score = base_score * behavior_mult * edu_mult
            final_score = max(0.0, min(1.0, final_score))
            
            candidates_scored.append({
                "candidate_id": cid,
                "score": final_score,
                "reasoning": "",
                "matched_core": matched_core,
                "matched_sec": matched_sec,
                "record": cand,
                "is_honeypot": False
            })
            
    # Sort
    candidates_scored.sort(key=lambda x: (-round(x["score"], 4), x["candidate_id"]))
    
    # Process top 100
    top_100 = candidates_scored[:100]
    for i, item in enumerate(top_100):
        item["score"] = round(item["score"], 4)
        item["reasoning"] = generate_reasoning(item["record"], item["score"], item["matched_core"], item["matched_sec"])
        item["rank"] = i + 1
        
    return top_100

# File Paths
workspace_dir = r"c:\Users\anshg\Downloads\[PUB] India_runs_data_and_ai_challenge (3)\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge"
candidates_file = os.path.join(workspace_dir, "candidates.jsonl")
output_csv = os.path.join(workspace_dir, "team_antigravity.csv")

# Sidebar
st.sidebar.title("Configuration")
st.sidebar.markdown("### Job Description")
st.sidebar.info(
    "**Role:** Senior AI Engineer\n\n"
    "**Company:** Redrob AI\n\n"
    "**Experience:** 5-9 Years\n\n"
    "**Core Requirements:** Vector DBs, Hybrid Search, Embeddings, Ranking Evaluation."
)

if not os.path.exists(candidates_file):
    st.error(f"Cannot find candidate file at {candidates_file}. Please check workspace path.")
else:
    st.sidebar.success("Candidates pool loaded successfully!")

# Main Dashboard sections
tab1, tab2 = st.tabs(["📊 Candidate Shortlist", "📋 Job Description Details"])

with tab2:
    st.subheader("Job Description: Senior AI Engineer — Founding Team")
    st.write(
        "We're looking for a Senior AI Engineer to own the intelligence layer of Redrob's product. "
        "The ideal candidate must tilt slightly toward a product-focused 'shipper' while maintaining high "
        "technical depth in modern ML systems (vector databases, dense/hybrid retrieval, embeddings)."
    )
    st.markdown("""
    ### Key Disqualifiers:
    - Pure academic/research backgrounds with no production deployments.
    - Title-chasers who switch companies every 1.5 years.
    - Candidates only experienced in consulting firms (TCS, Wipro, Infosys, etc.) in their entire career.
    - LangChain-only developers without deep pre-LLM ML/IR understanding.
    """)

with tab1:
    col1, col2 = st.columns([2, 3])
    
    with col1:
        st.subheader("Shortlist Control Panel")
        st.write("Click below to run the candidate ranking engine on the 100,000 profile pool.")
        
        run_btn = st.button("🚀 Run Ranker (100K Candidates)")
        
        # Load top 100
        top_100_data = []
        if run_btn or os.path.exists(output_csv):
            if run_btn:
                top_100_data = run_full_ranking(candidates_file)
            else:
                # Load existing CSV
                df_csv = pd.read_csv(output_csv)
                # Recover full records for top 100
                st.info("Loading pre-calculated ranking from team_antigravity.csv")
                # We load first 2000 to quickly find records
                all_cands = load_candidates_sample(candidates_file, limit=100000)
                cand_map = {c["candidate_id"]: c for c in all_cands}
                
                top_100_data = []
                for _, row in df_csv.iterrows():
                    cid = row["candidate_id"]
                    cand_rec = cand_map.get(cid, {})
                    
                    # Compute match items
                    _, matched_core, matched_sec = evaluate_skills(cand_rec) if cand_rec else (0, [], [])
                    top_100_data.append({
                        "candidate_id": cid,
                        "rank": int(row["rank"]),
                        "score": float(row["score"]),
                        "reasoning": row["reasoning"],
                        "record": cand_rec,
                        "matched_core": matched_core,
                        "matched_sec": matched_sec
                    })
            
            st.success("Successfully generated shortlist!")
            
            # Create interactive table
            df_table = pd.DataFrame([
                {
                    "Rank": item["rank"],
                    "Candidate ID": item["candidate_id"],
                    "Name": item["record"].get("profile", {}).get("anonymized_name", "Anonymous"),
                    "Current Title": item["record"].get("profile", {}).get("current_title", "N/A"),
                    "Score": item["score"]
                } for item in top_100_data
            ])
            
            st.markdown("### Top 100 Candidate List")
            selected_row = st.selectbox("Select a candidate to view their complete profile:", df_table["Candidate ID"])
            
            # Show Table
            st.dataframe(df_table, use_container_width=True, hide_index=True)
            
            # Download Button
            with open(output_csv, "r", encoding="utf-8") as f:
                st.download_button(
                    label="📥 Download Shortlist CSV",
                    data=f.read(),
                    file_name="team_antigravity.csv",
                    mime="text/csv"
                )
        else:
            st.warning("Click the button to run the ranking engine and view the candidates.")
            
    with col2:
        st.subheader("Selected Candidate Profile")
        if top_100_data and selected_row:
            # Find selected item
            selected_item = next(item for item in top_100_data if item["candidate_id"] == selected_row)
            cand = selected_item["record"]
            profile = cand.get("profile", {})
            signals = cand.get("redrob_signals", {})
            
            st.markdown(f"<div class='candidate-header'>{profile.get('anonymized_name', 'Anonymous')} ({selected_row})</div>", unsafe_allow_html=True)
            st.markdown(f"**Headline:** {profile.get('headline', 'N/A')}")
            
            # Reasoning callout
            st.warning(f"**AI Recruiter Justification:**\n\n{selected_item['reasoning']}")
            
            # Metrics
            m_col1, m_col2, m_col3 = st.columns(3)
            with m_col1:
                st.metric("Total Experience", f"{profile.get('years_of_experience', 0)} Yrs")
            with m_col2:
                st.metric("Expected Salary", f"{signals.get('expected_salary_range_inr_lpa', {}).get('min', 0)} - {signals.get('expected_salary_range_inr_lpa', {}).get('max', 0)} LPA")
            with m_col3:
                st.metric("Notice Period", f"{signals.get('notice_period_days', 0)} Days")
                
            m_col4, m_col5, m_col6 = st.columns(3)
            with m_col4:
                st.metric("Recruiter Response Rate", f"{int(signals.get('recruiter_response_rate', 0.0) * 100)}%")
            with m_col5:
                st.metric("Github Activity Score", f"{signals.get('github_activity_score', 0)}")
            with m_col6:
                st.metric("Open To Work", "Yes" if signals.get("open_to_work_flag") else "No")
                
            # Summary
            st.markdown("### Profile Summary")
            st.write(profile.get("summary", "N/A"))
            
            # Career History
            st.markdown("### Career History")
            for job in cand.get("career_history", []):
                st.markdown(f"**{job.get('title')}** at *{job.get('company')}* ({job.get('start_date')} to {job.get('end_date') or 'Present'})")
                st.caption(f"Industry: {job.get('industry')} | Duration: {job.get('duration_months')} months")
                st.write(job.get("description"))
                st.markdown("---")
                
            # Skills
            st.markdown("### Core Matched Skills")
            core_skills_tags = selected_item["matched_core"]
            sec_skills_tags = selected_item["matched_sec"]
            
            if core_skills_tags:
                st.write("**Core Skills:** " + ", ".join([f"`{s}`" for s in core_skills_tags]))
            if sec_skills_tags:
                st.write("**Secondary Skills:** " + ", ".join([f"`{s}`" for s in sec_skills_tags]))
                
            # Education
            st.markdown("### Education")
            for edu in cand.get("education", []):
                st.write(f"**{edu.get('degree')} in {edu.get('field_of_study')}** — {edu.get('institution')} ({edu.get('start_year')} - {edu.get('end_year')})")
                st.caption(f"Tier: {edu.get('tier')} | Grade: {edu.get('grade')}")
        else:
            st.info("Run the ranker on the left to inspect candidate profiles in detail.")

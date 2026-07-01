import json
import os
import sys
import argparse
import math
from datetime import datetime

# Simulated current date for the challenge
CURRENT_DATE = datetime(2026, 6, 29)

# Modern technologies launch thresholds (duration in months)
TECH_LAUNCH_LIMITS = {
    "LoRA": 60,                # 5 years (since 2021)
    "LangChain": 48,           # 4 years (since 2022)
    "RAG": 72,                 # 6 years (since 2020)
    "Pinecone": 84,            # 7 years (since 2019)
    "Milvus": 84,              # 7 years (since 2019)
    "Fine-tuning LLMs": 84,    # 7 years (since 2019)
    "Vector Databases": 96,    # 8 years (since 2018)
    "Transformers": 108,       # 9 years (since 2017)
}

# Role titles tiers
TIER1_TITLES = {"ai engineer", "machine learning", "ml engineer", "nlp", "deep learning", 
                 "computer vision", "applied scientist", "data scientist", "research scientist", 
                 "retrieval", "search engineer", "recommendation"}

TIER2_TITLES = {"software engineer", "backend", "fullstack", "full stack", "data engineer", 
                 "analytics engineer", "developer", "programmer", "tech lead", "technical lead", 
                 "architect", "staff engineer", "principal engineer", "engineering manager"}

TIER3_TITLES = {"qa", "test", "devops", "sre", "frontend", "front end", "product manager", "systems engineer"}

def parse_date(date_str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except:
        return None

def is_honeypot_or_scrambled(cand):
    # Heuristic 1: Salary range impossibility (min > max)
    sal = cand.get("redrob_signals", {}).get("expected_salary_range_inr_lpa", {})
    if sal:
        mn = sal.get("min", 0)
        mx = sal.get("max", 0)
        if mn > mx:
            return True, "Salary range impossibility (min > max)"
            
    # Heuristic 2: Career duration > calendar duration
    career = cand.get("career_history", [])
    for job in career:
        duration = job.get("duration_months", 0)
        start_s = job.get("start_date")
        end_s = job.get("end_date")
        
        start_d = parse_date(start_s)
        end_d = parse_date(end_s) if end_s else CURRENT_DATE
        
        if start_d:
            calendar_months = (end_d.year - start_d.year) * 12 + (end_d.month - start_d.month)
            if duration > calendar_months + 1:
                return True, f"Career duration anomaly in job at {job.get('company')}"
                
    # Heuristic 3: Expert or Advanced skills with 0 duration
    skills = cand.get("skills", [])
    for s in skills:
        prof = s.get("proficiency")
        dur = s.get("duration_months", 0)
        if prof in ("expert", "advanced") and dur == 0:
            return True, f"High proficiency skill '{s.get('name')}' with 0 duration"
            
    # Heuristic 4: Impossible tech durations
    for s in skills:
        name = s.get("name")
        dur = s.get("duration_months", 0)
        if name in TECH_LAUNCH_LIMITS and dur > TECH_LAUNCH_LIMITS[name]:
            return True, f"Impossible duration ({dur} months) for modern tech '{name}'"
            
    return False, None

def evaluate_title_relevance(cand):
    profile = cand.get("profile", {})
    curr_title = (profile.get("current_title") or "").lower()
    
    # Calculate current title score
    curr_score = 0.0
    if any(t in curr_title for t in TIER1_TITLES):
        curr_score = 1.0
    elif any(t in curr_title for t in TIER2_TITLES):
        curr_score = 0.6
    elif any(t in curr_title for t in TIER3_TITLES):
        curr_score = 0.2
        
    # Calculate max historical title score
    max_hist_score = 0.0
    career = cand.get("career_history", [])
    for job in career:
        title = (job.get("title") or "").lower()
        if any(t in title for t in TIER1_TITLES):
            max_hist_score = max(max_hist_score, 1.0)
        elif any(t in title for t in TIER2_TITLES):
            max_hist_score = max(max_hist_score, 0.6)
        elif any(t in title for t in TIER3_TITLES):
            max_hist_score = max(max_hist_score, 0.2)
            
    # Combine (weighted heavily on current title)
    title_score = curr_score * 0.7 + max_hist_score * 0.3
    return title_score

def evaluate_skills(cand):
    skills = cand.get("skills", [])
    career = cand.get("career_history", [])
    summary = (cand.get("profile", {}).get("summary") or "").lower()
    
    # Career description text to verify skills usage (anti-stuffing)
    career_text = " ".join([(j.get("description") or "").lower() for j in career]) + " " + summary
    
    # Core target skills
    core_skills = {
        "embeddings", "vector search", "retrieval", "semantic search", "sentence-transformers", 
        "faiss", "dense retrieval", "hybrid search", "elasticsearch", "opensearch", "pinecone", 
        "milvus", "qdrant", "weaviate", "chroma", "python", "ndcg", "mrr", "map"
    }
    
    secondary_skills = {
        "lora", "qlora", "llm fine-tuning", "fine-tuning llms", "peft", "learning to rank", 
        "learning-to-rank", "xgboost", "ltr", "distributed systems", "large-scale inference", 
        "inference optimization", "spark", "kubernetes", "docker", "gprc"
    }
    
    total_score = 0.0
    matched_core = []
    matched_secondary = []
    
    for s in skills:
        name = s.get("name")
        name_lower = name.lower()
        
        is_core = name_lower in core_skills or any(word in name_lower for word in ["vector database", "dense passage", "rerank"])
        is_sec = name_lower in secondary_skills
        
        if is_core or is_sec:
            prof = s.get("proficiency", "beginner")
            endorsements = s.get("endorsements", 0)
            dur = s.get("duration_months", 0)
            
            # Proficiency weight
            p_weight = {"expert": 1.0, "advanced": 0.8, "intermediate": 0.5, "beginner": 0.2}.get(prof, 0.2)
            
            # Endorsements and duration modifiers
            e_mod = 1.0 + math.log1p(endorsements) * 0.1
            d_mod = 1.0 + math.log1p(dur) * 0.1
            
            # Verify if skill is mentioned in career descriptions
            # If not mentioned, it gets a significant penalty (trust check)
            is_verified = name_lower in career_text
            trust_mult = 1.5 if is_verified else 0.4
            
            skill_score = (1.0 if is_core else 0.5) * p_weight * e_mod * d_mod * trust_mult
            total_score += skill_score
            
            if is_core:
                matched_core.append(name)
            else:
                matched_secondary.append(name)
                
    # Normalize skill score (15.0 is an empirical scale factor)
    normalized_score = min(1.0, total_score / 15.0)
    return normalized_score, matched_core, matched_secondary

def evaluate_yoe(cand):
    profile = cand.get("profile", {})
    yoe = profile.get("years_of_experience", 0)
    
    # Ideal range 5-9 years
    if 5.0 <= yoe <= 9.0:
        return 1.0
    elif 4.0 <= yoe < 5.0 or 9.0 < yoe <= 10.0:
        return 0.8
    elif 3.0 <= yoe < 4.0 or 10.0 < yoe <= 12.0:
        return 0.5
    elif 12.0 < yoe <= 15.0:
        return 0.3
    else:
        return 0.1

def evaluate_career_relevance(cand):
    career = cand.get("career_history", [])
    summary = (cand.get("profile", {}).get("summary") or "").lower()
    
    # Combine descriptions to look for production ML keywords
    text = " ".join([(j.get("description") or "").lower() for j in career]) + " " + summary
    
    keywords = [
        "production", "deploy", "scale", "metric", "latency", "ab test", "ndcg", "pipeline", 
        "index", "search", "retrieval", "rank", "recommend", "llm", "embedding", "vector", 
        "hybrid", "evaluation", "eval", "system", "real-time", "real time"
    ]
    
    matches = sum(1 for kw in keywords if kw in text)
    # Log-scaled matching score
    score = min(1.0, math.log1p(matches) / 3.0)
    return score

def evaluate_location(cand):
    profile = cand.get("profile", {})
    loc = (profile.get("location") or "").lower()
    country = (profile.get("country") or "").lower()
    willing_relocate = cand.get("redrob_signals", {}).get("willing_to_relocate", False)
    
    # If not in India and not willing to relocate, score 0.0 (visa constraints)
    if country and country != "india" and not willing_relocate:
        return 0.0
        
    # Primary regions (Noida, Pune, Delhi NCR, Gurgaon)
    primary_locs = ["noida", "pune", "delhi ncr", "gurgaon", "gurugram", "ghaziabad", "faridabad"]
    if any(p in loc for p in primary_locs):
        return 1.0
        
    # Tier-1 Indian hubs
    tier1_locs = ["bangalore", "bengaluru", "mumbai", "hyderabad", "chennai", "kolkata", "delhi"]
    if any(t in loc for t in tier1_locs):
        return 0.8 if willing_relocate else 0.4
        
    return 0.6 if willing_relocate else 0.1

def get_behavioral_signals(cand):
    signals = cand.get("redrob_signals", {})
    
    # 1. Open to work flag
    open_to_work = signals.get("open_to_work_flag", False)
    open_mult = 1.1 if open_to_work else 1.0
    
    # 2. Activity recency
    last_active_s = signals.get("last_active_date")
    last_active = parse_date(last_active_s)
    
    if last_active:
        days_inactive = (CURRENT_DATE - last_active).days
        if days_inactive <= 30:
            active_mult = 1.0
        elif days_inactive <= 90:
            active_mult = 0.8
        elif days_inactive <= 180:
            active_mult = 0.5
        else:
            active_mult = 0.2  # Penalty for >6 months inactive
    else:
        active_mult = 0.2
        
    # 3. Recruiter response rate
    resp_rate = signals.get("recruiter_response_rate", 0.0)
    if resp_rate >= 0.7:
        resp_mult = 1.0
    elif resp_rate >= 0.4:
        resp_mult = 0.8
    else:
        resp_mult = 0.4  # Penalty for very low response rates
        
    # 4. Notice period
    notice = signals.get("notice_period_days", 90)
    if notice <= 30:
        notice_mult = 1.0
    elif notice <= 60:
        notice_mult = 0.8
    elif notice <= 90:
        notice_mult = 0.6
    else:
        notice_mult = 0.3  # Down-weight heavily for >90 days notice
        
    return open_mult * active_mult * resp_mult * notice_mult

def evaluate_education(cand):
    education = cand.get("education", [])
    multiplier = 1.0
    for edu in education:
        tier = edu.get("tier")
        if tier == "tier_1":
            multiplier = max(multiplier, 1.1)
        elif tier == "tier_2":
            multiplier = max(multiplier, 1.05)
    return multiplier

def generate_reasoning(cand, score, matched_core, matched_sec):
    profile = cand.get("profile", {})
    signals = cand.get("redrob_signals", {})
    
    name = profile.get("anonymized_name", "Candidate")
    yoe = profile.get("years_of_experience", 0)
    title = profile.get("current_title", "Engineer")
    loc = profile.get("location", "India")
    notice = signals.get("notice_period_days", 90)
    resp_rate = int(signals.get("recruiter_response_rate", 0.0) * 100)
    
    # Extract companies worked at
    career = cand.get("career_history", [])
    companies = []
    for job in career[:2]:
        co = job.get("company")
        if co and co not in companies:
            companies.append(co)
    co_str = " and ".join(companies) if companies else "product companies"
    
    # Pick a subset of matching core skills
    skills_slice = matched_core[:3] if matched_core else (matched_sec[:3] if matched_sec else ["AI/ML"])
    skills_str = ", ".join(skills_slice)
    
    # Engagement / activity status
    last_active_s = signals.get("last_active_date")
    last_active = parse_date(last_active_s)
    active_days = (CURRENT_DATE - last_active).days if last_active else 365
    
    # Build list of concerns/gaps
    gaps = []
    if notice > 60:
        gaps.append(f"{notice}-day notice")
    if active_days > 90:
        gaps.append("low platform activity")
    if resp_rate < 50:
        gaps.append(f"{resp_rate}% response rate")
    if "noida" not in loc.lower() and "pune" not in loc.lower():
        gaps.append("requires relocation")
        
    gap_str = ""
    if gaps:
        gap_str = f" Concern on {', '.join(gaps)}."
        
    # Variation in phrasing templates based on score magnitude
    if score >= 0.85:
        templates = [
            f"Senior {title} with {yoe} YOE, demonstrating strong experience in {skills_str} at {co_str}. Highly active with a {resp_rate}% recruiter response rate.{gap_str}",
            f"Strong AI engineer ({yoe} YOE) who has shipped {skills_str} to production. Highly relevant background at {co_str}; excellent location and engagement fit.{gap_str}",
            f"Matches the product-over-research JD mandate. {yoe} YOE including building {skills_str} systems at {co_str}. Active candidate.{gap_str}"
        ]
    elif score >= 0.70:
        templates = [
            f"{title} with {yoe} YOE and solid matching skills in {skills_str}. Built search/retrieval systems at {co_str}.{gap_str}",
            f"Backend-ML hybrid profile with {yoe} years experience. Solid hands-on background in {skills_str}.{gap_str}",
            f"Applied ML engineer with {yoe} YOE at {co_str}. Good technical foundation in {skills_str} but has minor profile gaps.{gap_str}"
        ]
    else:
        templates = [
            f"Candidate has adjacent software experience ({yoe} YOE) and some exposure to {skills_str}.{gap_str}",
            f"Software professional with {yoe} YOE. Matches some JD components but shows limitations in active ML system deployments.{gap_str}",
            f"Has matching skills in {skills_str} but YOE or location profile represents a lower-tier match.{gap_str}"
        ]
        
    # Select template deterministically using candidate_id to keep reasoning stable but varied
    id_num = sum(ord(char) for char in cand.get("candidate_id", ""))
    template = templates[id_num % len(templates)]
    
    return template

def main():
    parser = argparse.ArgumentParser(description="Rank candidates against Senior AI Engineer JD")
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl file")
    parser.add_argument("--out", required=True, help="Path to write the submission CSV")
    args = parser.parse_args()
    
    print(f"Starting candidate ranking using dataset: {args.candidates}")
    
    candidates_scored = []
    honeypot_count = 0
    total_count = 0
    
    with open(args.candidates, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            cand = json.loads(line)
            total_count += 1
            
            cid = cand.get("candidate_id")
            
            # Check for honeypot/scrambled profiles
            is_hp, reason = is_honeypot_or_scrambled(cand)
            if is_hp:
                honeypot_count += 1
                # Honeypots get a score of 0.0 to prevent them from being ranked
                candidates_scored.append({
                    "candidate_id": cid,
                    "score": 0.0,
                    "reasoning": f"Filtered: {reason}.",
                    "matched_core": [],
                    "matched_sec": [],
                    "record": cand
                })
                continue
                
            # Score valid candidates
            title_score = evaluate_title_relevance(cand)
            skills_score, matched_core, matched_sec = evaluate_skills(cand)
            yoe_score = evaluate_yoe(cand)
            career_score = evaluate_career_relevance(cand)
            location_score = evaluate_location(cand)
            
            # Combine components
            base_score = (
                title_score * 0.35 + 
                skills_score * 0.25 + 
                career_score * 0.20 + 
                yoe_score * 0.10 + 
                location_score * 0.10
            )
            
            # Multipliers
            behavior_mult = get_behavioral_signals(cand)
            edu_mult = evaluate_education(cand)
            
            final_score = base_score * behavior_mult * edu_mult
            
            # Clamp between 0.0 and 1.0
            final_score = max(0.0, min(1.0, final_score))
            
            candidates_scored.append({
                "candidate_id": cid,
                "score": final_score,
                "reasoning": "", # Will generate only for top 100
                "matched_core": matched_core,
                "matched_sec": matched_sec,
                "record": cand
            })
            
    print(f"Processed {total_count} candidates. Filtered {honeypot_count} honeypots/scrambled profiles.")
    
    # Sort candidates using rounded score (4 decimal places) to match CSV output precision,
    # and candidate_id ascending to break ties deterministically as required by validator.
    candidates_scored.sort(key=lambda x: (-round(x["score"], 4), x["candidate_id"]))
    
    # Take top 100
    top_100 = candidates_scored[:100]
    
    # Generate reasonings for the top 100 candidates
    for i, item in enumerate(top_100):
        # Round the score to match CSV output
        item["score"] = round(item["score"], 4)
        raw_score = item["score"]
        
        # Format reasonings dynamically
        reason = generate_reasoning(item["record"], raw_score, item["matched_core"], item["matched_sec"])
        item["reasoning"] = reason
        item["rank"] = i + 1
        
    # Write to CSV
    # Columns: candidate_id,rank,score,reasoning
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        import csv
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for item in top_100:
            score_formatted = f"{item['score']:.4f}"
            writer.writerow([item["candidate_id"], item["rank"], score_formatted, item["reasoning"]])
            
    print(f"Successfully ranked candidates. Top 100 saved to {args.out}")

if __name__ == "__main__":
    main()

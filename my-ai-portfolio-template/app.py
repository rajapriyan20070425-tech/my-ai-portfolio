import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from openai import OpenAI


ROOT = Path(__file__).parent
SAMPLE_CSV = ROOT / "data" / "sample_candidates.csv"
REQUIRED_COLUMNS = {
    "candidate_id",
    "degree",
    "experience_years",
    "skills",
    "projects",
    "certifications",
}
MODEL = "openai/gpt-oss-120b"


def load_prompt(filename: str) -> str:
    return (ROOT / "prompts" / filename).read_text(encoding="utf-8")


def get_api_key() -> str:
    try:
        secret = st.secrets.get("GROQ_API_KEY", "")
    except (AttributeError, FileNotFoundError):
        secret = ""
    return secret or os.getenv("GROQ_API_KEY", "")


def parse_json_response(content: str, label: str) -> dict:
    if not content:
        raise ValueError(f"The model returned an empty {label} response.")
    text = content.strip()
    if text.startswith("```"):
        text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        result = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"The model returned invalid JSON for {label}: {error.msg}.") from error
    if not isinstance(result, dict):
        raise ValueError(f"The model response for {label} must be a JSON object.")
    return result


def call_model(client: OpenAI, prompt: str, label: str) -> dict:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    return parse_json_response(response.choices[0].message.content or "", label)


def validate_csv(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        raise ValueError("The CSV is empty or contains no candidate rows.")
    missing = sorted(REQUIRED_COLUMNS - set(frame.columns))
    if missing:
        raise ValueError("Missing required column(s): " + ", ".join(missing))

    frame = frame.copy()
    frame["candidate_id"] = frame["candidate_id"].fillna("").astype(str).str.strip()
    if frame["candidate_id"].eq("").any():
        raise ValueError("Every candidate row must have a candidate_id.")
    if frame["candidate_id"].duplicated().any():
        raise ValueError("candidate_id values must be unique.")

    frame["experience_years"] = pd.to_numeric(frame["experience_years"], errors="coerce")
    if frame["experience_years"].isna().any() or (frame["experience_years"] < 0).any():
        raise ValueError("experience_years must contain non-negative numbers for every candidate.")
    for column in ("degree", "skills", "projects", "certifications"):
        frame[column] = frame[column].fillna("").astype(str)
    return frame


def extract_skills(client: OpenAI, job_description: str) -> dict:
    prompt = load_prompt("extract_skills.txt").replace("{job_description}", job_description)
    result = call_model(client, prompt, "skill extraction")
    for key in ("must_have_skills", "nice_to_have_skills"):
        value = result.get(key)
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ValueError(f"Skill extraction must include {key} as a list of strings.")
        result[key] = value
    return result


def score_candidates(client: OpenAI, job_description: str, skills: dict, candidates: pd.DataFrame) -> list:
    candidate_records = candidates[
        ["candidate_id", "degree", "experience_years", "skills", "projects", "certifications"]
    ].to_dict(orient="records")
    prompt = load_prompt("score_candidates.txt")
    prompt = prompt.replace("{job_description}", job_description)
    prompt = prompt.replace("{extracted_skills}", json.dumps(skills, ensure_ascii=True))
    prompt = prompt.replace("{candidates}", json.dumps(candidate_records, ensure_ascii=True))
    result = call_model(client, prompt, "candidate scoring")
    scored = result.get("candidates")
    if not isinstance(scored, list):
        raise ValueError("Candidate scoring must include a candidates list.")

    expected_ids = set(candidates["candidate_id"])
    seen_ids = set()
    for item in scored:
        if not isinstance(item, dict):
            raise ValueError("Each scored candidate must be a JSON object.")
        candidate_id = item.get("candidate_id")
        if candidate_id not in expected_ids or candidate_id in seen_ids:
            raise ValueError("The model returned an unknown or duplicate candidate_id.")
        seen_ids.add(candidate_id)
        score = item.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100:
            raise ValueError(f"Candidate {candidate_id} must have a numeric score from 0 to 100.")
        for key in ("matched_skills", "missing_skills"):
            if not isinstance(item.get(key), list) or not all(isinstance(skill, str) for skill in item[key]):
                raise ValueError(f"Candidate {candidate_id} must include {key} as a list of strings.")
        justification = item.get("justification")
        if not isinstance(justification, str) or len([line for line in justification.splitlines() if line.strip()]) != 2:
            raise ValueError(f"Candidate {candidate_id} must have a two-line justification.")
    if seen_ids != expected_ids:
        raise ValueError("The model did not return a score for every candidate that passed the hard filters.")
    return sorted(scored, key=lambda item: (-item["score"], item["candidate_id"]))


st.set_page_config(page_title="Candidate Match", page_icon="📋", layout="wide")
st.title("Candidate Match")
st.caption("AI-assisted resume-to-job-description matching. A human must make all final hiring decisions.")
st.warning("Use synthetic or properly authorized data only. Do not upload real personal, sensitive, or confidential information.")

with st.sidebar:
    st.header("Candidate data")
    use_sample = st.checkbox("Use bundled sample CSV when no file is uploaded", value=True)
    uploaded_file = st.file_uploader("Upload a candidate CSV", type=["csv"])

try:
    if uploaded_file is not None:
        source_frame = pd.read_csv(uploaded_file)
        source_label = uploaded_file.name
    elif use_sample and SAMPLE_CSV.exists():
        source_frame = pd.read_csv(SAMPLE_CSV)
        source_label = "Bundled sample CSV"
    else:
        st.info("Upload a CSV file or enable the bundled sample CSV.")
        st.stop()
    candidates_df = validate_csv(source_frame)
except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError, ValueError) as error:
    st.error(f"Could not use the selected CSV: {error}")
    st.stop()

st.subheader(f"Candidate data preview — {source_label}")
st.dataframe(candidates_df, use_container_width=True, hide_index=True)

with st.form("matching_form"):
    st.subheader("Job requirements and hard filters")
    job_description = st.text_area(
        "Job description",
        placeholder="Paste the role description. The model will identify must-have and nice-to-have skills.",
        height=180,
    )
    max_experience = int(candidates_df["experience_years"].max())
    min_experience = st.number_input(
        "Minimum experience (years)",
        min_value=0,
        max_value=max_experience,
        value=0,
        step=1,
    )
    degrees = ["Any degree"] + sorted(candidates_df["degree"].dropna().unique().tolist())
    selected_degree = st.selectbox("Degree filter", degrees)
    shortlist_threshold = st.slider("Shortlist score threshold", min_value=0, max_value=100, value=60)
    submitted = st.form_submit_button("Extract skills and score candidates")

if submitted:
    if not job_description.strip():
        st.error("Enter a job description before scoring candidates.")
        st.stop()

    # Apply deterministic eligibility filters before sending any candidate rows to the model.
    eligible_df = candidates_df.loc[candidates_df["experience_years"] >= min_experience].copy()
    if selected_degree != "Any degree":
        eligible_df = eligible_df.loc[eligible_df["degree"] == selected_degree].copy()

    if eligible_df.empty:
        st.warning("No candidates passed the selected hard filters. Adjust the filters and try again.")
        st.stop()

    api_key = get_api_key()
    if not api_key:
        st.error("Missing GROQ_API_KEY. Add it to Streamlit Community Cloud Secrets or your local environment.")
        st.stop()

    client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
    try:
        with st.spinner("Extracting job skills and scoring eligible candidates..."):
            extracted_skills = extract_skills(client, job_description)
            scored_candidates = score_candidates(client, job_description, extracted_skills, eligible_df)
        st.session_state["match_results"] = {
            "skills": extracted_skills,
            "scores": scored_candidates,
            "eligible": eligible_df,
            "threshold": shortlist_threshold,
        }
    except (ValueError, KeyError) as error:
        st.error(f"Could not validate the AI response: {error}")
        st.stop()
    except Exception as error:
        st.error(f"Groq request failed ({type(error).__name__}): {error}")
        st.stop()

results = st.session_state.get("match_results")
if results:
    st.subheader("Job description skill extraction")
    st.json(results["skills"])

    score_df = pd.DataFrame(results["scores"])
    candidate_info = results["eligible"].set_index("candidate_id")
    score_df = score_df.join(candidate_info[["degree", "experience_years"]], on="candidate_id")
    shortlist = score_df.loc[score_df["score"] >= results["threshold"]].copy()
    st.subheader(f"Ranked shortlist (score ≥ {results['threshold']})")
    if shortlist.empty:
        st.info("No eligible candidates met the current shortlist threshold.")
    else:
        shortlist["matched_skills"] = shortlist["matched_skills"].apply(lambda values: ", ".join(values) or "None")
        shortlist["missing_skills"] = shortlist["missing_skills"].apply(lambda values: ", ".join(values) or "None")
        st.dataframe(
            shortlist[
                ["candidate_id", "degree", "experience_years", "score", "matched_skills", "missing_skills", "justification"]
            ],
            use_container_width=True,
            hide_index=True,
        )

    st.subheader("Compare any two scored candidates")
    scored_ids = [item["candidate_id"] for item in results["scores"]]
    if len(scored_ids) < 2:
        st.info("At least two candidates must pass the hard filters to compare them.")
    else:
        col_a, col_b = st.columns(2)
        first_id = col_a.selectbox("First candidate", scored_ids, key="compare_first")
        second_options = [candidate_id for candidate_id in scored_ids if candidate_id != first_id]
        second_id = col_b.selectbox("Second candidate", second_options, key="compare_second")
        first = next(item for item in results["scores"] if item["candidate_id"] == first_id)
        second = next(item for item in results["scores"] if item["candidate_id"] == second_id)
        detail_columns = st.columns(2)
        for column, item in zip(detail_columns, (first, second)):
            with column:
                details = candidate_info.loc[item["candidate_id"]]
                st.markdown(f"**{item['candidate_id']} — {details['degree']}**")
                st.metric("Score", f"{item['score']:.0f}/100")
                st.write(f"Experience: {details['experience_years']} years")
                st.write("Matched skills:", ", ".join(item["matched_skills"]) or "None")
                st.write("Missing skills:", ", ".join(item["missing_skills"]) or "None")
                st.write(item["justification"])

st.caption(f"Scoring model: Groq `{MODEL}`. Scores are advisory and may be incorrect or biased.")

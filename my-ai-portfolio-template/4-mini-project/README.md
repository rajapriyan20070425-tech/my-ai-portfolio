# Candidate Match

## Problem and dataset source

This app demonstrates AI-assisted matching of candidate profiles to a job description. It
uses the provided `candidates.csv` as a synthetic, example dataset, copied to
`data/sample_candidates.csv`. Do not upload real personal, sensitive, or confidential data.

## AI workflow and prompts

1. Load a CSV and validate that it has `candidate_id`, `degree`, `experience_years`, `skills`,
   `projects`, and `certifications`.
2. The app applies the minimum-experience and exact-degree filters with pandas before sending
   any candidate rows to the model.
3. `prompts/extract_skills.txt` asks the model to return must-have and nice-to-have skills as
   JSON. For descriptions without clear skills, it is instructed to return empty lists.
4. `prompts/score_candidates.txt` asks the model for a 0–100 score, evidence-based matched and
   missing skills, and exactly two justification lines per eligible candidate.
5. The app validates the JSON response, shows the ranked shortlist, and supports a side-by-side
   comparison of any two scored candidates.

## Model and API key

The app calls Groq's OpenAI-compatible API using `openai/gpt-oss-120b`. The requested “GPT-OSS
121 billion” model name is not the Groq model identifier; this config uses Groq's published
120B GPT-OSS model identifier. The API key is read from Streamlit Secrets (`GROQ_API_KEY`) or
the local environment. Never put a real key in source control. `.env.example` contains only a
placeholder.



link == https://my-ai-portfolio-6g64nwzjwp2f5cqu93ci3i.streamlit.app/
For Streamlit Community Cloud, deploy this repository and add the key in the app's **Settings
→ Secrets**:

```toml
GROQ_API_KEY = "your-key"
```

## Run locally

Install dependencies with `pip install -r requirements.txt`, then start with
`streamlit run app.py`. The bundled sample CSV is selected automatically unless a user uploads
a different file.

## Test results and prompt improvement

See [test-log.md](./test-log.md). The user requested that the app and tests not be run, so the
acceptance scenarios are marked **NOT RUN** and no pass/fail claim is made. One prompt change
was made: the active scoring prompt adds a direct-evidence rule for matched skills compared
with `prompts/score_candidates_before.txt`. Its re-test was not run; whether it helped is
unknown.

Same-candidate score stability also remains unmeasured until the same candidate and job
description are submitted repeatedly and the returned scores are compared.

## Responsible AI checks

- The sample dataset contains no direct personal contact details.
- The app warns users not to upload real personal, sensitive, or confidential information.
- Prompts restrict assessment to job-related evidence and prohibit inferring protected traits.
- Hard eligibility filters are deterministic and applied before AI scoring.
- AI output is advisory and may be incorrect or biased. Final hiring decisions stay with a
  human; the tool must not be used as the sole basis for a hiring decision.

## Live app

Not deployed yet. Add the deployed Streamlit Community Cloud URL here after publishing.

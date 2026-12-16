# Test log

Execution status: **Not run**. Per the user request, the app and test inputs were not run.
The cases below are the planned manual acceptance inputs; no pass/fail result is claimed.

| # | Test input / scenario | Expected result | Result |
|---|---|---|---|
| 1 | Load the bundled sample CSV | Preview shows candidate rows and all required columns | NOT RUN |
| 2 | Upload a valid CSV with the required schema | Preview loads successfully | NOT RUN |
| 3 | Upload an empty CSV | Clear empty-file error; scoring does not start | NOT RUN |
| 4 | Upload a CSV missing `skills` | Error names the missing required column | NOT RUN |
| 5 | Upload a CSV with a malformed experience value | Clear non-negative numeric validation error | NOT RUN |
| 6 | Set minimum experience above a candidate's experience | Candidate is excluded before any AI scoring request | NOT RUN |
| 7 | Select an exact degree filter | Only that degree reaches the scoring request | NOT RUN |
| 8 | Enter a job description with explicit required and preferred skills | Extraction JSON separates must-have and nice-to-have skills | NOT RUN |
| 9 | Enter a job description with no clear skills | Extraction may return empty arrays; scoring notes limited evidence | NOT RUN |
| 10 | Include two candidates with identical profiles but unique IDs | Both appear once with separate IDs in scoring output | NOT RUN |
| 11 | Set a shortlist threshold and score candidates | Ranked shortlist includes score, matched/missing skills, and two-line justification | NOT RUN |
| 12 | Compare two scored candidates | Side-by-side details render for the selected pair | NOT RUN |
| 13 | Omit `GROQ_API_KEY` | Clear configuration error; no API request is sent | NOT RUN |
| 14 | Submit the same candidate and JD twice | Scores can be compared; observed stability is reported only after execution | NOT RUN |
| 15 | Return malformed or incomplete model JSON | A visible response-validation error is shown | NOT RUN |

## Prompt change and re-test

One prompt change was made between `prompts/score_candidates_before.txt` and
`prompts/score_candidates.txt`: this sentence was added: “A matched skill must be directly
supported by the candidate record; list unobserved extracted requirements as missing.” The
planned re-test was **not run**, so whether this change improved accuracy or consistency is
**unknown**.

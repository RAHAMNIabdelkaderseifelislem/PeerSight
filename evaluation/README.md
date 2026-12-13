# PeerSight evaluation pipeline (v0.9)

This pipeline checks how well PeerSight's recommendation agrees with real venue decisions.

## License gate (required before any run)
`config.json` has a `data_license` block. `run_eval.py` refuses to call any provider while `third_party_llm_permitted` is not `true` and `permission_evidence` is empty. The PeerRead repo has no license and says some data is withheld "due to licensing constraints", so the gate is closed. Check it with `python evaluation/run_eval.py --check-gate` (exit 2 = blocked).

## Automation (GitHub Actions)
`.github/workflows/evaluation.yml` runs on manual trigger only (Actions tab, "Evaluation", "Run workflow"). It runs the lint and unit tests, then the license gate. Only if the gate is open does it review papers. Provider keys must be stored as repository secrets with these names: `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `NVIDIA_API_KEY`, `COHERE_API_KEY`, `GEMINI_API_KEY`. Results are kept in the Actions cache between runs so the daily budget carries over. Raw reviews are not uploaded as artifacts. Only the summary is.

## Tests
`python -m unittest discover -s evaluation -p "test_*.py" -v` (no API calls).

## Data
- Source: PeerRead (Kang et al., NAACL 2018), `data/iclr_2017`, from github.com/allenai/PeerRead.
- The repository states no license for this data. It is used for internal evaluation only. PDFs are not committed.
- Sample: 20 accepted and 20 rejected papers, drawn with seed 2026 (see `config.json`). `manifest.csv` lists the ids, titles, and labels.

## Steps
```bash
# 1. Get the data (not committed)
git clone --depth 1 https://github.com/allenai/PeerRead.git ~/.cache/PeerRead

# 2. Build the manifest (already committed; re-run only to change the sample)
python evaluation/make_sample.py --peerread ~/.cache/PeerRead

# 3. Run the reviews. Resumable. Stops before the daily token budget.
GROQ_API_KEY=... python evaluation/run_eval.py

# 4. Score
python evaluation/score.py
```

## Provider
Primary: Groq's OpenAI-compatible endpoint with `openai/gpt-oss-120b`, on the free tier. The runner paces requests (`PEERSIGHT_TPM_LIMIT`) and stops before the daily token budget in `config.json`. Provider limits change; check each provider's page before a run.

Fallbacks (`fallbacks` in `config.json`): if Groq still returns HTTP 429 after PeerSight's own retries, the paper is retried with the next provider whose API key is set in the environment. Keys are read from the environment only. A paper that every provider rate-limited is not recorded, so it stays pending. Each result records `provider` and `attempts`. Daily limits are kept per provider in `results/usage.json`.

Providers with a fallback entry (free tiers as found on 2026-12-19 to 2026-12-22; re-check before use):
- OpenRouter (`OPENROUTER_API_KEY`): ':free' models, 20 RPM, 50 requests/day. Hosting providers may log prompts.
- NVIDIA NIM (`NVIDIA_API_KEY`, model `qwen/qwen4-35b-a3b`): trial endpoints, about 40 RPM, not published. gpt-oss is no longer listed there, and nemotron-3-ultra returned 404 for this account. Not for production. Terms allow NVIDIA to use content.
- Cohere (`COHERE_API_KEY`): trial key, 20 RPM, 1,000 calls per month. Non-commercial only. Model id not verified.
- Google Gemini (`GEMINI_API_KEY`): free tier shown only in AI Studio. Prompts may be used to improve Google products outside the EEA, UK and Switzerland. Endpoint and model id not verified.

Providers checked and not used: Cerebras (no permanent free tier, card needed for trial), Mistral (free mode gives no API use), Cloudflare Workers AI (not an OpenAI-style endpoint here), SiliconFlow and ModelScope (identity verification), Alibaba Cloud (one-time quota, account needed), SambaNova (card requirement unclear).

## Scoring
- Accept and Minor Revision count as "accept". Major Revision and Reject count as "reject". Change `positive_recommendations` in `config.json` to test another mapping.
- Papers without a parsed recommendation are not scored. They are not counted as wrong.

## Outputs
- `evaluation/results/` is not committed (see `evaluation/.gitignore`). It holds the raw reviews, the daily usage, and the local score files.
- No accuracy figure is published or committed. `score.py` writes its numbers locally only. Do not quote them as results of the architecture.
- `results/usage.json` holds tokens used per provider per day (UTC date). It stays local too.

## Honesty rules
- Report the numbers this run produces. Do not add acceptance rates or results without a source and year.
- Balanced samples do not estimate accuracy on real submissions. See the limits in `REPORT.md`.

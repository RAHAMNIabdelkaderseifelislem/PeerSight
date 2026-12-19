---
sidebar_position: 10
---

# Evaluation

PeerSight has an evaluation pipeline in the repository under `evaluation/`. It
checks how the tool's recommendation compares with real venue decisions on a
small sample of papers.

## What it measures

- **Data:** PeerRead, ICLR 2017 accept and reject decisions (Kang et al., NAACL 2018, `data/iclr_2017`). A stratified sample of 40 papers, 20 per class, drawn with seed 2026.
- **Question:** does the recommendation (Accept or Minor Revision counts as accept) agree with the venue decision?
- **Not measured:** the quality of the written review, and how well PeerSight would do on real submissions. A balanced sample of 40 papers does not estimate accuracy on future submissions.

## Results

No accuracy figure is published for PeerSight. The pipeline runs, the scripts are tested, and the workflow is in place. A result will be published only with its source and year, and only after the data license is confirmed.

## Providers

Reviews use free tiers only. The primary provider is Groq (`openai/gpt-oss-120b`). When it is rate-limited, the runner tries the next provider whose key is set: OpenRouter, NVIDIA, Cohere, then Google Gemini. A result records which provider produced it. Results from different providers are different models and must not be pooled without saying so.

Free tiers may use prompts to improve products. Check each provider's terms before you send papers.

## License gate

The PeerRead repository states no license, and its README says some data is withheld for licensing reasons. The runner refuses to send any paper to a provider until `data_license.third_party_llm_permitted` is set to `true` in `evaluation/config.json` with a recorded reason. You can check the gate with `python evaluation/run_eval.py --check-gate`.

## Running it

```bash
python -m unittest discover -s evaluation -p "test_*.py" -v   # no API calls
python evaluation/run_eval.py --dry-run                        # lists the papers, no API calls
GROQ_API_KEY=... python evaluation/run_eval.py --max-papers 10 # needs the gate open
python evaluation/score.py                                     # writes evaluation/results/ (not committed)
```

The GitHub Actions workflow `Evaluation` runs the same steps on a manual trigger. Provider keys are read from repository secrets.

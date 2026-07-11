---
sidebar_position: 3
---

# Quickstart

1. Start Ollama and pull a model:

   ```bash
   ollama pull llama3:latest
   ```

2. Create a `.env` file. PeerSight looks for it in this order: the path in `PEERSIGHT_ENV`, the current directory, `~/.config/peersight/.env`, then the source checkout.

   ```bash
   OLLAMA_MODEL="llama3:latest"
   OLLAMA_API_URL="http://localhost:11434/api/generate"
   OLLAMA_TIMEOUT=120
   ```

3. Review a paper. Input can be `.txt` or `.pdf`:

   ```bash
   peersight path/to/paper.txt
   ```

4. Save the review to a file:

   ```bash
   peersight path/to/paper.pdf -o review.md
   peersight path/to/paper.txt --json -o review.json
   ```

Add `-v` to see progress, or `-vv` for debug output.

To use a cloud provider instead (this sends the paper to that provider):

```bash
export ANTHROPIC_API_KEY="..."        # keep keys out of files you commit
peersight paper.txt --provider anthropic --model "<model-name>"
```

## Optional extras

```bash
pip install "peersight[docx]"   # DOCX input
pip install "peersight[ocr]"    # OCR for scanned PDFs (also install the Tesseract program)
```

LaTeX (`.tex`) input needs no extra package.

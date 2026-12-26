---
sidebar_position: 8
---

# Revision workflow

PeerSight v0.8 supports a revision cycle: review, plan the changes, re-review, and draft the response letter. It also reviews a folder of papers in one run.

## 1. Review and save a plan

```bash
peersight paper.txt --plan-out plan.json
```

The plan has one item per weakness, numbered W1, W2, and so on. Each item has a `status` (`open` by default) and an empty `response`. Edit the file by hand. Valid statuses are `open`, `addressed`, `partly addressed`, `not addressed`, and `rebutted`.

## 2. Re-review the revised paper

```bash
peersight revised.txt --previous-plan plan.json
```

The earlier comments are added to the prompt as quoted data, not as instructions. The output has a "Re-review" section that shows the previous and new recommendation. It does not judge whether each point is resolved. Read the new Weaknesses section for that.

## 3. Draft the response letter

```bash
peersight letter plan.json -o response.md --title "My paper"
```

The letter quotes each comment. If you wrote a `response` in the plan, it is used. Otherwise a placeholder asks you to describe the change or explain the rebuttal. The tool never writes a change for you. Check every response against the revised paper.

## 4. Review a folder of papers

```bash
peersight batch ./papers --out-dir ./reviews
```

Each supported file (`.txt`, `.pdf`, `.docx`, `.tex`, `.latex`) in the folder is reviewed in name order. Subfolders are skipped. A failed paper is recorded and the batch continues. `summary.csv` lists each file, its status, its recommendation, and any error.

With a paid provider, every paper is a separate billed request. Check the cost before a large batch.

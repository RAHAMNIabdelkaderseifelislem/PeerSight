---
sidebar_position: 9
title: Web app (GUI)
---

# Web app (GUI)

PeerSight has a local web app. Start it with `peersight web`, then open the address it prints (by default `http://127.0.0.1:8765/`). It runs on your computer. Nothing is sent anywhere unless you choose a cloud provider.

The app has four main screens: **New review**, **Running**, **Results** (with Summary, Verification, Checks and Revision tabs), and **Reviews** (the list of this session's reviews).

## Start a review

1. Run `peersight web`, then open the address.
2. Choose **Upload a file** (`.txt`, `.pdf`, `.docx`, `.tex`, `.latex`, up to 10 MB) or **Paste text**.
3. Optionally paste a venue profile (see [Venues](./venues)).
4. Choose a provider. `ollama` is local. `openai` and `anthropic` are cloud services, and the page warns you before you send a paper to one.
5. Choose how many reviewers (1 to 4). With more than one, extra reviewers each take a different focus.
6. Tick any extra checks you want: reference structure, in-text citations against the reference list, and novelty claims.
7. Select **Start review**.

![New review form](/img/gui/01-new-review.png)

*Figure 1. The New review screen. The file upload, venue profile, provider, reviewers and extra checks are all on one page.*

## Running

While the review runs, the app shows the status and elapsed time. It refreshes every 1.5 seconds. The pipeline does not report step-by-step progress, so the app does not show step names. A review with a local model can take several minutes.

![A review in progress](/img/gui/02-running.png)

*Figure 2. A review in progress. The page updates when the review finishes.*

## Results

When a review finishes, the Results screen opens on the **Summary** tab. It shows the recommendation and the review's sections. If the model's output did not match the expected sections, the app shows the cleaned text as it is.

![Results: summary](/img/gui/03-results-summary.png)

*Figure 3. The Summary tab. Review text is shown as plain text, never as HTML.*

### Verification

The **Verification** tab lists every quote the review takes from the paper and whether the quote appears in the paper. It also lists any paragraph marker the review cites that does not exist in the paper. These checks are made by code, not by a model (see [Architecture](./architecture)).

![Verification tab](/img/gui/04-verification.png)

*Figure 4. The Verification tab. A quote marked "Not found" is a claim that needs checking.*

### Checks

The **Checks** tab shows the extra checks you asked for: the venue format check, reference structure, citations, novelty claims, and the reviewer panel. It shows results as structured data.

![Checks tab](/img/gui/05-checks.png)

*Figure 5. The Checks tab. Results appear only for the checks you turned on.*

### Revision

The **Revision** tab turns each weakness into a numbered item (W1, W2, ...). For each item you choose a status (open, addressed, partly addressed, not addressed, or rebutted) and write your response. **Save plan** keeps your edits for this session. **Build response letter** creates a Markdown draft that quotes each comment with your response.

PeerSight does not decide whether a weakness has been fixed. Where you have not written a response, the letter keeps a placeholder, and it never states a change you did not record.

![Revision tab with a response letter](/img/gui/06-revision.png)

*Figure 6. The Revision tab. W2 and W3 still have placeholders in the letter, because no response has been written for them yet.*

## Reviews (history)

The **Reviews** screen lists the reviews started in this session, newest first. Select a row to open it. **Export JSON** on a review downloads its full result.

![Reviews list](/img/gui/07-history.png)

*Figure 7. The Reviews list.*

## About the screenshots

The screenshots were taken from the running app with a fixed sample review, so they show the layout and not the output of a real model. The paper in them is invented for the screenshots.

## What it stores

- Reviews, results, and revision plans are kept **in memory** for the current session. They are lost when the app stops.
- The app keeps at most 50 reviews. When there are more, the oldest finished review is dropped.
- An uploaded paper is written to a temporary folder for the duration of the review and then deleted.
- Nothing else is written to disk by the web app. Use **Export JSON** to keep a result.

## Security

- The app listens on `127.0.0.1` only. Requests with a non-local `Host` header are refused.
- Requests from other websites are refused, so a page you visit cannot start a review in your browser.
- Changes are sent as JSON. A plain HTML form on another site cannot send them.
- Review text is shown with `textContent`, so model output cannot run as HTML or script.
- The app sends a Content Security Policy that allows only its own scripts and styles.

Do not expose the app to a network. It has no accounts and no login. Anyone who can reach it can start reviews with your provider keys. Run it in Docker with the port bound to `127.0.0.1` on the host (see [Docker](./docker)).

## API

The page talks to a small JSON API. It is documented here for people who script against the app. It is not part of the [stable Python API](./api).

| Method and path | What it does |
| --- | --- |
| `GET /api/status` | Version, providers, and limits |
| `GET /api/reviews` | Reviews in this session |
| `POST /api/reviews` | Start a review (returns `202` and an `id`) |
| `GET /api/reviews/{id}` | Status, and the result when done |
| `PUT /api/reviews/{id}/plan` | Save revision statuses and responses |
| `GET /api/reviews/{id}/letter` | Response-letter draft (Markdown) |
| `GET /api/reviews/{id}/export` | Full result as a JSON download |

## Limits

- Single user, single machine. There are no accounts, no login, and no shared history.
- No progress steps. The app shows elapsed time only.
- Reviews are not saved. Export what you need.
- Uploads are limited to 10 MB. Scanned PDFs are not read (see [Architecture](./architecture)).
- The app does not change your paper. It does not judge whether a weakness is fixed.

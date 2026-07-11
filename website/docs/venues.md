---
sidebar_position: 5
---

# Venues

PeerSight can take a venue profile and add that venue's stated requirements to the review.

## Using a profile

Write a plain text file with one `Key: value` per line:

```text
Name: Example Conf 2026
Page limit: 8
Anonymous: yes
Citation style: ACM
Required sections: Introduction; Related Work; Ethics Statement
Notes: Appendices do not count toward the limit.
```

Then run:

```bash
peersight paper.txt --venue-file venue.txt
```

| Key | Required | Notes |
| --- | --- | --- |
| `Name` | yes | Venue name shown to the reviewer |
| `Page limit` | no | Whole number, positive |
| `Anonymous` | no | `yes` or `no` (double-blind review) |
| `Citation style` | no | Free text |
| `Required sections` | no | Separated by `;` |
| `Notes` | no | Free text |

Unknown keys are ignored with a warning.

## Format checks

The review output includes a "Venue Format Checks" section with one line per check:

- **page limit**: checked for PDFs. For plain text and DOCX the page count is unknown, so the check is reported as unknown.
- **section: NAME**: pass when a heading with that name exists, ignoring case and numbering.
- **anonymity**: only when `Anonymous: yes`. Fails if emails or author lines are found.
- **citation style**: always unknown in this version.

The score is the share of decided checks (pass or fail) that passed. Unknown checks do not count.

## What it does not do

- PeerSight does **not** look up venues online. You write the profile.
- Formatting beyond the checks above (fonts, margins, figure rules) is not checked.

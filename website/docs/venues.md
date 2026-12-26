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

## What it does not do

- PeerSight does **not** look up venues online. You write the profile.
- The reviewer is told the requirements, but PeerSight does not measure the page count or check formatting. Those checks are not in this version.

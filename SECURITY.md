# Security policy

## Supported versions

Security fixes go to the latest 1.x release. Older versions are not patched.

| Version | Supported |
| ------- | --------- |
| 1.1.x   | Yes       |
| 1.0.x   | Upgrade to 1.1.x |
| < 1.0   | No        |

## Reporting a vulnerability

Please do not open a public issue for a security problem.

Report it privately through GitHub: go to the repository's **Security** tab and choose **Report a vulnerability**. This opens a private advisory that only the maintainer can see.

Please include:

- the version (`peersight --version`) and how you installed it (source, Docker);
- the steps to reproduce, with a sample input if you can share one;
- the impact you expect.

You can expect an acknowledgement within a few days. Fixes are released as a new version with a changelog entry that credits the reporter, unless you ask not to be credited.

## Scope

In scope: the PeerSight code, the command-line tool, the local web app (`peersight web`), the Docker image, and the documentation's security claims.

Out of scope: the language model providers themselves, and the behaviour of a model when given a malicious paper (report prompt-injection cases that bypass the boundaries described in the docs, which are in scope).

For the design of the local web app's protections, see the [Security page](https://peersight-docs.vercel.app/security) and the [Web app page](https://peersight-docs.vercel.app/gui).

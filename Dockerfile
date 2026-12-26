# PeerSight container image (v1.1).
#
# Build:   docker build -t peersight:1.1.0 .
# CLI:     docker run --rm -v "$PWD/papers:/papers" peersight:1.1.0 paper.txt --json
# Web app: docker run --rm -p 127.0.0.1:8765:8765 peersight:1.1.0 web --host 0.0.0.0
#
# The image does not contain a model. Point OLLAMA_API_URL at an Ollama server
# on the host (for example http://host.docker.internal:11434/api/generate), or
# set PEERSIGHT_PROVIDER and the matching API key with -e.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install . && rm -rf /app/src /app/build

# Run as a non-root user. Papers are read from /papers, which the user mounts.
RUN useradd --create-home --uid 10001 peersight
USER peersight
WORKDIR /papers

EXPOSE 8765
HEALTHCHECK NONE
ENTRYPOINT ["peersight"]
CMD ["--help"]

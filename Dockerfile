FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# API-only server: the scripts call public REST APIs (UniProt, AlphaFold DB, KEGG,
# ClinicalTrials.gov, QuickGO, Ensembl) with requests. Jobs run bare `python3`
# from PATH, which resolves to /app/env.
RUN mamba create -y -p /app/env python=3.12 pip && mamba clean -afy
RUN /app/env/bin/pip install --no-cache-dir \
      fastmcp==2.13.1 "mcp<2" pydantic-settings loguru requests==2.32.5

COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX configs/ ./configs/
COPY --chmod=a+rX examples/ ./examples/

RUN mkdir -p /app/jobs /app/results /app/tmp \
    && chmod a+rwx /app/jobs /app/results /app/tmp

ENV HOME=/tmp \
    PYTHONUNBUFFERED=1 \
    PATH=/app/env/bin:$PATH
ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]

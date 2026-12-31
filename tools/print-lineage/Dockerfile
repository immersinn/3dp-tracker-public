FROM python:3.13-slim AS uat

RUN pip install uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY src ./src
COPY tests ./tests
RUN uv sync --locked --group dev --no-editable \
    && .venv/bin/python -c "from lineage.ontology_resources import load_ontology; load_ontology()"

ENV PATH="/app/.venv/bin:${PATH}"

CMD ["pytest", "tests/test_ontology_agent_uat.py", "--no-cov", "-v"]

FROM python:3.13-slim

RUN pip install uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv pip install --system -r pyproject.toml

COPY src ./src
RUN uv pip install --system --no-deps . \
    && python -c "from lineage.ontology_resources import load_ontology; load_ontology()"

RUN useradd -m -u 1000 appuser && chown -R appuser /app
USER appuser

ENV LINEAGE_DB=/data/lineage.db
ENV CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

EXPOSE 8000

CMD ["uvicorn", "lineage.api:app", "--app-dir", "src", "--reload", "--host", "0.0.0.0", "--port", "8000"]

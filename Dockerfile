FROM python:3.13-slim
LABEL description="Sales Analyser CLI"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY pyproject.toml .
COPY sales_analyser/ sales_analyser/
COPY tests/ tests/
COPY acceptance/inputs/ acceptance/inputs/

CMD ["python", "-m", "sales_analyser", "--help"]

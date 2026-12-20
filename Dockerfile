FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 JOBSHIELD_LOCAL=0
WORKDIR /app
COPY packages.txt requirements.txt ./
RUN apt-get update && xargs -a packages.txt apt-get install -y --no-install-recommends \
    && apt-get clean && rm -rf /var/lib/apt/lists/* \
    && python -m pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 jobshield
COPY --chown=jobshield:jobshield . .
USER jobshield
EXPOSE 8501
CMD ["python","-m","streamlit","run","app.py","--server.address=0.0.0.0","--server.headless=true"]

# Gatehouse services. One image, one command — the API.
# The directory data is a JSON file the API reads on
# start, seeded from data/seed.json.
FROM python:3.13-slim
WORKDIR /app
COPY services/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY gatehouse/ ./gatehouse/
COPY data/ ./data/
ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "uvicorn", "gatehouse.api:app", "--host", "0.0.0.0", "--port", "8000"]

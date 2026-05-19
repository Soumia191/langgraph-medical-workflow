FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONPATH=/app
ENV API_URL=http://backend:8000

EXPOSE 8000 8501

CMD ["uvicorn", "backend.app.api:app", "--host", "0.0.0.0", "--port", "8000"]

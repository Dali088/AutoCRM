# Image commune aux deux services Python :
#   docker build --build-arg SERVICE=analytics-service -t autocrm/analytics-service services/python
FROM python:3.12-slim
ARG SERVICE
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --retries 10 --timeout 60 -r requirements.txt
COPY common.py ${SERVICE}/ ./
RUN useradd --no-create-home --uid 10001 app
USER 10001
EXPOSE 8080
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]

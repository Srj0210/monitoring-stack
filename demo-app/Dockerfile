FROM python:3.11-slim
RUN pip install --no-cache-dir prometheus-client
WORKDIR /app
COPY app.py .
EXPOSE 8000
CMD ["python", "app.py"]

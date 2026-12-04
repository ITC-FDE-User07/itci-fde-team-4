FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY routers ./routers
COPY vastra_api ./vastra_api
COPY router_app.py .

EXPOSE 8200 8300

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8200"]

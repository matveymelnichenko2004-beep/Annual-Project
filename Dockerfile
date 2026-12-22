FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /app

RUN useradd --create-home --uid 10001 service

COPY requirements.txt .
# выполняется при сборке образа
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ app/

USER service

EXPOSE 8000
# выполняется при запуске контейнера
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

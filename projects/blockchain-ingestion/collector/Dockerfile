FROM python:3.12-slim-trixie

WORKDIR /app

RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*
COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir --upgrade pip==26.3.1 && pip install --no-cache-dir -r requirements.txt -c constraints.txt

COPY . .

RUN mkdir -p /app/state

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

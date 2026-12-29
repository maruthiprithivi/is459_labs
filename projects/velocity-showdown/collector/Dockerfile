FROM python:3.12-slim-trixie
WORKDIR /app
COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir --upgrade pip==26.3.1 && pip install --no-cache-dir -r requirements.txt -c constraints.txt
COPY main.py verify.py ./
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

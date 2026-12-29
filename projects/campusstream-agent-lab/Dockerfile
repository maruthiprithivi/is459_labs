FROM python:3.12-slim-trixie@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
WORKDIR /app
COPY app.py download_model.py verify.py ./
COPY web ./web
EXPOSE 8090
CMD ["python", "app.py"]

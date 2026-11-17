# IS459 lab image: the one container students download in Week 1 and reuse
# for every lab. Multi-arch (amd64 + arm64) so it runs on Intel, AMD and
# Apple Silicon laptops. Built and published by .github/workflows/image.yml.
FROM python:3.12-slim

LABEL org.opencontainers.image.title="IS459 Big Data Architecture lab" \
      org.opencontainers.image.description="Python, Jupyter, DuckDB, Polars, Scrapy, PySpark and the IS459 simulators" \
      org.opencontainers.image.source="https://github.com/maruthiprithivi/is459_labs"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/workspace \
    SIM_URL=http://sim:8000 \
    MONGO_URL=mongodb://mongo:27017 \
    SPARK_LOCAL_IP=127.0.0.1 \
    PYSPARK_PYTHON=python

# Linux tools for the Week 2 Linux essentials, and a Java runtime for Spark (Week 5).
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl less nano tree jq procps tini openjdk-17-jre-headless \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt && rm /tmp/requirements.txt

WORKDIR /workspace
EXPOSE 8888 8000 4040
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root", "--IdentityProvider.token=", "--ServerApp.root_dir=/workspace"]

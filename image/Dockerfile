# IS459 lab image: the one container students download in Week 1 and reuse
# for every lab. Multi-arch (amd64 + arm64) so it runs on Intel, AMD and
# Apple Silicon laptops. Built and published by .github/workflows/image.yml.
#
# The Debian release is part of the tag on purpose. Plain "3.12-slim" moves to each new Debian
# release, and a Java package that the old release had can be missing from the new one.
FROM python:3.12-slim-trixie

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

# Debian's latest security fixes, Linux tools for the Week 2 Linux essentials, and a Java
# runtime for Spark (Week 5).
RUN apt-get update \
 && apt-get upgrade -y \
 && apt-get install -y --no-install-recommends curl less nano tree jq procps tini openjdk-21-jre-headless \
 && rm -rf /var/lib/apt/lists/*

# requirements.txt lists what the labs use; constraints.txt pins everything those packages need.
# slim_spark.py then removes the parts of Spark that no lab uses and patches the rest.
COPY requirements.txt constraints.txt slim_spark.py spark-jars.txt /tmp/build/
RUN pip install --upgrade pip==26.3.1 \
 && pip install -r /tmp/build/requirements.txt -c /tmp/build/constraints.txt \
 && python /tmp/build/slim_spark.py \
 && rm -r /tmp/build

WORKDIR /workspace
EXPOSE 8888 8000 4040
ENTRYPOINT ["/usr/bin/tini", "--"]
# Jupyter has no password, so it must answer only to your own browser: the compose file publishes the
# port on 127.0.0.1, and allow_remote_access=False refuses any address other than localhost. Without
# it, a hostile web page open in the same browser could reach Jupyter (DNS rebinding).
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root", "--IdentityProvider.token=", "--ServerApp.allow_remote_access=False", "--ServerApp.root_dir=/workspace"]

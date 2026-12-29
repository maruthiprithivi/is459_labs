# Apache Kafka 4.4.0, the newest release, on patched Java and Alpine Linux.
#
# The official image dates from October 2026. Since then Java (CVE-2026-114938, "Java4Shell") and the
# Brotli library (CVE-2026-111497, "Node2Shell") got critical security fixes. So we take Kafka from
# the official image and put it on today's Java image. When a newer apache/kafka image contains the
# fixes, use that image directly. tools/scan_images.py tells you.
#
# The weekly labs use this image too (Week 7's optional real broker, ../../../docker-compose.yml).
FROM apache/kafka:4.4.0 AS official

FROM eclipse-temurin:25-jre-alpine
RUN apk upgrade --no-cache \
 && apk add --no-cache bash procps-ng gcompat \
 && adduser -h /home/appuser -D -s /bin/bash appuser \
 && mkdir -p /usr/logs /mnt/shared/config /var/lib/kafka/data \
 && chown -R appuser:root /usr/logs /mnt/shared/config /var/lib/kafka
COPY --from=official --chown=appuser:appuser /opt/kafka /opt/kafka
COPY --from=official --chown=appuser:root /etc/kafka /etc/kafka

# Two compression libraries with newer fixes. The .jsa files only speed up the exact Java they were made with.
RUN sed -i '/SharedArchiveFile/d' /etc/kafka/docker/launch \
 && cd /opt/kafka/libs && rm lz4-java-*.jar snappy-java-*.jar ../*.jsa \
 && wget -q https://repo1.maven.org/maven2/at/yawk/lz4/lz4-java/1.11.4/lz4-java-1.11.4.jar \
 && wget -q https://repo1.maven.org/maven2/org/xerial/snappy/snappy-java/1.1.10.13/snappy-java-1.1.10.13.jar \
 && echo "58c8e0b813960d2a248e050c353baea73139b48a2ffc55382d42c69707e17325  lz4-java-1.11.4.jar" | sha256sum -c - \
 && echo "4294712aff08eabe2c077a89c6c5b61421ab42f8a5ab367b7cc0ef27aa0c84e1  snappy-java-1.1.10.13.jar" | sha256sum -c -

USER appuser
EXPOSE 9092
CMD ["/etc/kafka/docker/run"]

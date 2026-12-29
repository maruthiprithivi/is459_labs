"""Make the Spark that pip installs smaller and safer. The Dockerfile runs this once.

1. Delete the parts of Spark that a laptop in local mode never uses: Hive, Kubernetes, YARN,
   Spark Connect and the Scala shell. The download gets about 130 MB smaller, and the known
   vulnerabilities in those parts are gone.
2. Replace the libraries in spark-jars.txt with a newer patch release that has a security fix.

After changing the pyspark version, the build stops here if something no longer matches. Then empty
spark-jars.txt, fix UNUSED, run tools/scan_images.py, and list only what that still reports.
"""
import hashlib
import shutil
import sys
import urllib.request
from pathlib import Path

import pyspark

MAVEN = "https://repo1.maven.org/maven2/"
JARS = Path(pyspark.__file__).parent / "jars"
UNUSED = """
    spark-hive_* spark-hive-thriftserver_* hive-beeline-* hive-cli-* hive-common-* hive-exec-* hive-jdbc-*
    hive-metastore-* hive-serde-* hive-service-rpc-* hive-shims-* derby*-* datanucleus-* javax.jdo-* jdo-api-*
    libthrift-* spark-kubernetes_* kubernetes-* vertx-* jackson-dataformat-yaml-* spark-yarn_* spark-connect_*
    spark-repl_* jline-* netty-transport-native-kqueue-* netty-*-osx-* netty-*-windows-* netty-*-riscv64.jar
""".split()


def main():
    size = sum(f.stat().st_size for f in JARS.rglob("*.jar"))
    shutil.rmtree(JARS / "connect-repl")
    for pattern in UNUSED:
        found = list(JARS.glob(pattern))
        if not found:
            sys.exit(f"No {pattern} in this version of Spark. Remove it from UNUSED in slim_spark.py.")
        for jar in found:
            jar.unlink()

    for line in (Path(__file__).parent / "spark-jars.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        old, new, sha256 = line.split()
        if not (JARS / old).exists():
            sys.exit(f"No {old} in this version of Spark. Remove it from spark-jars.txt.")
        try:
            data = urllib.request.urlopen(MAVEN + new, timeout=60).read()
        except OSError as e:                         # a student building at home: an older library still works
            print(f"WARNING: could not download {new} ({e}). Keeping Spark's own {old}.")
            continue
        if hashlib.sha256(data).hexdigest() != sha256:
            sys.exit(f"{new}: the file is not the one we checked (SHA-256 differs).")
        (JARS / old).unlink()
        (JARS / new.rsplit("/", 1)[1]).write_bytes(data)

    now = sum(f.stat().st_size for f in JARS.rglob("*.jar"))
    print(f"Spark's libraries: {size / 1e6:.0f} MB -> {now / 1e6:.0f} MB")


if __name__ == "__main__":
    main()

# Propósito : imagen para probar en local los notebooks de Fabric y las transformaciones de
#             Databricks, con las versiones del Runtime 2.0 de Fabric.
# Entradas  : herramientas/spark/requirements.txt, del contexto de construcción (la raíz del repo).
# Salidas   : la imagen con Python 3.13, Java 21, Spark 4.1 y Delta 4.2; los .jar de Delta quedan
#             descargados dentro.
# Ejecución : docker build -f herramientas/spark/Dockerfile -t vitrina-spark .
#             docker run --rm -v "<raíz del repo>:/repo" vitrina-spark
FROM python:3.13.18-slim-trixie

RUN apt-get update \
    && apt-get install --yes --no-install-recommends openjdk-21-jre-headless \
    && rm -rf /var/lib/apt/lists/*

COPY herramientas/spark/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --requirement /tmp/requirements.txt

RUN python -c "from delta import configure_spark_with_delta_pip; \
from pyspark.sql import SparkSession; \
configure_spark_with_delta_pip(SparkSession.builder.master('local[1]')).getOrCreate().stop()"

WORKDIR /repo
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "pruebas/spark"]

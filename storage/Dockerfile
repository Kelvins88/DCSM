FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN groupadd -g 10001 appuser && useradd -u 10001 -g 10001 -r -s /usr/sbin/nologin appuser
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY storage_server.py storage_pb2.py storage_pb2_grpc.py ./
USER 10001
CMD ["python3", "storage_server.py"]

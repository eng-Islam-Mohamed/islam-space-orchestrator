FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 ISLAM_ORCHESTRATOR_HOME=/data
WORKDIR /app
COPY pyproject.toml README.md ./
COPY islam_space_orchestrator ./islam_space_orchestrator
RUN pip install --no-cache-dir . && useradd -m -u 10001 operator && mkdir /data && chown operator /data
USER operator
EXPOSE 9000
CMD ["python","-m","uvicorn","islam_space_orchestrator.container:factory","--factory","--host","0.0.0.0","--port","9000","--no-proxy-headers"]

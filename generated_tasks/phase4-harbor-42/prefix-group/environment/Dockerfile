FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git less && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY click-baseline.tar /tmp/click-baseline.tar
RUN test "$(git get-tar-commit-id < /tmp/click-baseline.tar)" = cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && tar -xf /tmp/click-baseline.tar --strip-components=1 -C /app \
    && rm /tmp/click-baseline.tar \
    && python -m pip install --no-cache-dir 'pytest==9.2.0' 'flit_core>=3.11,<4' \
    && python -m pip install --no-cache-dir --no-build-isolation -e .
ENV PYTHONPATH=/app/src

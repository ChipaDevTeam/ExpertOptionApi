FROM python:3.12-slim

WORKDIR /workspace
COPY . .
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir ".[test]"

# This image is for offline test execution only; it does not connect to a broker.
CMD ["python", "-m", "pytest", "-q"]

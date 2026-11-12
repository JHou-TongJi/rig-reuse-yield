# Reproducible environment for rig-reuse-yield.
#   docker build -t rig-reuse-yield .
#   docker run --rm rig-reuse-yield                  # lacing analysis
#   docker run --rm rig-reuse-yield pytest -q        # test suite
FROM python:3.11-slim
WORKDIR /opt/rig-reuse-yield
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python -m pytest tests -q && python -m rigreuse
CMD ["python", "-m", "rigreuse"]

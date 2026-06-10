FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml .
COPY src/ src/
COPY data/raw/ data/raw/
COPY notebooks/ notebooks/

RUN pip install --no-cache-dir -e .

# Pre-generate synthetic data
RUN python data/raw/gen_tourism_data.py

CMD ["python", "-c", "\
import subprocess, sys;\
subprocess.run([sys.executable, 'notebooks/bronze/01_ingest_raw.py'], check=True);\
subprocess.run([sys.executable, 'notebooks/silver/02_clean_conform.py'], check=True);\
subprocess.run([sys.executable, 'notebooks/gold/03_star_schema.py'], check=True);\
print('Pipeline complete — Gold tables written to data/gold/');\
"]

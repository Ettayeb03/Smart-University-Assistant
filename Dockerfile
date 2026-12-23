FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PIP_RETRIES=10

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-fra \
    tesseract-ocr-eng \
    tesseract-ocr-ara \
    tesseract-ocr-osd \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Installer PyTorch en version CPU uniquement
RUN pip install --no-cache-dir --timeout 120 --retries 10 \
    --index-url https://download.pytorch.org/whl/cpu torch \
    && python -c "import torch; print('PyTorch CPU:', torch.__version__); open('/tmp/torch-constraint.txt','w').write('torch==' + torch.__version__ + '\n')" \
    && pip install --no-cache-dir --timeout 120 --retries 10 \
    --constraint /tmp/torch-constraint.txt \
    -r requirements.txt \
    && rm -f /tmp/torch-constraint.txt

COPY backend/ ./backend/
COPY models/tessdata/ ./models/tessdata/
COPY init_db.py .
COPY .streamlit/config.toml ./.streamlit/config.toml

RUN mkdir -p /app/storage/documents /app/storage/rag/chroma

EXPOSE 8000

CMD ["sh", "-c", "python init_db.py && python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"]
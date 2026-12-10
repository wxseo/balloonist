# Drawing OCR Open-Core - Python 3.11 slim image (100% offline capable)
FROM python:3.11-slim

ARG APT_MIRROR=""
ARG PIP_INDEX_URL=""

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DEPLOYMENT_EDITION=oss
ENV DEFAULT_OCR_PROVIDER=rapidocr

WORKDIR /app

# Optional Debian mirror override (defaults to official Debian repos for international builds)
RUN if [ -n "$APT_MIRROR" ]; then \
      sed -i "s|http://deb.debian.org/debian|${APT_MIRROR}|g" /etc/apt/sources.list.d/debian.sources; \
    fi

# Install lightweight system libraries for opencv-python-headless, PyMuPDF, and Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

ARG PIP_DEFAULT_TIMEOUT=120
RUN if [ -n "$PIP_INDEX_URL" ]; then \
      pip install --no-cache-dir -i "$PIP_INDEX_URL" -r requirements.txt; \
    else \
      pip install --no-cache-dir -r requirements.txt; \
    fi

# rapidocr-onnxruntime pulls GUI opencv-python which overwrites headless cv2 (requiring libGL/libxcb).
# Remove GUI opencv-python and restore pure headless cv2 for a lean, X11-free container.
RUN pip uninstall -y opencv-python && \
    if [ -n "$PIP_INDEX_URL" ]; then \
      pip install --no-cache-dir --force-reinstall --no-deps -i "$PIP_INDEX_URL" "opencv-python-headless>=4.9.0"; \
    else \
      pip install --no-cache-dir --force-reinstall --no-deps "opencv-python-headless>=4.9.0"; \
    fi

COPY . .

RUN test -f assets/sample.jpg && \
    test -f "docs/templates/图纸名称_标准版_YYYYMMDD.xlsx" && \
    test -f "docs/templates/图纸名称_尺寸报告_YYYYMMDD.xlsx"

RUN mkdir -p data/uploads data/outputs data/ocr-cache

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/api/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

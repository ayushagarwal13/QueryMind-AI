# Python runtime
FROM python:3.12-slim

# Runtime environment
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HOME=/opt/huggingface \
    TOKENIZERS_PARALLELISM=false \
    OMP_NUM_THREADS=2 \
    MKL_NUM_THREADS=2 \
    PORT=8000

# Application directory
WORKDIR /app

# Linux system dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        libgomp1 \
        libstdc++6 \
        libatomic1 \
    && rm -rf /var/lib/apt/lists/*

# Copy production requirements
COPY requirements.txt .

# Install CPU-only PyTorch separately
RUN python -m pip install \
    --index-url https://download.pytorch.org/whl/cpu \
    "torch==2.15.0+cpu"

# Install remaining dependencies using PyPI
RUN sed \
    -e '/^--extra-index-url/d' \
    -e '/^torch==/d' \
    requirements.txt > /tmp/requirements-runtime.txt \
    && python -m pip install \
        --index-url https://pypi.org/simple \
        -r /tmp/requirements-runtime.txt \
    && python -m pip check \
    && rm /tmp/requirements-runtime.txt

# Verify CPU-only PyTorch
RUN python -c "import torch; assert torch.version.cuda is None; print('CPU-only PyTorch verified:', torch.__version__)"

# Create non-root application user
RUN groupadd --system querymind && \
    useradd --system \
        --create-home \
        --gid querymind \
        querymind && \
    mkdir -p /opt/huggingface && \
    chown -R querymind:querymind /app /opt/huggingface

# Run as non-root user
USER querymind

# Pre-download the embedding model
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2', device='cpu')"

# Copy application source code
COPY --chown=querymind:querymind app ./app

# Default application port
EXPOSE 8000

# Start FastAPI using Railway-compatible dynamic port
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
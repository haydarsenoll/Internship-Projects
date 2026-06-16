FROM python:3.10-slim


RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app


ENV PIP_DEFAULT_TIMEOUT=1000


RUN until pip install --no-cache-dir \
    torch==2.2.2+cpu torchvision==0.17.2+cpu \
    --index-url https://download.pytorch.org/whl/cpu; \
    do echo "PyTorch yüklemesi başarısız, tekrar deneniyor..."; sleep 5; done


COPY requirements.txt .


RUN until pip install --no-cache-dir -r requirements.txt; \
    do echo "Bağımlılıklar yüklenemedi, 5 saniye içinde tekrar denenecek..."; sleep 5; done


COPY app.py redness_service.py best_redness.pt .


ENV PORT=5002 \
    DEBUG=false \
    MODEL_PATH=best_redness.pt \
    KMP_DUPLICATE_LIB_OK=TRUE

EXPOSE 5002


CMD ["python", "app.py"]
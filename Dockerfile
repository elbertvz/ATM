# Usar una imagen base de Python oficial y ligera
FROM python:3.12-slim

# Evitar que Python genere archivos .pyc y permitir logs en tiempo real
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# Ensure src/ package is importable regardless of working directory
ENV PYTHONPATH=/app

# Instalar dependencias del sistema necesarias
# - ffmpeg: esencial para procesamiento de audio/video
# - libpq-dev, gcc: para dependencias de python si fueran necesarias
# - curl: para validaciones de red
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    gcc \
    python3-dev \
    curl \
    pandoc \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Establecer el directorio de trabajo
WORKDIR /app

# Copiar solo el archivo de requerimientos primero para aprovechar la caché de Docker
COPY requirements.txt .

# Instalar dependencias de Python
# Nota: Instalamos torch primero para asegurar compatibilidad si es necesario
RUN pip install --no-cache-dir "pip==25.0.1" && \
    pip install --no-cache-dir "setuptools==69.5.1" wheel && \
    pip install --no-cache-dir torch==2.5.1+cpu torchaudio==2.5.1+cpu \
        --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir --no-build-isolation -r requirements.txt

# Copiar el resto del código de la aplicación
COPY . .

# Crear directorios necesarios para persistencia y permisos
RUN mkdir -p uploads instance && chmod -R 777 uploads instance

# Exponer el puerto que usa Flask
EXPOSE 5000

# Comando para ejecutar la aplicación
# Usamos gunicorn para producción si estuviera en requirements,
# pero por ahora usamos el arranque directo de app.py como solicitaste
CMD ["python", "app.py"]
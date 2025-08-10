# Dockerfile para Servidor MCP PostgreSQL
# =====================================

# Usar imagen base oficial de Python
FROM python:3.11-slim

# Información del mantenedor
LABEL maintainer="MCP PostgreSQL Server Team"
LABEL description="Servidor MCP PostgreSQL con capacidades de visualización"
LABEL version="1.0.0"

# Variables de entorno
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DEBIAN_FRONTEND=noninteractive

# Crear usuario no-root para seguridad
RUN groupadd -r mcp && useradd -r -g mcp mcp

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    # Dependencias básicas
    gcc \
    g++ \
    libc6-dev \
    libpq-dev \
    # Dependencias para matplotlib
    libfreetype6-dev \
    libpng-dev \
    libjpeg-dev \
    # Herramientas de sistema
    curl \
    wget \
    # Cliente PostgreSQL
    postgresql-client \
    # Herramientas de monitoreo
    htop \
    procps \
    # Limpieza
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Crear directorios de trabajo
WORKDIR /app

# Crear directorios necesarios
RUN mkdir -p /app/logs /app/config /app/src /app/tests /app/docs \
    && chown -R mcp:mcp /app

# Copiar archivos de dependencias
COPY requirements.txt .

# Instalar dependencias de Python
RUN pip install --upgrade pip \
    && pip install -r requirements.txt \
    && pip cache purge

# Copiar código fuente
COPY src/ ./src/
COPY tests/ ./tests/
COPY config/ ./config/
COPY docs/ ./docs/
COPY *.py ./
COPY *.ini ./
COPY *.md ./

# Copiar scripts de entrada
COPY docker/entrypoint.sh /entrypoint.sh
COPY docker/healthcheck.sh /healthcheck.sh

# Hacer ejecutables los scripts
RUN chmod +x /entrypoint.sh /healthcheck.sh

# Cambiar propietario de archivos
RUN chown -R mcp:mcp /app

# Configurar matplotlib para modo headless
ENV MPLBACKEND=Agg

# Configurar zona horaria
ENV TZ=UTC
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# Exponer puerto
EXPOSE 8000

# Configurar health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD /healthcheck.sh

# Cambiar a usuario no-root
USER mcp

# Configurar volúmenes
VOLUME ["/app/logs", "/app/config"]

# Punto de entrada
ENTRYPOINT ["/entrypoint.sh"]

# Comando por defecto
CMD ["python", "src/mcp_server.py"]
# Guía de Despliegue - Servidor MCP PostgreSQL

## Visión General

Esta guía proporciona instrucciones detalladas para desplegar el Servidor MCP PostgreSQL en diferentes entornos, desde desarrollo local hasta producción empresarial.

## Requisitos del Sistema

### Requisitos Mínimos

- **Sistema Operativo**: Linux (Ubuntu 20.04+), macOS (10.15+), Windows 10+
- **Python**: 3.8 o superior
- **PostgreSQL**: 12.0 o superior
- **RAM**: 2GB mínimo, 4GB recomendado
- **CPU**: 1 core mínimo, 2+ cores recomendado
- **Disco**: 5GB mínimo, 10GB+ recomendado
- **Red**: Acceso a PostgreSQL (puerto 5432)

### Requisitos Recomendados para Producción

- **Sistema Operativo**: Ubuntu 22.04 LTS o CentOS 8+
- **Python**: 3.11+
- **PostgreSQL**: 15.0+
- **RAM**: 8GB+
- **CPU**: 4+ cores
- **Disco**: 50GB+ SSD
- **Red**: Red privada para PostgreSQL

## Instalación Paso a Paso

### 1. Preparación del Entorno

#### Ubuntu/Debian

```bash
# Actualizar sistema
sudo apt update && sudo apt upgrade -y

# Instalar dependencias del sistema
sudo apt install -y python3 python3-pip python3-venv postgresql-client git

# Instalar PostgreSQL (si no está instalado)
sudo apt install -y postgresql postgresql-contrib

# Verificar instalación
python3 --version
psql --version
```

#### CentOS/RHEL

```bash
# Actualizar sistema
sudo yum update -y

# Instalar dependencias
sudo yum install -y python3 python3-pip git postgresql

# Instalar PostgreSQL (si no está instalado)
sudo yum install -y postgresql-server postgresql-contrib
sudo postgresql-setup initdb
sudo systemctl enable postgresql
sudo systemctl start postgresql
```

#### macOS

```bash
# Instalar Homebrew (si no está instalado)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Instalar dependencias
brew install python@3.11 postgresql git

# Iniciar PostgreSQL
brew services start postgresql
```

#### Windows

```powershell
# Instalar Python desde python.org
# Instalar PostgreSQL desde postgresql.org
# Instalar Git desde git-scm.com

# Verificar instalaciones
python --version
psql --version
git --version
```

### 2. Configuración de PostgreSQL

#### Crear Usuario y Base de Datos

```bash
# Conectar como superusuario
sudo -u postgres psql

# En el prompt de PostgreSQL:
CREATE USER mcp_readonly_user WITH PASSWORD 'mcp_secure_password_2024';
CREATE DATABASE mcp_demo_db OWNER postgres;
GRANT CONNECT ON DATABASE mcp_demo_db TO mcp_readonly_user;

# Salir
\q
```

#### Configurar Permisos de Solo Lectura

```bash
# Conectar a la base de datos
psql -U postgres -d mcp_demo_db

# Ejecutar script de configuración
\i config/setup_database.sql

# Verificar permisos
\dp
\q
```

#### Configurar Acceso de Red (Producción)

```bash
# Editar postgresql.conf
sudo nano /etc/postgresql/15/main/postgresql.conf

# Configurar:
listen_addresses = 'localhost'  # O la IP específica
port = 5432
max_connections = 100

# Editar pg_hba.conf
sudo nano /etc/postgresql/15/main/pg_hba.conf

# Agregar línea para el usuario MCP:
host    mcp_demo_db    mcp_readonly_user    127.0.0.1/32    md5

# Reiniciar PostgreSQL
sudo systemctl restart postgresql
```

### 3. Instalación del Servidor MCP

#### Clonar el Repositorio

```bash
# Clonar proyecto
git clone <repository-url> mcp-postgresql-server
cd mcp-postgresql-server

# Verificar estructura
ls -la
```

#### Configurar Entorno Virtual

```bash
# Crear entorno virtual
python3 -m venv venv

# Activar entorno virtual
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Verificar activación
which python  # Debe mostrar la ruta del venv
```

#### Instalar Dependencias

```bash
# Actualizar pip
pip install --upgrade pip

# Instalar dependencias
pip install -r requirements.txt

# Verificar instalación
pip list
```

### 4. Configuración del Servidor

#### Configurar Variables de Entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar configuración
nano .env
```

**Configuración de Desarrollo:**

```bash
# Base de datos
DB_HOST=localhost
DB_PORT=5432
DB_NAME=mcp_demo_db
DB_USER=mcp_readonly_user
DB_PASSWORD=mcp_secure_password_2024

# Servidor MCP
MCP_SERVER_NAME=PostgreSQL-Chart-Server-Dev
MCP_SERVER_PORT=8000

# Configuración de consultas
QUERY_TIMEOUT=30
MAX_ROWS_LIMIT=10000

# Pool de conexiones
DB_POOL_MIN_SIZE=1
DB_POOL_MAX_SIZE=5

# Logging
MCP_LOG_LEVEL=INFO
ENABLE_SQL_VALIDATION=true

# Monitoreo
MONITORING_INTERVAL=60
ENABLE_METRICS=true
```

**Configuración de Producción:**

```bash
# Base de datos
DB_HOST=prod-postgres.internal
DB_PORT=5432
DB_NAME=production_db
DB_USER=mcp_readonly_user
DB_PASSWORD=complex_secure_password_2024

# Servidor MCP
MCP_SERVER_NAME=PostgreSQL-Chart-Server-Prod
MCP_SERVER_PORT=8000

# Configuración de consultas
QUERY_TIMEOUT=60
MAX_ROWS_LIMIT=50000

# Pool de conexiones
DB_POOL_MIN_SIZE=5
DB_POOL_MAX_SIZE=20

# Logging
MCP_LOG_LEVEL=WARNING
ENABLE_SQL_VALIDATION=true

# Monitoreo
MONITORING_INTERVAL=30
ENABLE_METRICS=true
```

#### Ejecutar Setup Automático

```bash
# Ejecutar configuración automática
python setup.py

# Verificar configuración
python tests/validate_system.py
```

### 5. Validación de la Instalación

#### Ejecutar Tests

```bash
# Suite completa de tests
python run_tests.py

# Tests específicos
pytest tests/test_basic_functionality.py -v
pytest tests/test_security.py -v

# Validación del sistema
python tests/validate_system.py
```

#### Verificar Conectividad

```bash
# Test de conexión a BD
python -c "
import asyncio
from src.mcp_server import db_config, Database

async def test():
    try:
        pool = await Database.create_pool(db_config)
        db = Database(pool)
        tables = await db.fetch_all_tables()
        print(f'✅ Conexión exitosa. Tablas encontradas: {len(tables)}')
        await pool.close()
    except Exception as e:
        print(f'❌ Error de conexión: {e}')

asyncio.run(test())
"
```

### 6. Ejecución del Servidor

#### Modo Desarrollo

```bash
# Ejecutar servidor directamente
python src/mcp_server.py

# Con logging detallado
MCP_LOG_LEVEL=DEBUG python src/mcp_server.py

# En background
nohup python src/mcp_server.py > server.log 2>&1 &
```

#### Modo Producción con Systemd

```bash
# Crear archivo de servicio
sudo nano /etc/systemd/system/mcp-postgresql.service
```

```ini
[Unit]
Description=MCP PostgreSQL Server
After=network.target postgresql.service
Requires=postgresql.service

[Service]
Type=simple
User=mcp
Group=mcp
WorkingDirectory=/opt/mcp-postgresql-server
Environment=PATH=/opt/mcp-postgresql-server/venv/bin
ExecStart=/opt/mcp-postgresql-server/venv/bin/python src/mcp_server.py
Restart=always
RestartSec=10

# Logging
StandardOutput=journal
StandardError=journal
SyslogIdentifier=mcp-postgresql

# Security
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/mcp-postgresql-server/logs

[Install]
WantedBy=multi-user.target
```

```bash
# Habilitar y iniciar servicio
sudo systemctl daemon-reload
sudo systemctl enable mcp-postgresql.service
sudo systemctl start mcp-postgresql.service

# Verificar estado
docker-compose -f config/docker-compose.yml ps

# Nota: el endpoint /health está disponible si se exporta ENABLE_HEALTH_CHECK=true
# por ejemplo:
# export ENABLE_HEALTH_CHECK=true

# Ver logs
sudo journalctl -u mcp-postgresql.service -f
```

## Configuración de Proxy Reverso

### Nginx

```bash
# Instalar Nginx
sudo apt install nginx

# Configurar sitio
sudo nano /etc/nginx/sites-available/mcp-postgresql
```

```nginx
server {
    listen 80;
    server_name mcp-postgresql.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Logs
    access_log /var/log/nginx/mcp-postgresql.access.log;
    error_log /var/log/nginx/mcp-postgresql.error.log;
}
```

```bash
# Habilitar sitio
sudo ln -s /etc/nginx/sites-available/mcp-postgresql /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Apache

```bash
# Instalar Apache
sudo apt install apache2

# Habilitar módulos
sudo a2enmod proxy
sudo a2enmod proxy_http
sudo a2enmod headers

# Configurar VirtualHost
sudo nano /etc/apache2/sites-available/mcp-postgresql.conf
```

```apache
<VirtualHost *:80>
    ServerName mcp-postgresql.yourdomain.com
    
    ProxyPreserveHost On
    ProxyPass / http://127.0.0.1:8000/
    ProxyPassReverse / http://127.0.0.1:8000/
    
    # Headers
    ProxyPassReverse / http://127.0.0.1:8000/
    ProxyPassReverseMatch ^/(.*) http://127.0.0.1:8000/$1
    
    # Logs
    CustomLog ${APACHE_LOG_DIR}/mcp-postgresql.access.log combined
    ErrorLog ${APACHE_LOG_DIR}/mcp-postgresql.error.log
</VirtualHost>
```

```bash
# Habilitar sitio
sudo a2ensite mcp-postgresql.conf
sudo systemctl reload apache2
```

## Configuración de SSL/TLS

### Certificado Let's Encrypt

```bash
# Instalar Certbot
sudo apt install certbot python3-certbot-nginx

# Obtener certificado
sudo certbot --nginx -d mcp-postgresql.yourdomain.com

# Verificar renovación automática
sudo certbot renew --dry-run
```

### Certificado Autofirmado (Desarrollo)

```bash
# Generar certificado
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /etc/ssl/private/mcp-postgresql.key \
    -out /etc/ssl/certs/mcp-postgresql.crt

# Configurar Nginx para SSL
sudo nano /etc/nginx/sites-available/mcp-postgresql
```

```nginx
server {
    listen 443 ssl;
    server_name mcp-postgresql.yourdomain.com;

    ssl_certificate /etc/ssl/certs/mcp-postgresql.crt;
    ssl_certificate_key /etc/ssl/private/mcp-postgresql.key;

    # SSL Configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
    ssl_prefer_server_ciphers off;

    location / {
        proxy_pass http://127.0.0.1:8000;
        # ... resto de configuración
    }
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name mcp-postgresql.yourdomain.com;
    return 301 https://$server_name$request_uri;
}
```

## Monitoreo y Logging

### Configuración de Logs

```bash
# Crear directorio de logs
sudo mkdir -p /var/log/mcp-postgresql
sudo chown mcp:mcp /var/log/mcp-postgresql

# Configurar logrotate
sudo nano /etc/logrotate.d/mcp-postgresql
```

```
/var/log/mcp-postgresql/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 mcp mcp
    postrotate
        systemctl reload mcp-postgresql.service
    endscript
}
```

### Monitoreo con Prometheus

```bash
# Instalar Prometheus
wget https://github.com/prometheus/prometheus/releases/download/v2.40.0/prometheus-2.40.0.linux-amd64.tar.gz
tar xvfz prometheus-*.tar.gz
sudo mv prometheus-2.40.0.linux-amd64 /opt/prometheus

# Configurar Prometheus
sudo nano /opt/prometheus/prometheus.yml
```

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'mcp-postgresql'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/monitoring/metrics'
    scrape_interval: 30s
```

## Backup y Recuperación

### Backup de Configuración

```bash
#!/bin/bash
# backup_config.sh

BACKUP_DIR="/backup/mcp-postgresql/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

# Backup de archivos de configuración
cp .env "$BACKUP_DIR/"
cp -r config/ "$BACKUP_DIR/"
cp -r logs/ "$BACKUP_DIR/"

# Backup de base de datos (estructura)
pg_dump -U postgres -s mcp_demo_db > "$BACKUP_DIR/schema.sql"

echo "Backup completado en: $BACKUP_DIR"
```

### Restauración

```bash
#!/bin/bash
# restore_config.sh

BACKUP_DIR="$1"

if [ -z "$BACKUP_DIR" ]; then
    echo "Uso: $0 <directorio_backup>"
    exit 1
fi

# Restaurar configuración
cp "$BACKUP_DIR/.env" .
cp -r "$BACKUP_DIR/config/" .

# Restaurar esquema de BD
psql -U postgres -d mcp_demo_db < "$BACKUP_DIR/schema.sql"

echo "Restauración completada desde: $BACKUP_DIR"
```

## Troubleshooting

### Problemas Comunes

#### Error de Conexión a PostgreSQL

```bash
# Verificar estado de PostgreSQL
sudo systemctl status postgresql

# Verificar conectividad
psql -h localhost -p 5432 -U mcp_readonly_user -d mcp_demo_db

# Verificar logs de PostgreSQL
sudo tail -f /var/log/postgresql/postgresql-15-main.log
```

#### Error de Permisos

```bash
# Verificar permisos del usuario
psql -U postgres -c "\du mcp_readonly_user"

# Verificar permisos de tabla
psql -U postgres -d mcp_demo_db -c "\dp"

# Re-ejecutar script de permisos
psql -U postgres -d mcp_demo_db < config/setup_database.sql
```

#### Error de Dependencias Python

```bash
# Verificar entorno virtual
which python
pip list

# Reinstalar dependencias
pip install --force-reinstall -r requirements.txt

# Verificar versiones
python -c "import asyncpg; print(asyncpg.__version__)"
```

#### Error de Memoria

```bash
# Verificar uso de memoria
free -h
ps aux | grep python

# Ajustar límites en .env
MAX_ROWS_LIMIT=5000
DB_POOL_MAX_SIZE=5
```

### Logs de Diagnóstico

```bash
# Logs del servidor
tail -f logs/mcp_server.log

# Logs de seguridad
tail -f logs/security.log

# Logs del sistema
sudo journalctl -u mcp-postgresql.service -f

# Métricas del sistema
python -c "
from src.monitoring import performance_monitor
report = performance_monitor.get_performance_report()
print(report['system_health'])
"
```

## Optimización de Performance

### Configuración de PostgreSQL

```sql
-- postgresql.conf optimizations
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200
```

### Configuración del Servidor MCP

```bash
# .env optimizations para producción
DB_POOL_MIN_SIZE=10
DB_POOL_MAX_SIZE=50
QUERY_TIMEOUT=120
MAX_ROWS_LIMIT=100000
MONITORING_INTERVAL=30
```

### Monitoreo de Performance

```bash
# Script de monitoreo
#!/bin/bash
# monitor_performance.sh

echo "=== MCP PostgreSQL Performance Monitor ==="
echo "Timestamp: $(date)"
echo

# Uso de CPU y memoria
echo "=== System Resources ==="
top -bn1 | grep "Cpu(s)" | awk '{print "CPU Usage: " $2}'
free -h | grep "Mem:" | awk '{print "Memory Usage: " $3 "/" $2}'
echo

# Estado del servicio
echo "=== Service Status ==="
systemctl is-active mcp-postgresql.service
echo

# Conexiones de BD
echo "=== Database Connections ==="
psql -U postgres -c "SELECT count(*) as active_connections FROM pg_stat_activity WHERE state = 'active';"
echo

# Métricas del servidor
echo "=== MCP Metrics ==="
curl -s http://localhost:8000/monitoring/metrics | head -20
```

Esta guía proporciona una base completa para desplegar el Servidor MCP PostgreSQL en cualquier entorno, desde desarrollo hasta producción empresarial.
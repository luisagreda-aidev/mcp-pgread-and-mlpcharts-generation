#!/bin/bash
# Entrypoint script para el contenedor MCP PostgreSQL
# ==================================================

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Función para logging
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

log_error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1" >&2
}

log_warning() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1"
}

log_success() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] SUCCESS:${NC} $1"
}

# Función para verificar variables de entorno requeridas
check_required_env() {
    local required_vars=(
        "DB_HOST"
        "DB_PORT"
        "DB_NAME"
        "DB_USER"
        "DB_PASSWORD"
    )
    
    local missing_vars=()
    
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var}" ]]; then
            missing_vars+=("$var")
        fi
    done
    
    if [[ ${#missing_vars[@]} -gt 0 ]]; then
        log_error "Variables de entorno requeridas faltantes:"
        for var in "${missing_vars[@]}"; do
            log_error "  - $var"
        done
        exit 1
    fi
}

# Función para esperar a que PostgreSQL esté disponible
wait_for_postgres() {
    log "Esperando a que PostgreSQL esté disponible en $DB_HOST:$DB_PORT..."
    
    local max_attempts=30
    local attempt=1
    
    while [[ $attempt -le $max_attempts ]]; do
        if pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" >/dev/null 2>&1; then
            log_success "PostgreSQL está disponible"
            return 0
        fi
        
        log "Intento $attempt/$max_attempts - PostgreSQL no disponible, esperando..."
        sleep 2
        ((attempt++))
    done
    
    log_error "PostgreSQL no está disponible después de $max_attempts intentos"
    exit 1
}

# Función para verificar conectividad a la base de datos
test_database_connection() {
    log "Verificando conectividad a la base de datos..."
    
    if python -c "
import asyncio
import sys
import os
sys.path.append('/app/src')
from mcp_server import db_config, Database

async def test():
    try:
        pool = await Database.create_pool(db_config)
        db = Database(pool)
        tables = await db.fetch_all_tables()
        await pool.close()
        print(f'Conexión exitosa. Tablas encontradas: {len(tables)}')
        return True
    except Exception as e:
        print(f'Error de conexión: {e}')
        return False

result = asyncio.run(test())
sys.exit(0 if result else 1)
"; then
        log_success "Conexión a la base de datos verificada"
    else
        log_error "No se pudo conectar a la base de datos"
        exit 1
    fi
}

# Función para crear directorios necesarios
create_directories() {
    log "Creando directorios necesarios..."
    
    local dirs=(
        "/app/logs"
        "/app/logs/security"
        "/app/config"
    )
    
    for dir in "${dirs[@]}"; do
        if [[ ! -d "$dir" ]]; then
            mkdir -p "$dir"
            log "Directorio creado: $dir"
        fi
    done
}

# Función para configurar permisos
setup_permissions() {
    log "Configurando permisos..."
    
    # Asegurar que el usuario mcp tenga permisos en directorios necesarios
    local dirs=(
        "/app/logs"
        "/app/config"
    )
    
    for dir in "${dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            chmod 755 "$dir"
            log "Permisos configurados para: $dir"
        fi
    done
}

# Función para ejecutar validaciones del sistema
run_system_validation() {
    if [[ "${SKIP_VALIDATION:-false}" == "true" ]]; then
        log_warning "Validación del sistema omitida (SKIP_VALIDATION=true)"
        return 0
    fi
    
    log "Ejecutando validación del sistema..."
    
    if python tests/validate_system.py; then
        log_success "Validación del sistema completada"
    else
        log_error "Validación del sistema falló"
        if [[ "${FAIL_ON_VALIDATION_ERROR:-true}" == "true" ]]; then
            exit 1
        else
            log_warning "Continuando a pesar del error de validación"
        fi
    fi
}

# Función para mostrar información del sistema
show_system_info() {
    log "Información del sistema:"
    echo "  - Python: $(python --version)"
    echo "  - Servidor MCP: ${MCP_SERVER_NAME:-PostgreSQL-Chart-Server}"
    echo "  - Puerto: ${MCP_SERVER_PORT:-8000}"
    echo "  - Base de datos: $DB_HOST:$DB_PORT/$DB_NAME"
    echo "  - Usuario BD: $DB_USER"
    echo "  - Log level: ${MCP_LOG_LEVEL:-INFO}"
    echo "  - Monitoreo: ${ENABLE_METRICS:-true}"
    echo "  - Validación SQL: ${ENABLE_SQL_VALIDATION:-true}"
}

# Función para manejar señales
handle_signal() {
    log "Recibida señal de terminación, cerrando servidor..."
    exit 0
}

# Configurar manejo de señales
trap handle_signal SIGTERM SIGINT

# Función principal
main() {
    log "=== Iniciando Servidor MCP PostgreSQL ==="
    
    # Verificar variables de entorno
    check_required_env
    
    # Crear directorios
    create_directories
    
    # Configurar permisos
    setup_permissions
    
    # Esperar a PostgreSQL
    wait_for_postgres
    
    # Verificar conexión a BD
    test_database_connection
    
    # Ejecutar validaciones
    run_system_validation
    
    # Mostrar información del sistema
    show_system_info
    
    log_success "Inicialización completada, iniciando servidor..."
    
    # Ejecutar comando principal
    exec "$@"
}

# Verificar si se está ejecutando directamente
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
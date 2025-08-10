#!/bin/bash
# Health check script para el contenedor MCP PostgreSQL
# ====================================================

set -e

# Configuración
HEALTH_CHECK_URL="http://localhost:${MCP_SERVER_PORT:-8000}/health"
TIMEOUT=10
MAX_RETRIES=3

# Función para logging
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] HEALTHCHECK: $1"
}

# Función para verificar el servidor HTTP
check_http_server() {
    local attempt=1
    
    while [[ $attempt -le $MAX_RETRIES ]]; do
        if curl -f -s --max-time $TIMEOUT "$HEALTH_CHECK_URL" >/dev/null 2>&1; then
            return 0
        fi
        
        log "Intento $attempt/$MAX_RETRIES falló, reintentando..."
        ((attempt++))
        sleep 1
    done
    
    return 1
}

# Función para verificar conectividad a PostgreSQL
check_database_connection() {
    if [[ -z "$DB_HOST" || -z "$DB_PORT" || -z "$DB_USER" || -z "$DB_NAME" ]]; then
        log "Variables de BD no configuradas, omitiendo verificación de BD"
        return 0
    fi
    
    if pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" >/dev/null 2>&1; then
        return 0
    else
        log "PostgreSQL no está disponible"
        return 1
    fi
}

# Función para verificar uso de memoria
check_memory_usage() {
    local memory_threshold=${MEMORY_THRESHOLD:-90}
    local memory_usage
    
    # Obtener uso de memoria del proceso Python
    memory_usage=$(ps -o pid,ppid,cmd,%mem --sort=-%mem | grep python | grep mcp_server | head -1 | awk '{print $4}' | cut -d. -f1)
    
    if [[ -n "$memory_usage" && "$memory_usage" -gt "$memory_threshold" ]]; then
        log "Uso de memoria alto: ${memory_usage}% (umbral: ${memory_threshold}%)"
        return 1
    fi
    
    return 0
}

# Función para verificar archivos de log
check_log_files() {
    local log_dir="/app/logs"
    
    if [[ ! -d "$log_dir" ]]; then
        log "Directorio de logs no existe: $log_dir"
        return 1
    fi
    
    # Verificar que se puedan escribir logs
    if [[ ! -w "$log_dir" ]]; then
        log "No se puede escribir en directorio de logs: $log_dir"
        return 1
    fi
    
    return 0
}

# Función para verificar métricas del sistema
check_system_metrics() {
    # Verificar que el sistema de monitoreo esté funcionando
    if python -c "
import sys
sys.path.append('/app/src')
try:
    from monitoring import metrics_collector, performance_monitor
    # Verificar que las instancias estén disponibles
    assert metrics_collector is not None
    assert performance_monitor is not None
    print('Sistema de monitoreo OK')
    exit(0)
except Exception as e:
    print(f'Error en sistema de monitoreo: {e}')
    exit(1)
" >/dev/null 2>&1; then
        return 0
    else
        log "Sistema de monitoreo no está funcionando correctamente"
        return 1
    fi
}

# Función principal de health check
main() {
    local checks_passed=0
    local total_checks=5
    
    log "Iniciando health check..."
    
    # 1. Verificar servidor HTTP
    if check_http_server; then
        log "✓ Servidor HTTP respondiendo"
        ((checks_passed++))
    else
        log "✗ Servidor HTTP no responde"
    fi
    
    # 2. Verificar conexión a BD
    if check_database_connection; then
        log "✓ Conexión a PostgreSQL OK"
        ((checks_passed++))
    else
        log "✗ Conexión a PostgreSQL falló"
    fi
    
    # 3. Verificar uso de memoria
    if check_memory_usage; then
        log "✓ Uso de memoria normal"
        ((checks_passed++))
    else
        log "✗ Uso de memoria alto"
    fi
    
    # 4. Verificar archivos de log
    if check_log_files; then
        log "✓ Sistema de logs OK"
        ((checks_passed++))
    else
        log "✗ Problema con sistema de logs"
    fi
    
    # 5. Verificar métricas del sistema
    if check_system_metrics; then
        log "✓ Sistema de monitoreo OK"
        ((checks_passed++))
    else
        log "✗ Problema con sistema de monitoreo"
    fi
    
    # Evaluar resultado
    log "Health check completado: $checks_passed/$total_checks verificaciones pasaron"
    
    # Requerir que al menos 4 de 5 verificaciones pasen
    if [[ $checks_passed -ge 4 ]]; then
        log "Health check EXITOSO"
        exit 0
    else
        log "Health check FALLÓ"
        exit 1
    fi
}

# Ejecutar health check
main "$@"
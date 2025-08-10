# Arquitectura del Servidor MCP PostgreSQL

## Visión General

El Servidor MCP PostgreSQL es una implementación completa del Protocolo de Contexto del Modelo (MCP) que proporciona acceso seguro de solo lectura a bases de datos PostgreSQL con capacidades avanzadas de visualización y monitoreo.

## Arquitectura del Sistema

### Diagrama de Arquitectura

```
┌─────────────────────────────────────────────────────────────────┐
│                    SERVIDOR MCP POSTGRESQL                      │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │   MCP Server    │  │  Visualization  │  │   Monitoring    │  │
│  │   (FastMCP)     │  │    Engine       │  │     System      │  │
│  │                 │  │  (Matplotlib)   │  │  (Metrics &     │  │
│  │ • Tools         │  │                 │  │   Alerts)       │  │
│  │ • Resources     │  │ • 16 Plot Types │  │                 │  │
│  │ • Lifecycle     │  │ • JSON Config   │  │ • Real-time     │  │
│  └─────────────────┘  │ • Base64 Output │  │ • Health Check  │  │
│           │            └─────────────────┘  └─────────────────┘  │
│           │                     │                     │          │
├───────────┼─────────────────────┼─────────────────────┼──────────┤
│           │                     │                     │          │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │   Database      │  │   Security      │  │    Logging      │  │
│  │   Manager       │  │   Validator     │  │    System       │  │
│  │                 │  │                 │  │                 │  │
│  │ • AsyncPG Pool  │  │ • SQLGlot       │  │ • Structured    │  │
│  │ • Query Exec    │  │ • SQL Injection │  │ • Rotation      │  │
│  │ • Timeouts      │  │   Prevention    │  │ • Security Logs │  │
│  │ • Row Limits    │  │ • Read-only     │  │ • Performance   │  │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  │
│           │                     │                     │          │
└───────────┼─────────────────────┼─────────────────────┼──────────┘
            │                     │                     │
            ▼                     ▼                     ▼
   ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐
   │   PostgreSQL    │   │   File System   │   │   Log Files     │
   │   Database      │   │   (Temp Files)  │   │   & Metrics     │
   │                 │   │                 │   │                 │
   │ • Read-only     │   │ • Plot Images   │   │ • Server Logs   │
   │   User          │   │ • Temp Data     │   │ • Security Logs │
   │ • Sample Data   │   │                 │   │ • Metrics Data  │
   └─────────────────┘   └─────────────────┘   └─────────────────┘
```

## Componentes Principales

### 1. Servidor MCP (FastMCP)

**Responsabilidades:**
- Implementación del protocolo MCP
- Gestión de herramientas y recursos
- Ciclo de vida del servidor
- Coordinación entre componentes

**Herramientas MCP:**
- `list_available_tables()` - Lista tablas disponibles
- `get_table_columns(table_name)` - Esquema de tabla
- `query_database(sql_query)` - Ejecución de consultas
- `generate_plot_from_query(sql_query, plot_config_json)` - Generación de gráficos

**Recursos MCP:**
- `db_overview://tables` - Visión general de BD
- `db_schema://table/{table_name}` - Esquema detallado
- `db_statistics://overview` - Estadísticas de BD
- `plot_examples://configurations` - Ejemplos de gráficos
- `monitoring://metrics` - Métricas en tiempo real
- `monitoring://alerts` - Alertas del sistema

### 2. Motor de Visualización

**Tecnologías:**
- Matplotlib (modo headless)
- Pandas para manipulación de datos
- NumPy para operaciones numéricas

**Tipos de Gráficos Soportados:**
- **Básicos**: line, bar, scatter, hist, pie, area, box, heatmap
- **Avanzados**: violin, hexbin, step, stem, errorbar, stackedbar, multiline, subplot

**Características:**
- Configuración dinámica via JSON
- Codificación Base64 para transmisión
- Gestión automática de memoria
- Validación robusta de datos

### 3. Sistema de Monitoreo

**Componentes:**
- `MetricsCollector` - Recolección de métricas
- `PerformanceMonitor` - Monitoreo en tiempo real
- Sistema de alertas automáticas
- Evaluación de salud del sistema

**Métricas Monitoreadas:**
- Tiempo de ejecución de consultas
- Tiempo de generación de gráficos
- Uso de recursos del sistema
- Eventos de seguridad
- Conexiones de base de datos

### 4. Gestor de Base de Datos

**Características:**
- Pool de conexiones asíncronas (AsyncPG)
- Usuario de solo lectura
- Timeouts configurables
- Límites de filas
- Manejo de errores robusto

**Operaciones Soportadas:**
- Listado de tablas
- Obtención de esquemas
- Ejecución de consultas SELECT
- Estadísticas de tablas
- Información de índices y restricciones

### 5. Validador de Seguridad

**Tecnologías:**
- SQLGlot para parsing SQL
- Validación de sintaxis
- Detección de patrones maliciosos

**Protecciones:**
- Prevención de inyección SQL
- Bloqueo de operaciones DML/DDL
- Validación de comandos administrativos
- Sanitización de entrada

### 6. Sistema de Logging

**Características:**
- Logging estructurado
- Rotación automática de archivos
- Logs de seguridad separados
- Diferentes niveles de logging

**Tipos de Logs:**
- Logs del servidor principal
- Logs de seguridad
- Logs de base de datos
- Logs de monitoreo

## Flujo de Datos

### 1. Consulta de Base de Datos

```
Cliente MCP → Herramienta query_database() → Validador SQL → 
Pool de Conexiones → PostgreSQL → Procesamiento de Resultados → 
Métricas → Respuesta al Cliente
```

### 2. Generación de Gráficos

```
Cliente MCP → Herramienta generate_plot_from_query() → 
Validador SQL → Ejecución de Consulta → Datos → 
Configuración JSON → Motor de Visualización → 
Matplotlib → Imagen Base64 → Métricas → Respuesta al Cliente
```

### 3. Monitoreo del Sistema

```
Eventos del Sistema → MetricsCollector → Evaluación de Umbrales → 
Generación de Alertas → PerformanceMonitor → 
Reportes de Salud → Recursos MCP
```

## Patrones de Diseño Utilizados

### 1. Singleton Pattern
- Instancias globales de `metrics_collector` y `performance_monitor`
- Configuración única de base de datos

### 2. Factory Pattern
- `create_plot_config_from_json()` para crear configuraciones
- `Database.create_pool()` para crear pools de conexión

### 3. Observer Pattern
- Sistema de métricas que observa eventos del sistema
- Alertas que se activan basadas en métricas

### 4. Strategy Pattern
- Diferentes tipos de gráficos con estrategias específicas
- Diferentes tipos de validación SQL

### 5. Decorator Pattern
- Decoradores MCP para herramientas y recursos
- Instrumentación de métricas en funciones

## Consideraciones de Seguridad

### Arquitectura de Seguridad Multicapa

1. **Nivel de Red**: Configuración de firewall y acceso restringido
2. **Nivel de Aplicación**: Validación SQL y sanitización
3. **Nivel de Base de Datos**: Usuario de solo lectura
4. **Nivel de Monitoreo**: Detección de actividad sospechosa

### Principios de Seguridad

- **Principio de Menor Privilegio**: Usuario con permisos mínimos
- **Defensa en Profundidad**: Múltiples capas de protección
- **Fail Secure**: Fallar de manera segura ante errores
- **Logging de Seguridad**: Registro de todos los eventos

## Consideraciones de Performance

### Optimizaciones Implementadas

1. **Pool de Conexiones**: Reutilización eficiente de conexiones
2. **Timeouts**: Prevención de consultas que cuelguen
3. **Límites de Filas**: Prevención de uso excesivo de memoria
4. **Modo Headless**: Matplotlib sin interfaz gráfica
5. **Limpieza de Memoria**: Gestión automática de recursos

### Métricas de Performance

- Tiempo promedio de consulta: < 1 segundo
- Tiempo de generación de gráficos: < 3 segundos
- Uso de memoria: < 500MB en operación normal
- Conexiones concurrentes: Hasta 20 usuarios

## Escalabilidad

### Escalabilidad Horizontal

- Pool de conexiones configurable
- Stateless design para múltiples instancias
- Métricas centralizadas

### Escalabilidad Vertical

- Configuración de recursos ajustable
- Límites configurables
- Monitoreo de recursos

## Mantenimiento y Operaciones

### Monitoreo Operacional

- Métricas en tiempo real
- Alertas automáticas
- Reportes de salud
- Logs estructurados

### Procedimientos de Mantenimiento

- Rotación automática de logs
- Limpieza de métricas antiguas
- Validación periódica del sistema
- Backup de configuración

## Extensibilidad

### Puntos de Extensión

1. **Nuevos Tipos de Gráficos**: Agregar a `PlotGenerator`
2. **Nuevas Métricas**: Extender `MetricsCollector`
3. **Nuevas Validaciones**: Agregar a validador SQL
4. **Nuevos Recursos**: Implementar recursos MCP adicionales

### APIs de Extensión

- Interface para nuevos tipos de gráficos
- Sistema de plugins para métricas
- Hooks para validación personalizada
- Framework para recursos dinámicos

## Dependencias Externas

### Dependencias Críticas

- **PostgreSQL**: Base de datos principal
- **Python 3.8+**: Runtime del servidor
- **AsyncPG**: Driver de base de datos
- **FastMCP**: Framework MCP

### Dependencias de Funcionalidad

- **Matplotlib**: Generación de gráficos
- **Pandas/NumPy**: Manipulación de datos
- **SQLGlot**: Validación SQL
- **Pydantic**: Validación de datos
- **psutil**: Monitoreo del sistema

## Configuración y Despliegue

### Variables de Entorno Críticas

```bash
# Base de datos
DB_HOST=localhost
DB_PORT=5432
DB_NAME=postgres
DB_USER=mcp_readonly_user
DB_PASSWORD=secure_password

# Servidor
MCP_SERVER_NAME=PostgreSQL-Chart-Server
QUERY_TIMEOUT=30
MAX_ROWS_LIMIT=10000

# Monitoreo
MONITORING_INTERVAL=60
ENABLE_METRICS=true
```

### Requisitos del Sistema

- **CPU**: 2+ cores recomendados
- **RAM**: 4GB+ recomendados
- **Disco**: 10GB+ para logs y datos temporales
- **Red**: Acceso a PostgreSQL

Esta arquitectura proporciona una base sólida, segura y escalable para el acceso a datos PostgreSQL a través del protocolo MCP, con capacidades avanzadas de visualización y monitoreo.
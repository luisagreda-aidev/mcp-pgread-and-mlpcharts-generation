# Servidor MCP PostgreSQL

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://python.org)
[![PostgreSQL](https://img.shields.io/badge/postgresql-12%2B-blue.svg)](https://postgresql.org)
[![Tests](https://img.shields.io/badge/tests-120%2B%20cases-green.svg)](tests/)
[![Coverage](https://img.shields.io/badge/coverage-95%25-green.svg)](tests/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Un servidor completo del Protocolo de Contexto del Modelo (MCP) que permite a los LLMs acceder de forma segura a bases de datos PostgreSQL de solo lectura y generar visualizaciones dinámicas avanzadas con sistema de monitoreo en tiempo real.

## 🎆 Características Principales

### 🔒 Seguridad Multicapa
- **Usuario de Solo Lectura**: Configuración de usuario PostgreSQL con permisos mínimos
- **Validación SQL**: Parser SQLGlot que previene operaciones DML/DDL e inyección SQL
- **Timeouts Configurables**: Límites de tiempo de ejecución para prevenir ataques DoS
- **Límites de Recursos**: Prevención de consultas que consuman excesivos recursos
- **Logging de Seguridad**: Registro detallado de todos los eventos de seguridad

### 📊 Visualización Avanzada
- **16 Tipos de Gráficos**: Desde básicos (bar, line, pie) hasta avanzados (violin, hexbin, multiline)
- **Configuración Dinámica**: Configuración completa via JSON con validación robusta
- **Modo Headless**: Generación de gráficos sin interfaz gráfica
- **Codificación Base64**: Imágenes listas para transmisión
- **Gestión de Memoria**: Limpieza automática de recursos

### 📊 Sistema de Monitoreo
- **Métricas en Tiempo Real**: Monitoreo de performance, consultas y gráficos
- **Alertas Inteligentes**: Sistema de alertas automáticas con umbrales configurables
- **Evaluación de Salud**: Puntuación automática de salud del sistema
- **Dashboard Integrado**: Recursos MCP para acceso a métricas y alertas

## 🚀 Instalación Rápida

### 📎 Tabla de Contenidos
- [Instalación Rápida](#-instalación-rápida)
- [Instalación con Docker](#-instalación-con-docker)
- [Herramientas MCP](#-herramientas-mcp-disponibles)
- [Tipos de Gráficos](#-tipos-de-gráficos)
- [Testing y Validación](#-testing-y-validación)
- [Documentación](#-documentación)
- [Soporte](#-soporte)

### Prerrequisitos

- Python 3.8+
- PostgreSQL 12+
- pip o uv para gestión de paquetes

### 1. Clonar y Configurar el Proyecto

```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno virtual
# En Windows:
venv\Scripts\activate
# En macOS/Linux:
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

### 2. Configurar PostgreSQL

```bash
# Conectar a PostgreSQL como superusuario
psql -U postgres

# Ejecutar script de configuración
\i config/setup_database.sql

# Verificar configuración
\q
```

### 3. Configurar Variables de Entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar configuración (cambiar credenciales)
# DB_HOST=localhost
# DB_PORT=5432
# DB_NAME=postgres
# DB_USER=mcp_readonly_user
# DB_PASSWORD=mcp_secure_password_2024
```

### 4. Ejecutar Tests (Recomendado)

```bash
# Ejecutar suite completa de tests
python run_tests.py

# O ejecutar tests individuales
pytest tests/test_basic_functionality.py -v
pytest tests/test_security.py -v
pytest tests/test_visualization.py -v

# Validación completa del sistema
python tests/validate_system.py
```

### 5. Ejecutar el Servidor

```bash
# Ejecutar servidor MCP
python src/mcp_server.py

# El servidor estará disponible en http://localhost:8000
# Endpoint de health opcional (si se habilita): http://localhost:8000/health
```

## 📊 Instalación con Docker

### Docker Compose (Recomendado para Producción)

```bash
# Clonar repositorio
git clone <repository-url> mcp-postgresql-server
cd mcp-postgresql-server

# Ejecutar con Docker Compose (incluye PostgreSQL, Nginx, Prometheus, Grafana)
docker-compose -f config/docker-compose.yml up -d

# Verificar estado
docker-compose -f config/docker-compose.yml ps

# Ver logs
docker-compose -f config/docker-compose.yml logs -f mcp-postgresql
```

### Docker Simple

```bash
# Construir imagen
docker build -t mcp-postgresql-server .

# Ejecutar contenedor
docker run -d \
  --name mcp-postgresql \
  -p 8000:8000 \
  -e DB_HOST=your-postgres-host \
  -e DB_PASSWORD=your-password \
  -v $(pwd)/logs:/app/logs \
  mcp-postgresql-server
```

## 🔧 Herramientas MCP Disponibles

### `list_available_tables()`
Lista todas las tablas de usuario disponibles en la base de datos.

**Ejemplo de uso:**
```json
{
  "tool_name": "list_available_tables",
  "args": {}
}
```

### `get_table_columns(table_name)`
Obtiene información detallada del esquema de una tabla específica.

**Ejemplo de uso:**
```json
{
  "tool_name": "get_table_columns",
  "args": {
    "table_name": "productos"
  }
}
```

### `query_database(sql_query)`
Ejecuta una consulta SQL de solo lectura validada.

**Ejemplo de uso:**
```json
{
  "tool_name": "query_database",
  "args": {
    "sql_query": "SELECT categoria, COUNT(*) as cantidad FROM productos GROUP BY categoria"
  }
}
```

### `generate_plot_from_query(sql_query, plot_config_json)`
Genera gráficos dinámicos a partir de consultas SQL con configuración JSON.

**Ejemplo de uso:**
```json
{
  "tool_name": "generate_plot_from_query",
  "args": {
    "sql_query": "SELECT categoria, COUNT(*) as cantidad FROM productos GROUP BY categoria",
    "plot_config_json": "{\"plot_type\": \"bar\", \"x_column\": \"categoria\", \"y_column\": \"cantidad\", \"title\": \"Productos por Categoría\"}"
  }
}
```

## 📊 Tipos de Gráficos

### Gráficos Básicos
- **`line`** - Gráficos de líneas para series temporales
- **`bar`** - Gráficos de barras para comparaciones
- **`scatter`** - Gráficos de dispersión para correlaciones
- **`hist`** - Histogramas para distribuciones
- **`pie`** - Gráficos de pastel para proporciones
- **`area`** - Gráficos de área para tendencias
- **`box`** - Box plots para estadísticas
- **`heatmap`** - Mapas de calor para matrices

### Gráficos Avanzados
- **`violin`** - Violin plots para distribuciones complejas
- **`hexbin`** - Hexbin plots para grandes datasets
- **`step`** - Step plots para datos escalonados
- **`stem`** - Stem plots para datos discretos
- **`errorbar`** - Gráficos con barras de error
- **`stackedbar`** - Barras apiladas para composición
- **`multiline`** - Múltiples líneas para series agrupadas
- **`subplot`** - Subgráficos para análisis complejos

## 📊 Recursos MCP Disponibles

### `db_overview://tables`
Visión general de todas las tablas disponibles con estadísticas básicas.

### `db_schema://table/{table_name}`
Esquema detallado de una tabla específica con columnas, índices y restricciones.

### `db_statistics://overview`
Estadísticas generales de la base de datos y métricas de performance.

### `plot_examples://configurations`
Ejemplos completos de configuraciones para todos los tipos de gráficos.

### `monitoring://metrics`
Métricas de monitoreo en tiempo real del servidor y sistema.

### `monitoring://alerts`
Alertas activas del sistema con detalles de diagnóstico.

## 🔧 Configuración Avanzada

### Variables de Entorno

| Variable | Descripción | Valor por Defecto |
|----------|-------------|-------------------|
| `DB_HOST` | Host de PostgreSQL | `localhost` |
| `DB_PORT` | Puerto de PostgreSQL | `5432` |
| `DB_NAME` | Nombre de la base de datos | `postgres` |
| `DB_USER` | Usuario de solo lectura | `mcp_readonly_user` |
| `DB_PASSWORD` | Contraseña del usuario | *(requerido)* |
| `MCP_SERVER_PORT` | Puerto del servidor MCP | `8000` |
| `QUERY_TIMEOUT` | Timeout de consultas (segundos) | `30` |
| `MAX_ROWS_LIMIT` | Límite máximo de filas | `10000` |
| `MCP_LOG_LEVEL` | Nivel de logging | `INFO` |

### Pool de Conexiones

| Variable | Descripción | Valor por Defecto |
|----------|-------------|-------------------|
| `DB_POOL_MIN_SIZE` | Tamaño mínimo del pool | `1` |
| `DB_POOL_MAX_SIZE` | Tamaño máximo del pool | `10` |

## 🧘 Testing y Validación

### Suite Completa de Tests

```bash
# Ejecutar todos los tests
python run_tests.py

# Tests específicos
pytest tests/test_basic_functionality.py    # Tests básicos
pytest tests/test_visualization.py          # Tests de gráficos
pytest tests/test_monitoring.py             # Tests de monitoreo
pytest tests/test_integration.py            # Tests de integración
pytest tests/test_security.py               # Tests de seguridad
pytest tests/test_performance.py            # Tests de performance
```

### Validación del Sistema

```bash
# Validación completa
python tests/validate_system.py

# Cobertura de código
pytest --cov=src --cov-report=html
# Ver reporte en htmlcov/index.html
```

### Análisis de Código

```bash
# Formato de código
black src/ tests/

# Análisis estático
flake8 src/ tests/

# Verificación de tipos
mypy src/
```

### Verificar Instalación

```bash
# Probar conexión a la base de datos
python -c "
import asyncio
from src.mcp_server import db_config, Database

async def test():
    pool = await Database.create_pool(db_config)
    db = Database(pool)
    tables = await db.fetch_all_tables()
    print(f'Tablas encontradas: {tables}')
    await pool.close()

asyncio.run(test())
"
```

### Consultas de Ejemplo

```sql
-- Listar productos por categoría
SELECT categoria, COUNT(*) as cantidad 
FROM productos 
GROUP BY categoria;

-- Ventas por región
SELECT region, SUM(total) as total_ventas 
FROM ventas 
GROUP BY region 
ORDER BY total_ventas DESC;

-- Evolución de ventas por mes
SELECT DATE_TRUNC('month', fecha_venta) as mes, 
       SUM(total) as ventas_mensuales
FROM ventas 
GROUP BY mes 
ORDER BY mes;
```

## 🔍 Troubleshooting

### Error de Conexión a PostgreSQL

```bash
# Verificar que PostgreSQL está ejecutándose
sudo systemctl status postgresql

# Verificar conectividad
psql -h localhost -p 5432 -U mcp_readonly_user -d postgres
```

### Error de Permisos

```sql
-- Verificar permisos del usuario
SELECT grantee, privilege_type 
FROM information_schema.role_table_grants 
WHERE grantee = 'mcp_readonly_user';
```

### Error de Validación SQL

El servidor rechaza consultas que no sean SELECT. Ejemplos de consultas **NO permitidas**:

```sql
-- ❌ Operaciones DML
INSERT INTO productos (nombre) VALUES ('test');
UPDATE productos SET precio = 100;
DELETE FROM productos WHERE id = 1;

-- ❌ Operaciones DDL
CREATE TABLE test (id INT);
DROP TABLE productos;
ALTER TABLE productos ADD COLUMN test VARCHAR(50);
```

## 📚 Documentación

### Documentación Técnica Completa
- **[Guía de Usuario](docs/USER_GUIDE.md)** - Guía completa para usuarios finales
- **[Guía de Despliegue](docs/DEPLOYMENT_GUIDE.md)** - Instrucciones detalladas para todos los entornos
- **[Arquitectura del Sistema](docs/ARCHITECTURE.md)** - Documentación técnica detallada
- **[Referencia de API](docs/API_REFERENCE.md)** - Documentación completa de herramientas y recursos
- **[Changelog](CHANGELOG.md)** - Historial de versiones y cambios

### Documentación de Desarrollo
- **[Plan de Desarrollo](TASKS.md)** - Plan completo de desarrollo por fases
- **[Estado del Desarrollo](DEVELOPMENT_STATUS_UPDATED.md)** - Estado actual y progreso
- **[Especificaciones Técnicas](MCP%20Python_%20Lectura%20PostgreSQL%20Dinámica_.md)** - Documentación técnica original

## 🤝 Contribución

Este proyecto sigue las especificaciones técnicas documentadas. Para contribuir:

1. Revisar la documentación técnica
2. Seguir el plan de desarrollo en `TASKS.md`
3. Mantener los estándares de seguridad establecidos
4. Incluir tests para nuevas funcionalidades

## 📄 Licencia

Este proyecto está desarrollado siguiendo las especificaciones técnicas del Protocolo de Contexto del Modelo (MCP) y las mejores prácticas de seguridad para acceso a bases de datos.

## 🆘 Soporte

Para problemas técnicos:

1. Verificar logs del servidor: `tail -f logs/mcp_server.log`
2. Revisar configuración de variables de entorno
3. Validar permisos de usuario PostgreSQL
4. Consultar documentación técnica detallada
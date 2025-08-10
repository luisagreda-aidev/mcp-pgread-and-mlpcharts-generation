# Servidor MCP PostgreSQL de Solo Lectura con Generación de Gráficos

Un servidor del Protocolo de Contexto del Modelo (MCP) que permite a los LLMs acceder de forma segura a bases de datos PostgreSQL de solo lectura y generar visualizaciones dinámicas con Matplotlib.

## 🔒 Características de Seguridad

- **Usuario de Solo Lectura**: Configuración de usuario PostgreSQL con permisos mínimos
- **Validación SQL**: Parser SQLGlot que previene operaciones DML/DDL
- **Consultas Parametrizadas**: Protección contra inyección SQL
- **Timeouts**: Límites de tiempo de ejecución configurables
- **Límites de Filas**: Prevención de consultas que consuman excesivos recursos

## 🚀 Instalación Rápida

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

### 4. Ejecutar el Servidor

```bash
# Ejecutar servidor MCP
python src/mcp_server.py

# El servidor estará disponible en http://localhost:8000
```

## 🛠️ Herramientas MCP Disponibles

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

## 📊 Recursos MCP Disponibles

### `db_overview://tables`
Proporciona una visión general de todas las tablas disponibles.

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

## 🧪 Testing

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

## 📚 Documentación Técnica

Para información detallada sobre la arquitectura y implementación, consultar:

- `MCP Python_ Lectura PostgreSQL Dinámica_.md` - Documentación técnica completa
- `TASKS.md` - Plan de desarrollo y tareas
- `Viabilidad y documentación de librería._.md` - Análisis de viabilidad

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
# Referencia de API - Servidor MCP PostgreSQL

## Visión General

Esta documentación describe todas las herramientas y recursos disponibles en el Servidor MCP PostgreSQL, incluyendo parámetros, respuestas y ejemplos de uso.

## Herramientas MCP

### 1. `list_available_tables`

Lista todas las tablas de usuario disponibles en la base de datos.

#### Parámetros
Ninguno.

#### Respuesta
```json
{
  "tables": ["string"]
}
```

#### Ejemplo de Uso
```json
{
  "tool_name": "list_available_tables",
  "args": {}
}
```

#### Respuesta de Ejemplo
```json
{
  "tables": [
    "productos",
    "ventas",
    "usuarios",
    "eventos",
    "metricas_rendimiento"
  ]
}
```

#### Códigos de Error
- `DatabaseConnectionError`: Error de conexión a la base de datos
- `PermissionError`: Usuario sin permisos para listar tablas

---

### 2. `get_table_columns`

Obtiene información detallada del esquema de una tabla específica.

#### Parámetros
| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|-----------|-------------|
| `table_name` | string | Sí | Nombre de la tabla a consultar |

#### Respuesta
```json
{
  "table_name": "string",
  "columns": [
    {
      "column_name": "string",
      "data_type": "string",
      "is_nullable": "string",
      "column_default": "string|null",
      "character_maximum_length": "integer|null",
      "numeric_precision": "integer|null",
      "numeric_scale": "integer|null"
    }
  ]
}
```

#### Ejemplo de Uso
```json
{
  "tool_name": "get_table_columns",
  "args": {
    "table_name": "productos"
  }
}
```

#### Respuesta de Ejemplo
```json
{
  "table_name": "productos",
  "columns": [
    {
      "column_name": "id",
      "data_type": "integer",
      "is_nullable": "NO",
      "column_default": "nextval('productos_id_seq'::regclass)",
      "character_maximum_length": null,
      "numeric_precision": 32,
      "numeric_scale": 0
    },
    {
      "column_name": "nombre",
      "data_type": "character varying",
      "is_nullable": "NO",
      "column_default": null,
      "character_maximum_length": 100,
      "numeric_precision": null,
      "numeric_scale": null
    },
    {
      "column_name": "precio",
      "data_type": "numeric",
      "is_nullable": "YES",
      "column_default": null,
      "character_maximum_length": null,
      "numeric_precision": 10,
      "numeric_scale": 2
    }
  ]
}
```

#### Códigos de Error
- `TableNotFoundError`: Tabla no existe
- `DatabaseConnectionError`: Error de conexión a la base de datos
- `PermissionError`: Usuario sin permisos para acceder a la tabla

---

### 3. `query_database`

Ejecuta una consulta SQL de solo lectura validada en la base de datos.

#### Parámetros
| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|-----------|-------------|
| `sql_query` | string | Sí | Consulta SQL SELECT a ejecutar |

#### Respuesta
```json
{
  "results": [{}],
  "row_count": "integer",
  "execution_time": "float",
  "query": "string"
}
```

#### Ejemplo de Uso
```json
{
  "tool_name": "query_database",
  "args": {
    "sql_query": "SELECT categoria, COUNT(*) as cantidad FROM productos GROUP BY categoria ORDER BY cantidad DESC"
  }
}
```

#### Respuesta de Ejemplo
```json
{
  "results": [
    {"categoria": "Electrónicos", "cantidad": 25},
    {"categoria": "Ropa", "cantidad": 18},
    {"categoria": "Hogar", "cantidad": 12},
    {"categoria": "Deportes", "cantidad": 8}
  ],
  "row_count": 4,
  "execution_time": 0.045,
  "query": "SELECT categoria, COUNT(*) as cantidad FROM productos GROUP BY categoria ORDER BY cantidad DESC"
}
```

#### Restricciones de Seguridad
- Solo se permiten consultas SELECT
- No se permiten operaciones DML (INSERT, UPDATE, DELETE)
- No se permiten operaciones DDL (CREATE, DROP, ALTER)
- Timeout máximo configurable (por defecto 30 segundos)
- Límite máximo de filas (por defecto 10,000)

#### Códigos de Error
- `SQLValidationError`: Consulta SQL no válida o no permitida
- `QueryTimeoutError`: Consulta excedió el tiempo límite
- `RowLimitExceededError`: Resultado excede el límite de filas
- `DatabaseConnectionError`: Error de conexión a la base de datos
- `SyntaxError`: Error de sintaxis SQL

---

### 4. `generate_plot_from_query`

Genera gráficos dinámicos a partir de consultas SQL con configuración JSON.

#### Parámetros
| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|-----------|-------------|
| `sql_query` | string | Sí | Consulta SQL SELECT para obtener datos |
| `plot_config_json` | string | Sí | Configuración del gráfico en formato JSON |

#### Configuración de Gráfico (JSON)
```json
{
  "plot_type": "string",
  "x_column": "string",
  "y_column": "string|null",
  "group_column": "string|null",
  "error_column": "string|null",
  "title": "string|null",
  "x_label": "string|null",
  "y_label": "string|null",
  "color": "string|null",
  "colors": ["string"]|null,
  "alpha": "float|null",
  "figure_size": [width, height]|null,
  "dpi": "integer|null",
  "grid": "boolean|null",
  "rotation": "integer|null",
  "marker": "string|null",
  "bins": "integer|null",
  "autopct": "string|null"
}
```

#### Tipos de Gráficos Soportados
- `line` - Gráfico de líneas
- `bar` - Gráfico de barras
- `scatter` - Gráfico de dispersión
- `hist` - Histograma
- `pie` - Gráfico de pastel
- `area` - Gráfico de área
- `box` - Box plot
- `heatmap` - Mapa de calor
- `violin` - Violin plot
- `hexbin` - Hexbin plot
- `step` - Step plot
- `stem` - Stem plot
- `errorbar` - Gráfico con barras de error
- `stackedbar` - Barras apiladas
- `multiline` - Múltiples líneas
- `subplot` - Subgráficos

#### Respuesta
```json
{
  "image_base64": "string",
  "plot_type": "string",
  "data_points": "integer",
  "generation_time": "float",
  "config_used": {}
}
```

#### Ejemplo de Uso
```json
{
  "tool_name": "generate_plot_from_query",
  "args": {
    "sql_query": "SELECT DATE_TRUNC('month', fecha_venta) as mes, SUM(total) as ventas FROM ventas WHERE fecha_venta >= '2024-01-01' GROUP BY mes ORDER BY mes",
    "plot_config_json": "{\"plot_type\": \"line\", \"x_column\": \"mes\", \"y_column\": \"ventas\", \"title\": \"Evolución de Ventas Mensuales\", \"color\": \"blue\", \"marker\": \"o\", \"grid\": true}"
  }
}
```

#### Respuesta de Ejemplo
```json
{
  "image_base64": "iVBORw0KGgoAAAANSUhEUgAAAoAAAAHgCAYAAAA10dzkAAAABHNCSVQICAgIfAhkiAAAAAlwSFlzAAAPYQAAD2EBqD+naQAAADl0RVh0U29mdHdhcmUAbWF0cGxvdGxpYiB2ZXJzaW9uIDMuOC4wLCBodHRwczovL21hdHBsb3RsaWIub3JnL...",
  "plot_type": "line",
  "data_points": 12,
  "generation_time": 1.234,
  "config_used": {
    "plot_type": "line",
    "x_column": "mes",
    "y_column": "ventas",
    "title": "Evolución de Ventas Mensuales",
    "color": "blue",
    "marker": "o",
    "grid": true
  }
}
```

#### Códigos de Error
- `SQLValidationError`: Consulta SQL no válida
- `PlotConfigurationError`: Configuración de gráfico inválida
- `DataValidationError`: Datos no válidos para el tipo de gráfico
- `PlotGenerationError`: Error durante la generación del gráfico
- `ColumnNotFoundError`: Columna especificada no existe en los datos

---

## Recursos MCP

### 1. `db_overview://tables`

Proporciona una visión general de todas las tablas disponibles en la base de datos.

#### Contenido
- Lista de tablas con descripciones
- Número estimado de filas por tabla
- Información básica de esquema
- Sugerencias de uso

#### Ejemplo de Contenido
```markdown
# Visión General de la Base de Datos

## Tablas Disponibles

### productos
- **Descripción**: Catálogo de productos disponibles
- **Filas estimadas**: 150
- **Columnas principales**: id, nombre, categoria, precio, stock

### ventas
- **Descripción**: Registro de transacciones de venta
- **Filas estimadas**: 2,450
- **Columnas principales**: id, producto_id, usuario_id, cantidad, total, fecha_venta

### usuarios
- **Descripción**: Información de clientes registrados
- **Filas estimadas**: 500
- **Columnas principales**: id, nombre, email, region, ultimo_acceso
```

---

### 2. `db_schema://table/{table_name}`

Información detallada del esquema de una tabla específica.

#### Parámetros de URL
| Parámetro | Descripción |
|-----------|-------------|
| `table_name` | Nombre de la tabla a consultar |

#### Contenido
- Esquema completo de columnas con tipos y restricciones
- Información de índices
- Restricciones y relaciones
- Estadísticas de la tabla
- Consultas de ejemplo

#### Ejemplo de Uso
```
Recurso: db_schema://table/productos
```

---

### 3. `db_statistics://overview`

Estadísticas generales de la base de datos y métricas de performance.

#### Contenido
- Información de versión PostgreSQL
- Tamaño total de la base de datos
- Número de conexiones activas
- Métricas de performance
- Top 5 tablas por tamaño
- Recomendaciones de optimización

---

### 4. `plot_examples://configurations`

Ejemplos de configuraciones de gráficos para todos los tipos soportados.

#### Contenido
- Ejemplos para cada tipo de gráfico
- Configuraciones JSON completas
- Casos de uso recomendados
- Parámetros opcionales y avanzados

---

### 5. `monitoring://metrics`

Métricas de monitoreo del servidor en tiempo real.

#### Contenido
- Estado general del sistema
- Puntuación de salud del sistema
- Métricas de performance de consultas
- Métricas de generación de gráficos
- Tiempos de respuesta
- Alertas activas

---

### 6. `monitoring://alerts`

Alertas activas del sistema con detalles de diagnóstico.

#### Contenido
- Alertas agrupadas por nivel de severidad
- Detalles de cada alerta
- Timestamp y metadatos
- Acciones recomendadas
- Estado del sistema

---

## Códigos de Estado HTTP

| Código | Descripción |
|--------|-------------|
| 200 | Operación exitosa |
| 400 | Solicitud inválida (parámetros incorrectos) |
| 401 | No autorizado |
| 403 | Prohibido (permisos insuficientes) |
| 404 | Recurso no encontrado |
| 408 | Timeout de solicitud |
| 429 | Demasiadas solicitudes (rate limiting) |
| 500 | Error interno del servidor |
| 503 | Servicio no disponible |

## Límites y Restricciones

### Límites de Consulta
- **Timeout máximo**: 30-120 segundos (configurable)
- **Filas máximas**: 10,000-100,000 (configurable)
- **Tamaño de consulta**: 10MB máximo
- **Consultas concurrentes**: 20 por usuario

### Límites de Gráficos
- **Puntos de datos máximos**: 50,000
- **Tamaño de imagen**: 10MB máximo
- **Timeout de generación**: 30 segundos
- **DPI máximo**: 300

### Rate Limiting
- **Consultas por minuto**: 100
- **Gráficos por minuto**: 20
- **Recursos por minuto**: 200

## Autenticación y Autorización

### Autenticación
El servidor utiliza autenticación basada en tokens MCP estándar.

### Autorización
- Todos los usuarios tienen acceso de solo lectura
- No se requieren permisos especiales para herramientas básicas
- El acceso a recursos de monitoreo puede estar restringido

## Versionado de API

### Versión Actual
- **Versión**: 1.0.0
- **Protocolo MCP**: Compatible con MCP 1.0+
- **Fecha de lanzamiento**: Diciembre 2024

### Compatibilidad
- Retrocompatible con versiones anteriores
- Deprecación con 6 meses de aviso
- Versionado semántico (SemVer)

## Ejemplos de Integración

### Cliente Python
```python
import asyncio
from mcp_client import MCPClient

async def example():
    client = MCPClient("http://localhost:8000")
    
    # Listar tablas
    tables = await client.call_tool("list_available_tables", {})
    print(f"Tablas: {tables['tables']}")
    
    # Ejecutar consulta
    result = await client.call_tool("query_database", {
        "sql_query": "SELECT * FROM productos LIMIT 5"
    })
    print(f"Resultados: {result['results']}")
    
    # Generar gráfico
    plot = await client.call_tool("generate_plot_from_query", {
        "sql_query": "SELECT categoria, COUNT(*) as cantidad FROM productos GROUP BY categoria",
        "plot_config_json": '{"plot_type": "bar", "x_column": "categoria", "y_column": "cantidad"}'
    })
    
    # Decodificar imagen
    import base64
    image_data = base64.b64decode(plot['image_base64'])
    with open('chart.png', 'wb') as f:
        f.write(image_data)

asyncio.run(example())
```

### Cliente JavaScript
```javascript
const MCPClient = require('mcp-client');

async function example() {
    const client = new MCPClient('http://localhost:8000');
    
    // Listar tablas
    const tables = await client.callTool('list_available_tables', {});
    console.log('Tablas:', tables.tables);
    
    // Ejecutar consulta
    const result = await client.callTool('query_database', {
        sql_query: 'SELECT * FROM productos LIMIT 5'
    });
    console.log('Resultados:', result.results);
    
    // Generar gráfico
    const plot = await client.callTool('generate_plot_from_query', {
        sql_query: 'SELECT categoria, COUNT(*) as cantidad FROM productos GROUP BY categoria',
        plot_config_json: JSON.stringify({
            plot_type: 'bar',
            x_column: 'categoria',
            y_column: 'cantidad'
        })
    });
    
    // Guardar imagen
    const fs = require('fs');
    const imageBuffer = Buffer.from(plot.image_base64, 'base64');
    fs.writeFileSync('chart.png', imageBuffer);
}

example().catch(console.error);
```

## Soporte y Documentación Adicional

### Documentación Relacionada
- [Guía de Usuario](USER_GUIDE.md)
- [Guía de Despliegue](DEPLOYMENT_GUIDE.md)
- [Arquitectura del Sistema](ARCHITECTURE.md)

### Soporte Técnico
- **Logs del servidor**: `/app/logs/mcp_server.log`
- **Validación del sistema**: `python tests/validate_system.py`
- **Métricas en tiempo real**: Recurso `monitoring://metrics`

### Actualizaciones de API
Las actualizaciones de la API se documentan en el [CHANGELOG.md](../CHANGELOG.md) y se notifican a través de los recursos de monitoreo del sistema.
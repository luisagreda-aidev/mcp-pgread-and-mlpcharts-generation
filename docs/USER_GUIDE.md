# Guía de Usuario - Servidor MCP PostgreSQL

## Introducción

El Servidor MCP PostgreSQL es una herramienta que permite a los Modelos de Lenguaje (LLMs) acceder de forma segura a bases de datos PostgreSQL y generar visualizaciones dinámicas. Esta guía te ayudará a usar todas las funcionalidades disponibles.

## Primeros Pasos

### Verificar Instalación

Antes de comenzar, verifica que el servidor esté funcionando correctamente:

```bash
# Verificar estado del servidor
python tests/validate_system.py

# Ejecutar tests básicos
pytest tests/test_basic_functionality.py -v
```

### Conectar a la Base de Datos

El servidor se conecta automáticamente usando la configuración en `.env`:

```bash
# Verificar conexión
python -c "
import asyncio
from src.mcp_server import db_config, Database

async def test():
    pool = await Database.create_pool(db_config)
    db = Database(pool)
    tables = await db.fetch_all_tables()
    print(f'Tablas disponibles: {tables}')
    await pool.close()

asyncio.run(test())
"
```

## Herramientas MCP Disponibles

### 1. `list_available_tables()`

Lista todas las tablas disponibles en la base de datos.

**Uso:**
```json
{
  "tool_name": "list_available_tables",
  "args": {}
}
```

**Respuesta:**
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

**Ejemplo práctico:**
- Úsala al inicio para explorar qué datos están disponibles
- Ideal para entender la estructura de la base de datos

### 2. `get_table_columns(table_name)`

Obtiene información detallada del esquema de una tabla específica.

**Uso:**
```json
{
  "tool_name": "get_table_columns",
  "args": {
    "table_name": "productos"
  }
}
```

**Respuesta:**
```json
{
  "columns": [
    {
      "column_name": "id",
      "data_type": "integer",
      "is_nullable": "NO",
      "column_default": "nextval('productos_id_seq'::regclass)"
    },
    {
      "column_name": "nombre",
      "data_type": "character varying",
      "is_nullable": "NO",
      "character_maximum_length": 100
    },
    {
      "column_name": "precio",
      "data_type": "numeric",
      "is_nullable": "YES",
      "numeric_precision": 10,
      "numeric_scale": 2
    }
  ]
}
```

**Ejemplo práctico:**
- Úsala antes de escribir consultas para conocer los tipos de datos
- Ayuda a entender qué columnas están disponibles para análisis

### 3. `query_database(sql_query)`

Ejecuta consultas SQL de solo lectura en la base de datos.

**Uso:**
```json
{
  "tool_name": "query_database",
  "args": {
    "sql_query": "SELECT categoria, COUNT(*) as cantidad FROM productos GROUP BY categoria"
  }
}
```

**Respuesta:**
```json
{
  "results": [
    {"categoria": "Electrónicos", "cantidad": 25},
    {"categoria": "Ropa", "cantidad": 18},
    {"categoria": "Hogar", "cantidad": 12}
  ],
  "row_count": 3,
  "execution_time": 0.045
}
```

**Consultas de ejemplo:**

```sql
-- Productos más vendidos
SELECT p.nombre, SUM(v.cantidad) as total_vendido
FROM productos p
JOIN ventas v ON p.id = v.producto_id
GROUP BY p.nombre
ORDER BY total_vendido DESC
LIMIT 10;

-- Ventas por mes
SELECT DATE_TRUNC('month', fecha_venta) as mes,
       SUM(total) as ventas_mensuales
FROM ventas
GROUP BY mes
ORDER BY mes;

-- Análisis de usuarios activos
SELECT DATE(ultimo_acceso) as fecha,
       COUNT(*) as usuarios_activos
FROM usuarios
WHERE ultimo_acceso >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY fecha
ORDER BY fecha;
```

### 4. `generate_plot_from_query(sql_query, plot_config_json)`

Genera gráficos dinámicos a partir de consultas SQL.

**Uso:**
```json
{
  "tool_name": "generate_plot_from_query",
  "args": {
    "sql_query": "SELECT categoria, COUNT(*) as cantidad FROM productos GROUP BY categoria",
    "plot_config_json": "{\"plot_type\": \"bar\", \"x_column\": \"categoria\", \"y_column\": \"cantidad\", \"title\": \"Productos por Categoría\"}"
  }
}
```

**Respuesta:**
```json
{
  "image_base64": "iVBORw0KGgoAAAANSUhEUgAAAoAAAAHgCAYAAAA...",
  "plot_type": "bar",
  "data_points": 3,
  "generation_time": 1.23
}
```

## Tipos de Gráficos Disponibles

### Gráficos Básicos

#### 1. Gráfico de Barras (`bar`)

```json
{
  "plot_type": "bar",
  "x_column": "categoria",
  "y_column": "cantidad",
  "title": "Ventas por Categoría",
  "color": "skyblue",
  "x_label": "Categoría",
  "y_label": "Cantidad"
}
```

**Ideal para:**
- Comparar cantidades entre categorías
- Mostrar rankings
- Datos categóricos

#### 2. Gráfico de Líneas (`line`)

```json
{
  "plot_type": "line",
  "x_column": "fecha",
  "y_column": "ventas",
  "title": "Evolución de Ventas",
  "color": "blue",
  "marker": "o",
  "grid": true
}
```

**Ideal para:**
- Series temporales
- Tendencias a lo largo del tiempo
- Datos continuos

#### 3. Gráfico de Dispersión (`scatter`)

```json
{
  "plot_type": "scatter",
  "x_column": "precio",
  "y_column": "ventas",
  "title": "Relación Precio vs Ventas",
  "color": "red",
  "alpha": 0.7
}
```

**Ideal para:**
- Correlaciones entre variables
- Identificar patrones
- Análisis de relaciones

#### 4. Histograma (`hist`)

```json
{
  "plot_type": "hist",
  "x_column": "precio",
  "title": "Distribución de Precios",
  "bins": 20,
  "color": "green",
  "alpha": 0.7
}
```

**Ideal para:**
- Distribuciones de datos
- Frecuencias
- Análisis estadístico

#### 5. Gráfico de Pastel (`pie`)

```json
{
  "plot_type": "pie",
  "x_column": "categoria",
  "y_column": "porcentaje",
  "title": "Distribución Porcentual",
  "autopct": "%1.1f%%"
}
```

**Ideal para:**
- Proporciones
- Partes de un todo
- Porcentajes

### Gráficos Avanzados

#### 6. Múltiples Líneas (`multiline`)

```json
{
  "plot_type": "multiline",
  "x_column": "fecha",
  "y_column": "ventas",
  "group_column": "region",
  "title": "Ventas por Región",
  "marker": "o",
  "grid": true
}
```

**Ideal para:**
- Comparar múltiples series
- Datos agrupados por categoría
- Análisis comparativo

#### 7. Barras Apiladas (`stackedbar`)

```json
{
  "plot_type": "stackedbar",
  "x_column": "mes",
  "y_column": "ventas",
  "group_column": "categoria",
  "title": "Ventas Mensuales por Categoría"
}
```

**Ideal para:**
- Composición de totales
- Contribución de cada parte
- Datos categóricos apilados

#### 8. Gráfico con Barras de Error (`errorbar`)

```json
{
  "plot_type": "errorbar",
  "x_column": "tratamiento",
  "y_column": "media",
  "error_column": "desviacion",
  "title": "Resultados con Intervalos de Confianza",
  "marker": "o"
}
```

**Ideal para:**
- Datos con incertidumbre
- Intervalos de confianza
- Análisis estadístico

#### 9. Violin Plot (`violin`)

```json
{
  "plot_type": "violin",
  "x_column": "valores",
  "y_column": "medidas",
  "group_column": "grupo",
  "title": "Distribución por Grupos"
}
```

**Ideal para:**
- Distribuciones complejas
- Comparar distribuciones
- Análisis estadístico avanzado

#### 10. Hexbin Plot (`hexbin`)

```json
{
  "plot_type": "hexbin",
  "x_column": "variable_x",
  "y_column": "variable_y",
  "title": "Densidad de Puntos",
  "gridsize": 20
}
```

**Ideal para:**
- Grandes datasets
- Densidad de puntos
- Visualización de concentraciones

## Recursos MCP Disponibles

### 1. `db_overview://tables`

Proporciona una visión general de todas las tablas disponibles.

**Uso:**
```
Recurso: db_overview://tables
```

**Contenido:**
- Lista de tablas con descripciones
- Número de filas por tabla
- Información de esquema básica

### 2. `db_schema://table/{table_name}`

Información detallada del esquema de una tabla específica.

**Uso:**
```
Recurso: db_schema://table/productos
```

**Contenido:**
- Esquema completo de columnas
- Información de índices
- Restricciones y relaciones
- Consultas de ejemplo

### 3. `db_statistics://overview`

Estadísticas generales de la base de datos.

**Uso:**
```
Recurso: db_statistics://overview
```

**Contenido:**
- Información de versión PostgreSQL
- Tamaño total de la base de datos
- Métricas de conexiones
- Top tablas por tamaño

### 4. `plot_examples://configurations`

Ejemplos de configuraciones de gráficos.

**Uso:**
```
Recurso: plot_examples://configurations
```

**Contenido:**
- Ejemplos para cada tipo de gráfico
- Configuraciones JSON completas
- Casos de uso recomendados

### 5. `monitoring://metrics`

Métricas de monitoreo en tiempo real.

**Uso:**
```
Recurso: monitoring://metrics
```

**Contenido:**
- Estado del sistema
- Métricas de performance
- Tiempos de respuesta
- Alertas activas

### 6. `monitoring://alerts`

Alertas activas del sistema.

**Uso:**
```
Recurso: monitoring://alerts
```

**Contenido:**
- Alertas por nivel de severidad
- Detalles de diagnóstico
- Recomendaciones de acción

## Casos de Uso Comunes

### Análisis de Ventas

```sql
-- 1. Obtener datos de ventas mensuales
SELECT 
    DATE_TRUNC('month', fecha_venta) as mes,
    SUM(total) as ventas_totales,
    COUNT(*) as numero_transacciones
FROM ventas 
WHERE fecha_venta >= '2024-01-01'
GROUP BY mes 
ORDER BY mes;
```

```json
{
  "plot_type": "line",
  "x_column": "mes",
  "y_column": "ventas_totales",
  "title": "Evolución de Ventas Mensuales",
  "color": "blue",
  "marker": "o",
  "grid": true,
  "x_label": "Mes",
  "y_label": "Ventas ($)"
}
```

### Análisis de Productos

```sql
-- 2. Top productos por ventas
SELECT 
    p.nombre,
    p.categoria,
    SUM(v.cantidad * v.precio_unitario) as ingresos_totales
FROM productos p
JOIN ventas v ON p.id = v.producto_id
GROUP BY p.id, p.nombre, p.categoria
ORDER BY ingresos_totales DESC
LIMIT 15;
```

```json
{
  "plot_type": "bar",
  "x_column": "nombre",
  "y_column": "ingresos_totales",
  "title": "Top 15 Productos por Ingresos",
  "color": "green",
  "rotation": 45
}
```

### Análisis de Usuarios

```sql
-- 3. Actividad de usuarios por día
SELECT 
    DATE(ultimo_acceso) as fecha,
    COUNT(*) as usuarios_activos
FROM usuarios
WHERE ultimo_acceso >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY fecha
ORDER BY fecha;
```

```json
{
  "plot_type": "area",
  "x_column": "fecha",
  "y_column": "usuarios_activos",
  "title": "Usuarios Activos Diarios (Últimos 30 días)",
  "color": "purple",
  "alpha": 0.7
}
```

### Análisis Comparativo

```sql
-- 4. Ventas por región y categoría
SELECT 
    r.nombre as region,
    p.categoria,
    SUM(v.total) as ventas
FROM ventas v
JOIN productos p ON v.producto_id = p.id
JOIN usuarios u ON v.usuario_id = u.id
JOIN regiones r ON u.region_id = r.id
GROUP BY r.nombre, p.categoria
ORDER BY r.nombre, ventas DESC;
```

```json
{
  "plot_type": "stackedbar",
  "x_column": "region",
  "y_column": "ventas",
  "group_column": "categoria",
  "title": "Ventas por Región y Categoría",
  "alpha": 0.8
}
```

## Mejores Prácticas

### Consultas SQL Eficientes

1. **Usa LIMIT para exploración:**
```sql
SELECT * FROM tabla_grande LIMIT 100;
```

2. **Filtra datos apropiadamente:**
```sql
SELECT * FROM ventas 
WHERE fecha_venta >= '2024-01-01' 
AND fecha_venta < '2024-02-01';
```

3. **Usa agregaciones para resúmenes:**
```sql
SELECT categoria, COUNT(*), AVG(precio)
FROM productos 
GROUP BY categoria;
```

### Configuración de Gráficos

1. **Títulos descriptivos:**
```json
{
  "title": "Ventas Mensuales - Enero a Diciembre 2024",
  "x_label": "Mes",
  "y_label": "Ventas (USD)"
}
```

2. **Colores apropiados:**
```json
{
  "color": "steelblue",
  "alpha": 0.8
}
```

3. **Configuración de grid:**
```json
{
  "grid": true,
  "grid_alpha": 0.3
}
```

### Manejo de Datos

1. **Verifica tipos de datos:**
- Usa `get_table_columns()` antes de consultar
- Asegúrate de que las columnas existan

2. **Maneja valores nulos:**
```sql
SELECT 
    categoria,
    COUNT(*) as total,
    COUNT(precio) as con_precio
FROM productos 
GROUP BY categoria;
```

3. **Usa alias descriptivos:**
```sql
SELECT 
    DATE_TRUNC('month', fecha) as mes,
    SUM(total) as ventas_mensuales
FROM ventas 
GROUP BY mes;
```

## Solución de Problemas

### Errores Comunes

#### Error: "Tabla no encontrada"
```bash
# Verificar tablas disponibles
Herramienta: list_available_tables
```

#### Error: "Columna no existe"
```bash
# Verificar esquema de tabla
Herramienta: get_table_columns
Args: {"table_name": "nombre_tabla"}
```

#### Error: "Consulta SQL no válida"
- Solo se permiten consultas SELECT
- No se permiten operaciones DML (INSERT, UPDATE, DELETE)
- No se permiten operaciones DDL (CREATE, DROP, ALTER)

#### Error: "Configuración de gráfico inválida"
```json
{
  "plot_type": "bar",  // Requerido
  "x_column": "categoria",  // Requerido
  "y_column": "cantidad"  // Requerido para la mayoría de tipos
}
```

### Verificación del Sistema

```bash
# Verificar estado general
python tests/validate_system.py

# Verificar métricas
Recurso: monitoring://metrics

# Verificar alertas
Recurso: monitoring://alerts
```

### Contacto y Soporte

Para problemas técnicos:

1. **Verificar logs:**
```bash
tail -f logs/mcp_server.log
```

2. **Ejecutar diagnósticos:**
```bash
python run_tests.py
```

3. **Consultar documentación:**
- `ARCHITECTURE.md` - Arquitectura del sistema
- `DEPLOYMENT_GUIDE.md` - Guía de despliegue
- `DEVELOPMENT_STATUS_UPDATED.md` - Estado del desarrollo

Esta guía te proporciona todo lo necesario para usar eficientemente el Servidor MCP PostgreSQL y aprovechar al máximo sus capacidades de análisis y visualización de datos.
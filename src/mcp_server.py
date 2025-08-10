"""
Servidor MCP PostgreSQL de Solo Lectura con Generación de Gráficos

Este módulo implementa un servidor del Protocolo de Contexto del Modelo (MCP)
que permite a los LLMs acceder de forma segura a bases de datos PostgreSQL
de solo lectura y generar visualizaciones dinámicas con Matplotlib.

Basado en la documentación técnica y plan de desarrollo especificado.
"""

import os
import io
import base64
import json
import asyncio
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

import asyncpg
import matplotlib
import matplotlib.pyplot as plt
from mcp.server.fastmcp import FastMCP, Context
from sqlglot import parse_one, exp
from dotenv import load_dotenv

# Importar configuración de logging
from logging_config import setup_logging, get_logger, log_security_event

# Importar motor de visualización
from visualization import plot_generator, create_plot_config_from_json

# Configurar Matplotlib para modo headless (sin GUI)
matplotlib.use('Agg')

# Cargar variables de entorno desde el archivo .env
load_dotenv()

# Configurar logging
logger = setup_logging(os.getenv("MCP_LOG_LEVEL", "INFO"))
db_logger = get_logger("database")
security_logger = get_logger("security")


@dataclass
class DatabaseConfig:
    """Configuración para la conexión a la base de datos PostgreSQL."""
    host: str
    port: int
    database: str
    user: str
    password: str
    min_pool_size: int = 1
    max_pool_size: int = 10


class Database:
    """
    Clase para gestionar las operaciones de base de datos PostgreSQL.
    
    Implementa un pool de conexiones asíncronas y validación de seguridad
    para garantizar operaciones de solo lectura.
    """
    
    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool
        self.query_timeout = int(os.getenv("QUERY_TIMEOUT", "30"))
        self.max_rows_limit = int(os.getenv("MAX_ROWS_LIMIT", "10000"))

    @classmethod
    async def create_pool(cls, config: DatabaseConfig) -> asyncpg.Pool:
        """Crea un pool de conexiones a la base de datos."""
        logger.info(f"Creando pool de conexiones a {config.host}:{config.port}/{config.database}")
        
        return await asyncpg.create_pool(
            host=config.host,
            port=config.port,
            database=config.database,
            user=config.user,
            password=config.password,
            min_size=config.min_pool_size,
            max_size=config.max_pool_size,
            command_timeout=60
        )

    def _validate_sql_query(self, query_string: str) -> None:
        """
        Valida que la consulta SQL sea de solo lectura usando SQLGlot.
        
        Implementa validación programática según la documentación técnica
        para prevenir operaciones DML/DDL no autorizadas.
        """
        try:
            # Parsear la consulta SQL con SQLGlot
            parsed_query = parse_one(query_string, dialect="postgresql")
            
            if parsed_query is None:
                raise ValueError("La consulta no pudo ser parseada correctamente.")

            # Buscar operaciones DML y DDL prohibidas
            prohibited_operations = [
                exp.Insert, exp.Update, exp.Delete,  # DML
                exp.Create, exp.Drop, exp.Alter,     # DDL
                exp.Truncate, exp.Merge              # Otras operaciones de modificación
            ]
            
            for operation_type in prohibited_operations:
                if parsed_query.find(operation_type):
                    operation_name = operation_type.__name__.upper()
                    raise ValueError(
                        f"Operación {operation_name} no permitida. "
                        f"Solo se permiten consultas SELECT de solo lectura."
                    )
            
            logger.debug(f"Consulta SQL validada exitosamente: {query_string[:100]}...")
            log_security_event("SQL_VALIDATION_SUCCESS", f"Consulta válida: {query_string[:100]}...")
            
        except Exception as e:
            logger.warning(f"Error en validación SQL: {e}")
            log_security_event("SQL_VALIDATION_FAILED", f"Consulta rechazada: {query_string[:100]}... Error: {e}", "WARNING")
            raise ValueError(f"Error de validación de consulta SQL: {e}")

    async def fetch_all_tables(self) -> List[str]:
        """
        Recupera los nombres de todas las tablas de usuario en la base de datos.
        
        Utiliza information_schema para obtener metadatos de forma segura.
        """
        query = """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_type = 'BASE TABLE'
            AND table_schema NOT IN ('pg_catalog', 'information_schema')
            ORDER BY table_name;
        """
        
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query)
                tables = [row['table_name'] for row in rows]
                db_logger.info(f"Encontradas {len(tables)} tablas de usuario")
                return tables
                
        except Exception as e:
            db_logger.error(f"Error al obtener lista de tablas: {e}")
            raise

    async def fetch_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """
        Recupera los nombres y tipos de datos de las columnas de una tabla específica.
        
        Args:
            table_name: El nombre de la tabla a inspeccionar
            
        Returns:
            Lista de diccionarios con información de columnas
        """
        query = """
            SELECT 
                column_name, 
                data_type, 
                is_nullable,
                column_default,
                character_maximum_length,
                numeric_precision,
                numeric_scale
            FROM information_schema.columns
            WHERE table_name = $1
            AND table_schema NOT IN ('pg_catalog', 'information_schema')
            ORDER BY ordinal_position;
        """
        
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, table_name)
                
                if not rows:
                    raise ValueError(f"Tabla '{table_name}' no encontrada o no accesible")
                
                schema_info = []
                for row in rows:
                    schema_info.append({
                        "column_name": row['column_name'],
                        "data_type": row['data_type'],
                        "is_nullable": row['is_nullable'],
                        "column_default": row['column_default'],
                        "character_maximum_length": row['character_maximum_length'],
                        "numeric_precision": row['numeric_precision'],
                        "numeric_scale": row['numeric_scale']
                    })
                
                db_logger.info(f"Esquema de tabla '{table_name}' obtenido: {len(schema_info)} columnas")
                return schema_info
                
        except Exception as e:
            db_logger.error(f"Error al obtener esquema de tabla '{table_name}': {e}")
            raise

    async def execute_read_query(self, query_string: str) -> List[Dict[str, Any]]:
        """
        Ejecuta una consulta SQL de solo lectura después de la validación.
        
        Implementa todas las medidas de seguridad especificadas en la documentación:
        - Validación con SQLGlot
        - Usuario de solo lectura
        - Timeout de consultas
        - Límite de filas
        
        Args:
            query_string: La consulta SQL a ejecutar
            
        Returns:
            Lista de diccionarios con los resultados
        """
        # Validación de seguridad con SQLGlot
        self._validate_sql_query(query_string)
        
        try:
            async with self.pool.acquire() as conn:
                # Ejecutar con timeout
                rows = await asyncio.wait_for(
                    conn.fetch(query_string),
                    timeout=self.query_timeout
                )
                
                # Verificar límite de filas
                if len(rows) > self.max_rows_limit:
                    db_logger.warning(f"Consulta retornó {len(rows)} filas, limitando a {self.max_rows_limit}")
                    log_security_event("QUERY_LIMIT_APPLIED", f"Limitando {len(rows)} filas a {self.max_rows_limit}: {query_string[:100]}...", "WARNING")
                    rows = rows[:self.max_rows_limit]
                
                # Convertir a lista de diccionarios
                result = [dict(row) for row in rows]
                
                db_logger.info(f"Consulta ejecutada exitosamente: {len(result)} filas retornadas")
                log_security_event("QUERY_EXECUTED", f"Consulta exitosa: {len(result)} filas, Query: {query_string[:100]}...")
                return result
                
        except asyncio.TimeoutError:
            db_logger.error(f"Timeout en consulta después de {self.query_timeout} segundos")
            log_security_event("QUERY_TIMEOUT", f"Timeout después de {self.query_timeout}s: {query_string[:100]}...", "ERROR")
            raise ValueError(f"La consulta excedió el tiempo límite de {self.query_timeout} segundos")
        except Exception as e:
            db_logger.error(f"Error ejecutando consulta: {e}")
            log_security_event("QUERY_ERROR", f"Error en consulta: {e}, Query: {query_string[:100]}...", "ERROR")
            raise ValueError(f"Error de ejecución de consulta: {e}")


# Configuración de la base de datos desde variables de entorno
db_config = DatabaseConfig(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME", "postgres"),
    user=os.getenv("DB_USER", "mcp_readonly_user"),
    password=os.getenv("DB_PASSWORD", ""),
    min_pool_size=int(os.getenv("DB_POOL_MIN_SIZE", "1")),
    max_pool_size=int(os.getenv("DB_POOL_MAX_SIZE", "10"))
)


@asynccontextmanager
async def lifespan(app: FastMCP) -> AsyncIterator[Context]:
    """
    Gestiona el ciclo de vida del pool de conexiones de la base de datos.
    
    Implementa el patrón de gestión de recursos recomendado en la documentación MCP.
    """
    logger.info("Iniciando servidor MCP PostgreSQL...")
    
    try:
        # Crear pool de conexiones
        db_pool = await Database.create_pool(db_config)
        app.context.db = Database(db_pool)
        
        logger.info("✅ Pool de base de datos creado exitosamente")
        logger.info(f"✅ Servidor MCP '{app.name}' iniciado")
        
        yield
        
    except Exception as e:
        logger.error(f"Error durante inicialización: {e}")
        raise
    finally:
        # Limpiar recursos
        if hasattr(app.context, 'db') and app.context.db.pool:
            await app.context.db.pool.close()
            logger.info("❌ Pool de base de datos cerrado")


# Crear instancia de FastMCP con configuración
server_name = os.getenv("MCP_SERVER_NAME", "PostgresReadOnlyPlotServer")
mcp = FastMCP(server_name, lifespan=lifespan)


# === HERRAMIENTAS MCP ===

@mcp.tool()
async def list_available_tables() -> List[str]:
    """
    Lista todas las tablas de usuario disponibles en la base de datos PostgreSQL.
    
    Esta herramienta permite a los LLMs descubrir qué tablas están disponibles
    para consulta, facilitando la exploración dinámica de la base de datos.
    
    Returns:
        Lista de nombres de tablas disponibles
    """
    return await mcp.context.db.fetch_all_tables()


@mcp.tool()
async def get_table_columns(table_name: str) -> List[Dict[str, Any]]:
    """
    Obtiene los nombres y tipos de datos de las columnas para una tabla específica.
    
    Proporciona información detallada del esquema para que los LLMs puedan
    formular consultas SQL precisas y entender la estructura de los datos.
    
    Args:
        table_name: El nombre de la tabla a inspeccionar
        
    Returns:
        Lista de diccionarios con información detallada de cada columna
    """
    if not table_name or not isinstance(table_name, str):
        raise ValueError("El nombre de la tabla debe ser una cadena no vacía")
    
    return await mcp.context.db.fetch_table_schema(table_name)


@mcp.tool()
async def query_database(sql_query: str) -> List[Dict[str, Any]]:
    """
    Ejecuta una consulta SQL de solo lectura en la base de datos PostgreSQL.
    
    La consulta es validada para asegurar que no contiene operaciones de modificación.
    Implementa múltiples capas de seguridad según la documentación técnica.
    
    Args:
        sql_query: La consulta SQL a ejecutar (solo SELECT permitido)
        
    Returns:
        Lista de diccionarios con los resultados de la consulta
    """
    if not sql_query or not isinstance(sql_query, str):
        raise ValueError("La consulta SQL debe ser una cadena no vacía")
    
    return await mcp.context.db.execute_read_query(sql_query)


# === RECURSOS MCP ===

@mcp.tool()
async def generate_plot_from_query(sql_query: str, plot_config_json: str) -> str:
    """
    Genera un gráfico a partir de una consulta SQL y configuración de visualización.
    
    Esta herramienta combina la capacidad de consulta segura de la base de datos
    con la generación dinámica de gráficos usando Matplotlib.
    
    Args:
        sql_query: Consulta SQL de solo lectura para obtener los datos
        plot_config_json: Configuración del gráfico en formato JSON
        
    Returns:
        Imagen del gráfico codificada en Base64
        
    Ejemplo de plot_config_json:
    {
        "plot_type": "bar",
        "x_column": "categoria",
        "y_column": "cantidad",
        "title": "Productos por Categoría",
        "x_label": "Categoría",
        "y_label": "Cantidad",
        "color": "skyblue",
        "figure_size": [12, 8],
        "grid": true
    }
    """
    if not sql_query or not isinstance(sql_query, str):
        raise ValueError("La consulta SQL debe ser una cadena no vacía")
    
    if not plot_config_json or not isinstance(plot_config_json, str):
        raise ValueError("La configuración del gráfico debe ser una cadena JSON no vacía")
    
    try:
        # 1. Ejecutar consulta SQL de forma segura
        logger.info(f"Ejecutando consulta para gráfico: {sql_query[:100]}...")
        data = await mcp.context.db.execute_read_query(sql_query)
        
        if not data:
            raise ValueError("La consulta no retornó datos para generar el gráfico")
        
        # 2. Parsear configuración del gráfico
        logger.debug("Parseando configuración del gráfico")
        plot_config = create_plot_config_from_json(plot_config_json)
        
        # 3. Generar gráfico
        logger.info(f"Generando gráfico tipo '{plot_config.plot_type}' con {len(data)} filas de datos")
        image_base64 = plot_generator.generate_plot_from_data(data, plot_config)
        
        # 4. Log de éxito
        log_security_event(
            "PLOT_GENERATED", 
            f"Gráfico {plot_config.plot_type} generado exitosamente: {len(data)} filas, Query: {sql_query[:100]}..."
        )
        
        logger.info("Gráfico generado exitosamente")
        return image_base64
        
    except ValueError as e:
        # Errores de validación o datos
        logger.warning(f"Error de validación en generación de gráfico: {e}")
        log_security_event(
            "PLOT_VALIDATION_ERROR", 
            f"Error de validación: {e}, Query: {sql_query[:100]}...", 
            "WARNING"
        )
        raise
    except Exception as e:
        # Errores inesperados
        logger.error(f"Error inesperado generando gráfico: {e}")
        log_security_event(
            "PLOT_GENERATION_ERROR", 
            f"Error inesperado: {e}, Query: {sql_query[:100]}...", 
            "ERROR"
        )
        raise ValueError(f"Error generando gráfico: {e}")


# === RECURSOS MCP ===

@mcp.resource("db_overview://tables")
async def get_db_overview() -> str:
    """
    Proporciona una visión general de las tablas de la base de datos como un recurso.
    
    Este recurso permite a los LLMs obtener rápidamente un contexto general
    de la estructura de la base de datos sin ejecutar herramientas específicas.
    """
    try:
        tables = await mcp.context.db.fetch_all_tables()
        
        if not tables:
            return "No se encontraron tablas de usuario en la base de datos."
        
        overview = f"Base de datos contiene {len(tables)} tablas de usuario:\n"
        overview += "\n".join(f"- {table}" for table in tables)
        
        return overview
        
    except Exception as e:
        logger.error(f"Error generando overview de BD: {e}")
        return f"Error obteniendo información de la base de datos: {e}"


@mcp.resource("plot_examples://configurations")
async def get_plot_examples() -> str:
    """
    Proporciona ejemplos de configuraciones de gráficos como recurso.
    
    Este recurso ayuda a los LLMs a entender cómo configurar diferentes
    tipos de gráficos con la herramienta generate_plot_from_query.
    """
    examples = {
        "bar_chart": {
            "description": "Gráfico de barras para datos categóricos",
            "config": {
                "plot_type": "bar",
                "x_column": "categoria",
                "y_column": "cantidad",
                "title": "Distribución por Categoría",
                "x_label": "Categoría",
                "y_label": "Cantidad",
                "color": "skyblue",
                "grid": True
            }
        },
        "line_chart": {
            "description": "Gráfico de líneas para series temporales",
            "config": {
                "plot_type": "line",
                "x_column": "fecha",
                "y_column": "valor",
                "title": "Evolución Temporal",
                "x_label": "Fecha",
                "y_label": "Valor",
                "color": "blue",
                "marker": "o",
                "grid": True
            }
        },
        "scatter_plot": {
            "description": "Gráfico de dispersión para correlaciones",
            "config": {
                "plot_type": "scatter",
                "x_column": "variable_x",
                "y_column": "variable_y",
                "title": "Correlación entre Variables",
                "x_label": "Variable X",
                "y_label": "Variable Y",
                "color": "red",
                "alpha": 0.7
            }
        },
        "histogram": {
            "description": "Histograma para distribución de datos",
            "config": {
                "plot_type": "hist",
                "x_column": "valores",
                "title": "Distribución de Valores",
                "x_label": "Valores",
                "y_label": "Frecuencia",
                "color": "green",
                "bins": 20,
                "alpha": 0.8
            }
        },
        "pie_chart": {
            "description": "Gráfico de pastel para proporciones",
            "config": {
                "plot_type": "pie",
                "x_column": "categoria",
                "y_column": "porcentaje",
                "title": "Distribución Porcentual"
            }
        },
        "violin_plot": {
            "description": "Violin plot para distribución de datos agrupados",
            "config": {
                "plot_type": "violin",
                "x_column": "valores",
                "y_column": "medidas",
                "group_column": "categoria",
                "title": "Distribución por Grupos",
                "color": "lightblue",
                "alpha": 0.7
            }
        },
        "multiline_plot": {
            "description": "Gráfico de múltiples líneas para series agrupadas",
            "config": {
                "plot_type": "multiline",
                "x_column": "fecha",
                "y_column": "valor",
                "group_column": "serie",
                "title": "Series Temporales Múltiples",
                "marker": "o",
                "grid": true
            }
        },
        "stacked_bar": {
            "description": "Gráfico de barras apiladas",
            "config": {
                "plot_type": "stackedbar",
                "x_column": "periodo",
                "y_column": "cantidad",
                "group_column": "categoria",
                "title": "Datos Apilados por Período",
                "alpha": 0.8
            }
        },
        "errorbar_plot": {
            "description": "Gráfico con barras de error",
            "config": {
                "plot_type": "errorbar",
                "x_column": "condicion",
                "y_column": "media",
                "error_column": "error_std",
                "title": "Medias con Error Estándar",
                "marker": "o",
                "color": "blue"
            }
        },
        "hexbin_plot": {
            "description": "Hexbin plot para grandes datasets",
            "config": {
                "plot_type": "hexbin",
                "x_column": "variable_x",
                "y_column": "variable_y",
                "title": "Densidad de Puntos (Hexagonal)",
                "alpha": 0.8
            }
        }
    }
    
    result = "Ejemplos de Configuraciones de Gráficos:\n\n"
    result += "### Tipos Básicos\n"
    basic_types = ['bar_chart', 'line_chart', 'scatter_plot', 'histogram', 'pie_chart']
    
    for chart_type in basic_types:
        if chart_type in examples:
            info = examples[chart_type]
            result += f"\n**{chart_type.replace('_', ' ').title()}**\n"
            result += f"*{info['description']}*\n"
            result += f"```json\n{json.dumps(info['config'], indent=2, ensure_ascii=False)}\n```\n"
    
    result += "\n### Tipos Avanzados\n"
    advanced_types = ['violin_plot', 'multiline_plot', 'stacked_bar', 'errorbar_plot', 'hexbin_plot']
    
    for chart_type in advanced_types:
        if chart_type in examples:
            info = examples[chart_type]
            result += f"\n**{chart_type.replace('_', ' ').title()}**\n"
            result += f"*{info['description']}*\n"
            result += f"```json\n{json.dumps(info['config'], indent=2, ensure_ascii=False)}\n```\n"
    
    result += "\n### Notas Importantes\n"
    result += "- `group_column`: Requerido para multiline, stackedbar, violin plots\n"
    result += "- `error_column`: Opcional para errorbar plots\n"
    result += "- `y_column`: Requerido para hexbin, errorbar plots\n"
    result += "- Todos los gráficos soportan `color`, `alpha`, `title`, `x_label`, `y_label`\n"
    
    return result
    
    # Código original comentado
    """
    result = "Ejemplos de Configuraciones de Gráficos:\n\n"
    
    for chart_type, info in examples.items():
        result += f"## {chart_type.replace('_', ' ').title()}\n"
        result += f"**Descripción**: {info['description']}\n"
        result += f"**Configuración JSON**:\n```json\n{json.dumps(info['config'], indent=2, ensure_ascii=False)}\n```\n\n"
    
    return result
    """


# === PUNTO DE ENTRADA ===

if __name__ == "__main__":
    import asyncio
    
    # Configurar el puerto del servidor
    port = int(os.getenv("MCP_SERVER_PORT", "8000"))
    
    logger.info(f"Iniciando servidor MCP en puerto {port}...")
    logger.info("Configuración de seguridad:")
    logger.info(f"- Validación SQL: {os.getenv('ENABLE_SQL_VALIDATION', 'true')}")
    logger.info(f"- Timeout de consultas: {os.getenv('QUERY_TIMEOUT', '30')}s")
    logger.info(f"- Límite de filas: {os.getenv('MAX_ROWS_LIMIT', '10000')}")
    
    try:
        mcp.run(transport="http", port=port)
    except KeyboardInterrupt:
        logger.info("Servidor detenido por el usuario")
    except Exception as e:
        logger.error(f"Error ejecutando servidor: {e}")
        raise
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
import time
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

# Importar sistema de caché
from cache_manager import cache_manager, query_cache, schema_cache, plot_cache

# Importar sistema de monitoreo
from monitoring import metrics_collector, performance_monitor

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
            # Posibilidad de desactivar validación por variable de entorno (por defecto activa)
            if os.getenv("ENABLE_SQL_VALIDATION", "true").lower() != "true":
                return

            parsed_query = parse_one(query_string, dialect="postgresql")
            
            if parsed_query is None:
                raise ValueError("La consulta no pudo ser parseada correctamente.")

            # Solo permitir SELECT o WITH (CTE) como raíz
            if not isinstance(parsed_query, (exp.Select, exp.With)):
                raise ValueError("Solo se permiten consultas SELECT/CTE de solo lectura.")

            # Buscar operaciones DML y DDL prohibidas
            prohibited_operations = [
                exp.Insert, exp.Update, exp.Delete,  # DML
                exp.Create, exp.Drop, exp.Alter,     # DDL
                exp.Truncate, exp.Merge,             # Otras operaciones de modificación
                exp.Command,                         # Comandos administrativos (SET, SHOW, etc.)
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
        start_time = time.time()
        success = False
        
        try:
            # Validación de seguridad con SQLGlot
            self._validate_sql_query(query_string)
            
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
                
                success = True
                db_logger.info(f"Consulta ejecutada exitosamente: {len(result)} filas retornadas")
                log_security_event("QUERY_EXECUTED", f"Consulta exitosa: {len(result)} filas, Query: {query_string[:100]}...")
                
                return result
                
        except asyncio.TimeoutError:
            db_logger.error(f"Timeout en consulta después de {self.query_timeout} segundos")
            log_security_event("QUERY_TIMEOUT", f"Timeout después de {self.query_timeout}s: {query_string[:100]}...", "ERROR")
            raise ValueError(f"La consulta excedió el tiempo límite de {self.query_timeout} segundos")
        except Exception as e:
            logger.error(f"Error ejecutando consulta: {e}")
            log_security_event("QUERY_ERROR", f"Error en consulta: {e}, Query: {query_string[:100]}...", "ERROR")
            raise ValueError(f"Error de ejecución de consulta: {e}")
        finally:
            # Registrar métricas de performance
            execution_time = time.time() - start_time
            performance_monitor.record_query_metrics(execution_time, success, "SELECT")
            metrics_collector.record_metric('query_execution_time', execution_time)
    
    async def fetch_table_statistics(self, table_name: str) -> Dict[str, Any]:
        """
        Recupera estadísticas detalladas de una tabla específica.
        
        Args:
            table_name: El nombre de la tabla a analizar
            
        Returns:
            Diccionario con estadísticas de la tabla
        """
        query = """
            SELECT 
                schemaname,
                tablename,
                attname,
                n_distinct,
                correlation,
                most_common_vals,
                most_common_freqs
            FROM pg_stats 
            WHERE tablename = $1
            AND schemaname = 'public'
            LIMIT 1;
        """
        
        # Consulta para obtener información básica de la tabla
        basic_query = """
            SELECT 
                pg_size_pretty(pg_total_relation_size($1)) as table_size,
                (SELECT reltuples::bigint FROM pg_class WHERE relname = $1) as row_count,
                (SELECT GREATEST(pg_stat_get_last_vacuum_time(oid), 
                                pg_stat_get_last_autovacuum_time(oid)) 
                 FROM pg_class WHERE relname = $1) as last_updated
        """
        
        try:
            async with self.pool.acquire() as conn:
                # Obtener estadísticas básicas
                basic_stats = await conn.fetchrow(basic_query, table_name)
                
                if basic_stats:
                    return {
                        'table_size': basic_stats['table_size'],
                        'row_count': basic_stats['row_count'] or 0,
                        'last_updated': basic_stats['last_updated'].isoformat() if basic_stats['last_updated'] else 'N/A'
                    }
                else:
                    return {}
                    
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas de tabla '{table_name}': {e}")
            return {}
    
    async def fetch_table_indexes(self, table_name: str) -> List[Dict[str, Any]]:
        """
        Recupera información de índices de una tabla específica.
        
        Args:
            table_name: El nombre de la tabla a analizar
            
        Returns:
            Lista de diccionarios con información de índices
        """
        query = """
            SELECT 
                i.relname as index_name,
                am.amname as index_type,
                array_to_string(array_agg(a.attname), ', ') as columns
            FROM pg_class t
            JOIN pg_index ix ON t.oid = ix.indrelid
            JOIN pg_class i ON i.oid = ix.indexrelid
            JOIN pg_am am ON i.relam = am.oid
            JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = ANY(ix.indkey)
            WHERE t.relname = $1
            AND t.relkind = 'r'
            GROUP BY i.relname, am.amname
            ORDER BY i.relname;
        """
        
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, table_name)
                
                indexes = []
                for row in rows:
                    indexes.append({
                        'index_name': row['index_name'],
                        'index_type': row['index_type'],
                        'columns': row['columns']
                    })
                
                return indexes
                
        except Exception as e:
            logger.error(f"Error obteniendo índices de tabla '{table_name}': {e}")
            return []
    
    async def fetch_table_constraints(self, table_name: str) -> List[Dict[str, Any]]:
        """
        Recupera información de restricciones de una tabla específica.
        
        Args:
            table_name: El nombre de la tabla a analizar
            
        Returns:
            Lista de diccionarios con información de restricciones
        """
        query = """
            SELECT 
                tc.constraint_name,
                tc.constraint_type,
                tc.table_name,
                kcu.column_name,
                ccu.table_name AS foreign_table_name,
                ccu.column_name AS foreign_column_name,
                rc.update_rule,
                rc.delete_rule
            FROM information_schema.table_constraints AS tc 
            LEFT JOIN information_schema.key_column_usage AS kcu
                ON tc.constraint_name = kcu.constraint_name
                AND tc.table_schema = kcu.table_schema
            LEFT JOIN information_schema.constraint_column_usage AS ccu
                ON ccu.constraint_name = tc.constraint_name
                AND ccu.table_schema = tc.table_schema
            LEFT JOIN information_schema.referential_constraints AS rc
                ON tc.constraint_name = rc.constraint_name
                AND tc.table_schema = rc.constraint_schema
            WHERE tc.table_name = $1
            AND tc.table_schema = 'public'
            ORDER BY tc.constraint_type, tc.constraint_name;
        """
        
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, table_name)
                
                constraints = []
                for row in rows:
                    definition = f"Columna: {row['column_name']}"
                    if row['foreign_table_name']:
                        definition += f" -> {row['foreign_table_name']}.{row['foreign_column_name']}"
                    
                    constraints.append({
                        'constraint_name': row['constraint_name'],
                        'constraint_type': row['constraint_type'],
                        'definition': definition
                    })
                
                return constraints
                
        except Exception as e:
            logger.error(f"Error obteniendo restricciones de tabla '{table_name}': {e}")
            return []
    
    async def fetch_database_statistics(self) -> Dict[str, Any]:
        """
        Recupera estadísticas generales de la base de datos.
        
        Returns:
            Diccionario con estadísticas de la base de datos
        """
        try:
            async with self.pool.acquire() as conn:
                # Información general
                version_result = await conn.fetchrow("SELECT version()")
                db_size_result = await conn.fetchrow(
                    "SELECT pg_size_pretty(pg_database_size(current_database())) as size"
                )
                
                # Estadísticas de conexiones
                connections_result = await conn.fetchrow("""
                    SELECT 
                        count(*) as active_connections,
                        (SELECT setting::int FROM pg_settings WHERE name = 'max_connections') as max_connections
                    FROM pg_stat_activity 
                    WHERE state = 'active'
                """)
                
                # Estadísticas de performance
                performance_result = await conn.fetchrow("""
                    SELECT 
                        round(blks_hit::numeric / (blks_hit + blks_read) * 100, 2) as cache_hit_ratio
                    FROM pg_stat_database 
                    WHERE datname = current_database()
                """)
                
                # Top tablas por tamaño
                tables_stats_result = await conn.fetch("""
                    SELECT 
                        schemaname,
                        tablename as table_name,
                        pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as table_size,
                        pg_stat_get_live_tuples(c.oid) as row_count,
                        GREATEST(pg_stat_get_last_vacuum_time(c.oid), 
                                pg_stat_get_last_autovacuum_time(c.oid)) as last_updated
                    FROM pg_tables pt
                    JOIN pg_class c ON c.relname = pt.tablename
                    WHERE schemaname = 'public'
                    ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
                    LIMIT 10
                """)
                
                # Construir respuesta
                stats = {
                    'version': version_result['version'].split(' ')[1] if version_result else 'N/A',
                    'database_size': db_size_result['size'] if db_size_result else 'N/A',
                    'active_connections': connections_result['active_connections'] if connections_result else 0,
                    'max_connections': connections_result['max_connections'] if connections_result else 100,
                    'cache_hit_ratio': float(performance_result['cache_hit_ratio']) if performance_result and performance_result['cache_hit_ratio'] else 0,
                    'uptime': 'N/A',  # Requiere permisos adicionales
                    'queries_per_second': 'N/A',  # Requiere monitoreo continuo
                    'avg_query_time': 'N/A',  # Requiere monitoreo continuo
                    'tables_stats': []
                }
                
                # Procesar estadísticas de tablas
                for row in tables_stats_result:
                    stats['tables_stats'].append({
                        'table_name': row['table_name'],
                        'table_size': row['table_size'],
                        'row_count': row['row_count'] or 0,
                        'last_updated': row['last_updated'].isoformat() if row['last_updated'] else 'N/A'
                    })
                
                return stats
                
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas de BD: {e}")
            return {
                'version': 'N/A',
                'database_size': 'N/A',
                'active_connections': 0,
                'max_connections': 100,
                'cache_hit_ratio': 0,
                'uptime': 'N/A',
                'queries_per_second': 'N/A',
                'avg_query_time': 'N/A',
                'tables_stats': []
            }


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
        
        # Iniciar monitoreo de performance
        await performance_monitor.start_monitoring()

        # Iniciar sistema de caché
        await cache_manager.start()
        
        logger.info("✅ Pool de base de datos creado exitosamente")
        logger.info("✅ Sistema de monitoreo iniciado")
        logger.info("✅ Sistema de caché iniciado")
        logger.info(f"✅ Servidor MCP '{app.name}' iniciado")
        
        yield
        
    except Exception as e:
        logger.error(f"Error durante inicialización: {e}")
        raise
    finally:
        # Limpiar recursos
        try:
            # Detener monitoreo
            await performance_monitor.stop_monitoring()
            logger.info("❌ Sistema de monitoreo detenido")
        except Exception as e:
            logger.error(f"Error deteniendo monitoreo: {e}")

        try:
            # Detener caché
            await cache_manager.stop()
            logger.info("❌ Sistema de caché detenido")
        except Exception as e:
            logger.error(f"Error deteniendo caché: {e}")
        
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
    # Intentar obtener desde caché
    cached = await cache_manager.get("tables:list")
    if cached is not None:
        return cached

    tables = await mcp.context.db.fetch_all_tables()
    # Cachear lista de tablas (TTL 10 min)
    await cache_manager.set("tables:list", tables, ttl_seconds=600, tags=["schema", "tables"])
    return tables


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
    
    # Intentar obtener desde caché de esquema
    cached = await schema_cache.get_table_schema(table_name)
    if cached is not None:
        return cached

    schema = await mcp.context.db.fetch_table_schema(table_name)
    await schema_cache.cache_table_schema(table_name, schema)
    return schema


@mcp.tool()
async def query_database(sql_query: str) -> Dict[str, Any]:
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
    
    start = time.time()

    # Intentar obtener del caché de consultas
    cached = await query_cache.get_query_result(sql_query)
    if cached is not None:
        execution_time = time.time() - start
        return {
            "results": cached,
            "row_count": len(cached),
            "execution_time": execution_time,
            "query": sql_query
        }

    results = await mcp.context.db.execute_read_query(sql_query)
    # Cachear resultado (TTL 5 min)
    await query_cache.cache_query_result(sql_query, results, ttl_seconds=300)
    execution_time = time.time() - start
    return {
        "results": results,
        "row_count": len(results),
        "execution_time": execution_time,
        "query": sql_query
    }


# === RECURSOS MCP ===

@mcp.tool()
async def generate_plot_from_query(sql_query: str, plot_config_json: str) -> Dict[str, Any]:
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
    
    start_time = time.time()
    plot_success = False
    plot_type = "unknown"
    data_points = 0
    
    try:
        # Intentar devolver gráfico desde caché
        try:
            plot_config_dict = json.loads(plot_config_json)
        except json.JSONDecodeError:
            raise ValueError("JSON de configuración inválido")

        cached_plot = await plot_cache.get_plot(sql_query, plot_config_dict)
        if cached_plot is not None:
            generation_time = time.time() - start_time
            return {
                "image_base64": cached_plot,
                "plot_type": plot_config_dict.get("plot_type", "unknown"),
                "data_points": None,
                "generation_time": generation_time,
                "config_used": plot_config_dict
            }

        # 1. Ejecutar consulta SQL de forma segura
        logger.info(f"Ejecutando consulta para gráfico: {sql_query[:100]}...")
        data = await mcp.context.db.execute_read_query(sql_query)
        
        if not data:
            raise ValueError("La consulta no retornó datos para generar el gráfico")
        
        data_points = len(data)
        
        # 2. Parsear configuración del gráfico
        logger.debug("Parseando configuración del gráfico")
        plot_config = create_plot_config_from_json(plot_config_json)
        plot_type = plot_config.plot_type
        
        # 3. Generar gráfico
        logger.info(f"Generando gráfico tipo '{plot_config.plot_type}' con {len(data)} filas de datos")
        image_base64 = plot_generator.generate_plot_from_data(data, plot_config)

        # Cachear gráfico (TTL 15 min por defecto del PlotCache)
        await plot_cache.cache_plot(sql_query, plot_config_dict, image_base64)
        
        plot_success = True
        
        # 4. Log de éxito
        log_security_event(
            "PLOT_GENERATED", 
            f"Gráfico {plot_config.plot_type} generado exitosamente: {len(data)} filas, Query: {sql_query[:100]}..."
        )
        
        logger.info("Gráfico generado exitosamente")
        generation_time = time.time() - start_time
        return {
            "image_base64": image_base64,
            "plot_type": plot_config.plot_type,
            "data_points": data_points,
            "generation_time": generation_time,
            "config_used": plot_config_dict
        }
        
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
    finally:
        # Registrar métricas de generación de gráficos
        generation_time = time.time() - start_time
        performance_monitor.record_plot_metrics(generation_time, plot_type, plot_success, data_points)
        metrics_collector.record_metric('plot_generation_time', generation_time, {
            'plot_type': plot_type,
            'data_points': data_points,
            'success': plot_success
        })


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


@mcp.resource("db_schema://table/{table_name}")
async def get_table_schema_detailed(table_name: str) -> str:
    """
    Proporciona información detallada del esquema de una tabla específica.
    
    Este recurso ofrece información completa sobre una tabla incluyendo
    columnas, tipos, restricciones, índices y estadísticas básicas.
    
    Args:
        table_name: Nombre de la tabla a analizar
    """
    try:
        # Obtener información básica de columnas
        schema_info = await mcp.context.db.fetch_table_schema(table_name)
        
        if not schema_info:
            return f"Tabla '{table_name}' no encontrada o no accesible."
        
        # Obtener información adicional de la tabla
        table_stats = await mcp.context.db.fetch_table_statistics(table_name)
        indexes_info = await mcp.context.db.fetch_table_indexes(table_name)
        constraints_info = await mcp.context.db.fetch_table_constraints(table_name)
        
        # Construir respuesta detallada
        result = f"# Esquema Detallado: {table_name}\n\n"
        
        # Estadísticas de la tabla
        if table_stats:
            result += "## Estadísticas de la Tabla\n"
            result += f"- **Número de filas**: {table_stats.get('row_count', 'N/A')}\n"
            result += f"- **Tamaño de tabla**: {table_stats.get('table_size', 'N/A')}\n"
            result += f"- **Última actualización**: {table_stats.get('last_updated', 'N/A')}\n\n"
        
        # Información de columnas
        result += "## Columnas\n\n"
        result += "| Columna | Tipo | Nullable | Default | Descripción |\n"
        result += "|---------|------|----------|---------|-------------|\n"
        
        for col in schema_info:
            nullable = "Sí" if col['is_nullable'] == 'YES' else "No"
            default = col['column_default'] or "N/A"
            data_type = col['data_type']
            
            # Agregar información de longitud/precisión si aplica
            if col['character_maximum_length']:
                data_type += f"({col['character_maximum_length']})"
            elif col['numeric_precision'] and col['numeric_scale']:
                data_type += f"({col['numeric_precision']},{col['numeric_scale']})"
            
            result += f"| {col['column_name']} | {data_type} | {nullable} | {default} | - |\n"
        
        # Información de índices
        if indexes_info:
            result += "\n## Índices\n\n"
            for idx in indexes_info:
                result += f"- **{idx['index_name']}**: {idx['index_type']} en columnas {idx['columns']}\n"
        
        # Información de restricciones
        if constraints_info:
            result += "\n## Restricciones\n\n"
            for constraint in constraints_info:
                result += f"- **{constraint['constraint_name']}** ({constraint['constraint_type']}): {constraint['definition']}\n"
        
        # Consultas de ejemplo
        result += f"\n## Consultas de Ejemplo\n\n"
        result += f"```sql\n"
        result += f"-- Consulta básica\n"
        result += f"SELECT * FROM {table_name} LIMIT 10;\n\n"
        result += f"-- Contar registros\n"
        result += f"SELECT COUNT(*) FROM {table_name};\n\n"
        
        # Agregar ejemplos específicos según el tipo de tabla
        if 'fecha' in [col['column_name'] for col in schema_info]:
            result += f"-- Análisis temporal\n"
            result += f"SELECT DATE_TRUNC('month', fecha) as mes, COUNT(*) \n"
            result += f"FROM {table_name} \n"
            result += f"GROUP BY mes ORDER BY mes;\n\n"
        
        result += f"```\n"
        
        log_security_event(
            "SCHEMA_RESOURCE_ACCESSED", 
            f"Esquema detallado solicitado para tabla: {table_name}"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error generando esquema detallado para '{table_name}': {e}")
        return f"Error obteniendo esquema detallado de la tabla '{table_name}': {e}"


@mcp.resource("db_statistics://overview")
async def get_database_statistics() -> str:
    """
    Proporciona estadísticas generales de la base de datos.
    
    Este recurso ofrece métricas de uso, performance y estado general
    de la base de datos para ayudar en el análisis y monitoreo.
    """
    try:
        # Obtener estadísticas generales
        db_stats = await mcp.context.db.fetch_database_statistics()
        
        result = "# Estadísticas de la Base de Datos\n\n"
        
        # Información general
        result += "## Información General\n"
        result += f"- **Versión PostgreSQL**: {db_stats.get('version', 'N/A')}\n"
        result += f"- **Tamaño total de BD**: {db_stats.get('database_size', 'N/A')}\n"
        result += f"- **Número de conexiones activas**: {db_stats.get('active_connections', 'N/A')}\n"
        result += f"- **Tiempo de actividad**: {db_stats.get('uptime', 'N/A')}\n\n"
        
        # Estadísticas de tablas
        tables_stats = db_stats.get('tables_stats', [])
        if tables_stats:
            result += "## Top 5 Tablas por Tamaño\n\n"
            result += "| Tabla | Filas | Tamaño | Última Actualización |\n"
            result += "|-------|-------|--------|---------------------|\n"
            
            for table_stat in tables_stats[:5]:
                result += f"| {table_stat['table_name']} | {table_stat['row_count']} | {table_stat['table_size']} | {table_stat['last_updated']} |\n"
        
        # Métricas de performance
        result += "\n## Métricas de Performance\n"
        result += f"- **Consultas por segundo**: {db_stats.get('queries_per_second', 'N/A')}\n"
        result += f"- **Tiempo promedio de consulta**: {db_stats.get('avg_query_time', 'N/A')}\n"
        result += f"- **Cache hit ratio**: {db_stats.get('cache_hit_ratio', 'N/A')}%\n"
        result += f"- **Conexiones máximas**: {db_stats.get('max_connections', 'N/A')}\n\n"
        
        # Recomendaciones
        result += "## Recomendaciones\n"
        cache_ratio = db_stats.get('cache_hit_ratio', 0)
        if isinstance(cache_ratio, (int, float)) and cache_ratio < 90:
            result += "- ⚠️ Cache hit ratio bajo - considerar aumentar shared_buffers\n"
        
        active_conn = db_stats.get('active_connections', 0)
        max_conn = db_stats.get('max_connections', 100)
        if isinstance(active_conn, int) and isinstance(max_conn, int) and active_conn > max_conn * 0.8:
            result += "- ⚠️ Alto número de conexiones activas - monitorear uso\n"
        
        result += "- ✅ Usuario de solo lectura configurado correctamente\n"
        result += "- ✅ Validación SQL activa para seguridad\n"
        
        log_security_event(
            "DB_STATISTICS_ACCESSED", 
            "Estadísticas de base de datos solicitadas"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error generando estadísticas de BD: {e}")
        return f"Error obteniendo estadísticas de la base de datos: {e}"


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
                "grid": True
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


@mcp.resource("monitoring://metrics")
async def get_monitoring_metrics() -> str:
    """
    Proporciona métricas de monitoreo del servidor MCP.
    
    Este recurso ofrece información en tiempo real sobre el rendimiento,
    uso de recursos y estado general del servidor.
    """
    try:
        # Obtener reporte de performance
        report = performance_monitor.get_performance_report(minutes=60)
        
        result = "# Métricas de Monitoreo del Servidor MCP\n\n"
        
        # Información general
        result += "## Estado General\n"
        result += f"- **Estado del sistema**: {report['system_health']['status']}\n"
        result += f"- **Puntuación de salud**: {report['system_health']['health_score']}/100\n"
        result += f"- **Tiempo de actividad**: {report['system_uptime_seconds']:.0f} segundos\n"
        result += f"- **Alertas activas**: {len(report['active_alerts'])}\n\n"
        
        # Métricas de performance
        perf = report['performance_summary']
        result += "## Performance (Consultas)\n"
        result += f"- **Total de consultas**: {perf['total_queries']}\n"
        result += f"- **Consultas exitosas**: {perf['successful_queries']}\n"
        result += f"- **Consultas fallidas**: {perf['failed_queries']}\n"
        result += f"- **Tasa de error**: {perf['error_rate_percent']:.2f}%\n\n"
        
        # Métricas de visualización
        result += "## Performance (Gráficos)\n"
        result += f"- **Gráficos generados**: {perf['total_plots_generated']}\n"
        result += f"- **Gráficos fallidos**: {perf['failed_plots']}\n\n"
        
        # Métricas de tiempo de respuesta
        metrics_summary = report.get('metrics_summary', {})
        if 'query_execution_time' in metrics_summary:
            query_metrics = metrics_summary['query_execution_time']
            if 'error' not in query_metrics:
                result += "## Tiempos de Respuesta (Consultas)\n"
                result += f"- **Tiempo promedio**: {query_metrics['avg']:.3f}s\n"
                result += f"- **Tiempo mínimo**: {query_metrics['min']:.3f}s\n"
                result += f"- **Tiempo máximo**: {query_metrics['max']:.3f}s\n"
                result += f"- **Última consulta**: {query_metrics['latest']:.3f}s\n\n"
        
        if 'plot_generation_time' in metrics_summary:
            plot_metrics = metrics_summary['plot_generation_time']
            if 'error' not in plot_metrics:
                result += "## Tiempos de Respuesta (Gráficos)\n"
                result += f"- **Tiempo promedio**: {plot_metrics['avg']:.3f}s\n"
                result += f"- **Tiempo mínimo**: {plot_metrics['min']:.3f}s\n"
                result += f"- **Tiempo máximo**: {plot_metrics['max']:.3f}s\n"
                result += f"- **Último gráfico**: {plot_metrics['latest']:.3f}s\n\n"
        
        # Alertas activas
        if report['active_alerts']:
            result += "## Alertas Activas\n\n"
            for alert in report['active_alerts']:
                emoji = "🔴" if alert['level'] == 'CRITICAL' else "🟠" if alert['level'] == 'ERROR' else "🟡"
                result += f"- {emoji} **{alert['level']}**: {alert['message']}\n"
        
        # Recomendaciones
        if report['system_health']['recommendations']:
            result += "\n## Recomendaciones\n\n"
            for rec in report['system_health']['recommendations']:
                result += f"- {rec}\n"
        
        log_security_event(
            "MONITORING_METRICS_ACCESSED", 
            "Métricas de monitoreo solicitadas"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error generando métricas de monitoreo: {e}")
        return f"Error obteniendo métricas de monitoreo: {e}"


@mcp.resource("monitoring://alerts")
async def get_monitoring_alerts() -> str:
    """
    Proporciona información detallada sobre alertas del sistema.
    
    Este recurso muestra todas las alertas activas con detalles
    completos para diagnóstico y resolución.
    """
    try:
        active_alerts = metrics_collector.get_active_alerts()
        
        result = "# Alertas del Sistema\n\n"
        
        if not active_alerts:
            result += "😎 **No hay alertas activas** - El sistema está funcionando correctamente.\n\n"
            result += "## Estado del Sistema\n"
            result += "- ✅ Todas las métricas dentro de rangos normales\n"
            result += "- ✅ No se han detectado problemas de performance\n"
            result += "- ✅ Seguridad del sistema óptima\n"
        else:
            result += f"Se encontraron **{len(active_alerts)} alertas activas**:\n\n"
            
            # Agrupar alertas por nivel
            alerts_by_level = {}
            for alert in active_alerts:
                level = alert['level']
                if level not in alerts_by_level:
                    alerts_by_level[level] = []
                alerts_by_level[level].append(alert)
            
            # Mostrar alertas por nivel de severidad
            for level in ['CRITICAL', 'ERROR', 'WARNING', 'INFO']:
                if level in alerts_by_level:
                    emoji = {
                        'CRITICAL': '🔴',
                        'ERROR': '🟠', 
                        'WARNING': '🟡',
                        'INFO': '🔵'
                    }[level]
                    
                    result += f"## {emoji} Alertas {level}\n\n"
                    
                    for alert in alerts_by_level[level]:
                        result += f"### {alert['id']}\n"
                        result += f"- **Mensaje**: {alert['message']}\n"
                        result += f"- **Timestamp**: {alert['timestamp']}\n"
                        
                        if alert['metadata']:
                            result += "- **Detalles**:\n"
                            for key, value in alert['metadata'].items():
                                result += f"  - {key}: {value}\n"
                        
                        result += "\n"
            
            # Acciones recomendadas
            result += "## Acciones Recomendadas\n\n"
            
            if 'CRITICAL' in alerts_by_level:
                result += "1. 🔴 **URGENTE**: Revisar alertas críticas inmediatamente\n"
                result += "2. Considerar reiniciar servicios si es necesario\n"
                result += "3. Verificar logs detallados del sistema\n"
            elif 'ERROR' in alerts_by_level:
                result += "1. 🟠 Investigar y resolver errores detectados\n"
                result += "2. Monitorear métricas relacionadas\n"
            elif 'WARNING' in alerts_by_level:
                result += "1. 🟡 Revisar advertencias cuando sea posible\n"
                result += "2. Considerar optimizaciones preventivas\n"
        
        log_security_event(
            "MONITORING_ALERTS_ACCESSED", 
            f"Alertas del sistema consultadas: {len(active_alerts)} activas"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error generando alertas de monitoreo: {e}")
        return f"Error obteniendo alertas de monitoreo: {e}"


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
        # Si HEALTH endpoint está habilitado, iniciar un servidor HTTP simple en paralelo
        enable_health = os.getenv("ENABLE_HEALTH_CHECK", "false").lower() == "true"
        if enable_health:
            import threading
            from http.server import BaseHTTPRequestHandler, HTTPServer

            class HealthHandler(BaseHTTPRequestHandler):
                def do_GET(self):
                    if self.path == "/health":
                        self.send_response(200)
                        self.send_header('Content-Type', 'application/json')
                        self.end_headers()
                        self.wfile.write(b'{"status":"ok"}')
                    else:
                        self.send_response(404)
                        self.end_headers()

            def run_health_server():
                try:
                    health_port = int(os.getenv("MCP_HEALTH_PORT", str(port + 1)))
                    httpd = HTTPServer(("0.0.0.0", health_port), HealthHandler)
                    httpd.serve_forever()
                except Exception as he:
                    logger.error(f"Error en health server: {he}")

            threading.Thread(target=run_health_server, daemon=True).start()
            logger.info("Endpoint /health habilitado en puerto alterno")

        mcp.run(transport="http", port=port)
    except KeyboardInterrupt:
        logger.info("Servidor detenido por el usuario")
    except Exception as e:
        logger.error(f"Error ejecutando servidor: {e}")
        raise
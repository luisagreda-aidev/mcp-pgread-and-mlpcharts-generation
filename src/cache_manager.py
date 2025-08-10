"""
Sistema de Cache Inteligente para el Servidor MCP PostgreSQL.

Este módulo implementa un sistema de cache multicapa para optimizar
el rendimiento del servidor MCP PostgreSQL.
"""

import asyncio
import hashlib
import json
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Entrada de cache con metadatos."""
    
    key: str
    value: Any
    created_at: datetime
    expires_at: Optional[datetime]
    access_count: int = 0
    last_accessed: Optional[datetime] = None
    size_bytes: int = 0
    tags: List[str] = None
    
    def __post_init__(self):
        """Inicializar valores por defecto."""
        if self.tags is None:
            self.tags = []
        if self.last_accessed is None:
            self.last_accessed = self.created_at
        
        # Calcular tamaño aproximado
        if self.size_bytes == 0:
            self.size_bytes = self._calculate_size()
    
    def _calculate_size(self) -> int:
        """Calcular tamaño aproximado de la entrada."""
        try:
            if isinstance(self.value, str):
                return len(self.value.encode('utf-8'))
            elif isinstance(self.value, (dict, list)):
                return len(json.dumps(self.value).encode('utf-8'))
            else:
                return len(str(self.value).encode('utf-8'))
        except Exception:
            return 1024  # Tamaño por defecto
    
    def is_expired(self) -> bool:
        """Verificar si la entrada ha expirado."""
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at
    
    def touch(self):
        """Actualizar tiempo de último acceso y contador."""
        self.last_accessed = datetime.now()
        self.access_count += 1


class CacheManager:
    """Gestor de cache inteligente con múltiples estrategias."""
    
    def __init__(
        self,
        max_size_mb: int = 100,
        default_ttl_seconds: int = 3600,
        cleanup_interval_seconds: int = 300
    ):
        """
        Inicializar el gestor de cache.
        
        Args:
            max_size_mb: Tamaño máximo del cache en MB
            default_ttl_seconds: TTL por defecto en segundos
            cleanup_interval_seconds: Intervalo de limpieza en segundos
        """
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.default_ttl = default_ttl_seconds
        self.cleanup_interval = cleanup_interval_seconds
        
        self._cache: Dict[str, CacheEntry] = {}
        self._size_bytes = 0
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        
        # Configuración de estrategias
        self.eviction_strategy = "lru"  # lru, lfu, ttl
        self.compression_enabled = True
        
        # Task de limpieza
        self._cleanup_task: Optional[asyncio.Task] = None
        self._running = False
    
    async def start(self):
        """Iniciar el gestor de cache."""
        if self._running:
            return
        
        self._running = True
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("Cache manager iniciado")
    
    async def stop(self):
        """Detener el gestor de cache."""
        self._running = False
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Cache manager detenido")
    
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """Generar clave de cache única."""
        # Crear string único basado en argumentos
        key_data = {
            'prefix': prefix,
            'args': args,
            'kwargs': sorted(kwargs.items()) if kwargs else {}
        }
        
        key_string = json.dumps(key_data, sort_keys=True, default=str)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        
        return f"{prefix}:{key_hash}"
    
    async def get(self, key: str) -> Optional[Any]:
        """Obtener valor del cache."""
        entry = self._cache.get(key)
        
        if entry is None:
            self._misses += 1
            return None
        
        if entry.is_expired():
            await self._remove_entry(key)
            self._misses += 1
            return None
        
        entry.touch()
        self._hits += 1
        
        logger.debug(f"Cache hit para clave: {key}")
        return entry.value
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: Optional[int] = None,
        tags: Optional[List[str]] = None
    ) -> bool:
        """Establecer valor en el cache."""
        if ttl_seconds is None:
            ttl_seconds = self.default_ttl
        
        expires_at = None
        if ttl_seconds > 0:
            expires_at = datetime.now() + timedelta(seconds=ttl_seconds)
        
        entry = CacheEntry(
            key=key,
            value=value,
            created_at=datetime.now(),
            expires_at=expires_at,
            tags=tags or []
        )
        
        # Verificar si necesitamos espacio
        if self._size_bytes + entry.size_bytes > self.max_size_bytes:
            await self._make_space(entry.size_bytes)
        
        # Remover entrada existente si existe
        if key in self._cache:
            await self._remove_entry(key)
        
        # Agregar nueva entrada
        self._cache[key] = entry
        self._size_bytes += entry.size_bytes
        
        logger.debug(f"Cache set para clave: {key}, tamaño: {entry.size_bytes} bytes")
        return True
    
    async def delete(self, key: str) -> bool:
        """Eliminar entrada del cache."""
        if key in self._cache:
            await self._remove_entry(key)
            return True
        return False
    
    async def clear(self):
        """Limpiar todo el cache."""
        self._cache.clear()
        self._size_bytes = 0
        logger.info("Cache limpiado completamente")
    
    async def clear_by_tags(self, tags: List[str]):
        """Limpiar entradas por tags."""
        keys_to_remove = []
        
        for key, entry in self._cache.items():
            if any(tag in entry.tags for tag in tags):
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            await self._remove_entry(key)
        
        logger.info(f"Limpiadas {len(keys_to_remove)} entradas por tags: {tags}")
    
    async def _remove_entry(self, key: str):
        """Remover entrada del cache."""
        if key in self._cache:
            entry = self._cache.pop(key)
            self._size_bytes -= entry.size_bytes
    
    async def _make_space(self, needed_bytes: int):
        """Hacer espacio en el cache usando estrategia de eviction."""
        if self.eviction_strategy == "lru":
            await self._evict_lru(needed_bytes)
        elif self.eviction_strategy == "lfu":
            await self._evict_lfu(needed_bytes)
        elif self.eviction_strategy == "ttl":
            await self._evict_ttl(needed_bytes)
    
    async def _evict_lru(self, needed_bytes: int):
        """Eviction por Least Recently Used."""
        # Ordenar por último acceso
        entries = sorted(
            self._cache.items(),
            key=lambda x: x[1].last_accessed or x[1].created_at
        )
        
        freed_bytes = 0
        for key, entry in entries:
            if freed_bytes >= needed_bytes:
                break
            
            freed_bytes += entry.size_bytes
            await self._remove_entry(key)
            self._evictions += 1
    
    async def _evict_lfu(self, needed_bytes: int):
        """Eviction por Least Frequently Used."""
        # Ordenar por frecuencia de acceso
        entries = sorted(
            self._cache.items(),
            key=lambda x: x[1].access_count
        )
        
        freed_bytes = 0
        for key, entry in entries:
            if freed_bytes >= needed_bytes:
                break
            
            freed_bytes += entry.size_bytes
            await self._remove_entry(key)
            self._evictions += 1
    
    async def _evict_ttl(self, needed_bytes: int):
        """Eviction por tiempo de vida."""
        # Ordenar por tiempo de expiración
        entries = sorted(
            self._cache.items(),
            key=lambda x: x[1].expires_at or datetime.max
        )
        
        freed_bytes = 0
        for key, entry in entries:
            if freed_bytes >= needed_bytes:
                break
            
            freed_bytes += entry.size_bytes
            await self._remove_entry(key)
            self._evictions += 1
    
    async def _cleanup_loop(self):
        """Loop de limpieza periódica."""
        while self._running:
            try:
                await asyncio.sleep(self.cleanup_interval)
                await self._cleanup_expired()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error en cleanup loop: {e}")
    
    async def _cleanup_expired(self):
        """Limpiar entradas expiradas."""
        expired_keys = []
        
        for key, entry in self._cache.items():
            if entry.is_expired():
                expired_keys.append(key)
        
        for key in expired_keys:
            await self._remove_entry(key)
        
        if expired_keys:
            logger.debug(f"Limpiadas {len(expired_keys)} entradas expiradas")
    
    def get_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas del cache."""
        total_requests = self._hits + self._misses
        hit_rate = (self._hits / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'entries': len(self._cache),
            'size_bytes': self._size_bytes,
            'size_mb': round(self._size_bytes / (1024 * 1024), 2),
            'max_size_mb': round(self.max_size_bytes / (1024 * 1024), 2),
            'usage_percent': round((self._size_bytes / self.max_size_bytes) * 100, 2),
            'hits': self._hits,
            'misses': self._misses,
            'hit_rate_percent': round(hit_rate, 2),
            'evictions': self._evictions,
            'eviction_strategy': self.eviction_strategy
        }


class QueryCache:
    """Cache especializado para consultas SQL."""
    
    def __init__(self, cache_manager: CacheManager):
        """Inicializar cache de consultas."""
        self.cache_manager = cache_manager
        self.query_ttl = 1800  # 30 minutos por defecto
    
    async def get_query_result(self, sql_query: str) -> Optional[List[Dict[str, Any]]]:
        """Obtener resultado de consulta del cache."""
        key = self.cache_manager._generate_key("query", sql_query)
        return await self.cache_manager.get(key)
    
    async def cache_query_result(
        self,
        sql_query: str,
        result: List[Dict[str, Any]],
        ttl_seconds: Optional[int] = None
    ):
        """Cachear resultado de consulta."""
        if ttl_seconds is None:
            ttl_seconds = self.query_ttl
        
        key = self.cache_manager._generate_key("query", sql_query)
        tags = ["query", "database"]
        
        await self.cache_manager.set(key, result, ttl_seconds, tags)
    
    async def invalidate_table_queries(self, table_name: str):
        """Invalidar consultas relacionadas con una tabla."""
        # En un sistema real, mantendríamos un índice de tabla -> consultas
        # Por simplicidad, limpiamos todas las consultas
        await self.cache_manager.clear_by_tags(["query"])


class SchemaCache:
    """Cache especializado para esquemas de tabla."""
    
    def __init__(self, cache_manager: CacheManager):
        """Inicializar cache de esquemas."""
        self.cache_manager = cache_manager
        self.schema_ttl = 3600  # 1 hora por defecto
    
    async def get_table_schema(self, table_name: str) -> Optional[List[Dict[str, Any]]]:
        """Obtener esquema de tabla del cache."""
        key = self.cache_manager._generate_key("schema", table_name)
        return await self.cache_manager.get(key)
    
    async def cache_table_schema(
        self,
        table_name: str,
        schema: List[Dict[str, Any]],
        ttl_seconds: Optional[int] = None
    ):
        """Cachear esquema de tabla."""
        if ttl_seconds is None:
            ttl_seconds = self.schema_ttl
        
        key = self.cache_manager._generate_key("schema", table_name)
        tags = ["schema", "database", f"table:{table_name}"]
        
        await self.cache_manager.set(key, schema, ttl_seconds, tags)
    
    async def invalidate_table_schema(self, table_name: str):
        """Invalidar cache de esquema de tabla."""
        await self.cache_manager.clear_by_tags([f"table:{table_name}"])


class PlotCache:
    """Cache especializado para gráficos generados."""
    
    def __init__(self, cache_manager: CacheManager):
        """Inicializar cache de gráficos."""
        self.cache_manager = cache_manager
        self.plot_ttl = 900  # 15 minutos por defecto
    
    async def get_plot(
        self,
        sql_query: str,
        plot_config: Dict[str, Any]
    ) -> Optional[str]:
        """Obtener gráfico del cache."""
        key = self.cache_manager._generate_key("plot", sql_query, plot_config)
        return await self.cache_manager.get(key)
    
    async def cache_plot(
        self,
        sql_query: str,
        plot_config: Dict[str, Any],
        image_base64: str,
        ttl_seconds: Optional[int] = None
    ):
        """Cachear gráfico generado."""
        if ttl_seconds is None:
            ttl_seconds = self.plot_ttl
        
        key = self.cache_manager._generate_key("plot", sql_query, plot_config)
        tags = ["plot", "visualization"]
        
        await self.cache_manager.set(key, image_base64, ttl_seconds, tags)


# Instancia global del cache manager
cache_manager = CacheManager()
query_cache = QueryCache(cache_manager)
schema_cache = SchemaCache(cache_manager)
plot_cache = PlotCache(cache_manager)
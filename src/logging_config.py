"""
Configuración de logging para el servidor MCP PostgreSQL.

Implementa logging estructurado según las especificaciones
de la documentación técnica.
"""

import os
import logging
import logging.handlers
from pathlib import Path
from typing import Optional


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
) -> logging.Logger:
    """
    Configura el sistema de logging para el servidor MCP.
    
    Args:
        log_level: Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Archivo de log (opcional, por defecto logs/mcp_server.log)
        max_bytes: Tamaño máximo del archivo de log antes de rotación
        backup_count: Número de archivos de backup a mantener
        
    Returns:
        Logger configurado
    """
    # Crear directorio de logs si no existe
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Archivo de log por defecto
    if log_file is None:
        log_file = log_dir / "mcp_server.log"
    
    # Configurar nivel de logging
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Formato de logging estructurado
    log_format = (
        "%(asctime)s - %(name)s - %(levelname)s - "
        "%(filename)s:%(lineno)d - %(funcName)s - %(message)s"
    )
    
    # Configurar logging básico
    logging.basicConfig(
        level=numeric_level,
        format=log_format,
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Obtener logger principal
    logger = logging.getLogger("mcp_server")
    logger.setLevel(numeric_level)
    
    # Limpiar handlers existentes
    logger.handlers.clear()
    
    # Handler para consola
    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)
    console_formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%H:%M:%S"
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # Handler para archivo con rotación
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setLevel(numeric_level)
    file_formatter = logging.Formatter(log_format)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    # Configurar loggers de librerías externas
    # Reducir verbosidad de asyncpg
    logging.getLogger("asyncpg").setLevel(logging.WARNING)
    
    # Reducir verbosidad de matplotlib
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    
    # Configurar logger de seguridad separado
    security_logger = logging.getLogger("mcp_server.security")
    security_handler = logging.handlers.RotatingFileHandler(
        log_dir / "security.log",
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    security_handler.setLevel(logging.INFO)
    security_formatter = logging.Formatter(
        "%(asctime)s - SECURITY - %(levelname)s - %(message)s"
    )
    security_handler.setFormatter(security_formatter)
    security_logger.addHandler(security_handler)
    security_logger.setLevel(logging.INFO)
    
    logger.info(f"Logging configurado - Nivel: {log_level}, Archivo: {log_file}")
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Obtiene un logger con el nombre especificado.
    
    Args:
        name: Nombre del logger
        
    Returns:
        Logger configurado
    """
    return logging.getLogger(f"mcp_server.{name}")


def log_security_event(event_type: str, details: str, level: str = "INFO"):
    """
    Registra un evento de seguridad en el log especializado.
    
    Args:
        event_type: Tipo de evento de seguridad
        details: Detalles del evento
        level: Nivel de logging
    """
    security_logger = logging.getLogger("mcp_server.security")
    
    log_method = getattr(security_logger, level.lower(), security_logger.info)
    log_method(f"{event_type}: {details}")


# Configurar logging al importar el módulo
if __name__ != "__main__":
    # Obtener configuración desde variables de entorno
    log_level = os.getenv("MCP_LOG_LEVEL", "INFO")
    setup_logging(log_level)
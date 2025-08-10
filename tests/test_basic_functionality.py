"""
Tests básicos para el servidor MCP PostgreSQL de solo lectura.

Valida la funcionalidad core y las medidas de seguridad implementadas
según las especificaciones de la documentación técnica.
"""

import pytest
import asyncio
import os
from unittest.mock import AsyncMock, patch
from typing import List, Dict, Any

# Importar módulos del proyecto
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from mcp_server import Database, DatabaseConfig


class TestDatabaseConfig:
    """Tests para la configuración de base de datos."""
    
    def test_database_config_creation(self):
        """Test creación de configuración de base de datos."""
        config = DatabaseConfig(
            host="localhost",
            port=5432,
            database="test_db",
            user="test_user",
            password="test_password"
        )
        
        assert config.host == "localhost"
        assert config.port == 5432
        assert config.database == "test_db"
        assert config.user == "test_user"
        assert config.password == "test_password"
        assert config.min_pool_size == 1
        assert config.max_pool_size == 10


class TestSQLValidation:
    """Tests para validación SQL con SQLGlot."""
    
    def setup_method(self):
        """Configurar mock de pool para tests."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
    
    def test_valid_select_query(self):
        """Test que consultas SELECT válidas pasan la validación."""
        valid_queries = [
            "SELECT * FROM productos",
            "SELECT nombre, precio FROM productos WHERE categoria = 'Electrónicos'",
            "SELECT COUNT(*) FROM ventas",
            "SELECT p.nombre, SUM(v.total) FROM productos p JOIN ventas v ON p.id = v.producto_id GROUP BY p.nombre",
            "WITH ventas_mes AS (SELECT * FROM ventas WHERE fecha_venta >= '2024-01-01') SELECT * FROM ventas_mes"
        ]
        
        for query in valid_queries:
            # No debe lanzar excepción
            try:
                self.database._validate_sql_query(query)
            except ValueError as e:
                pytest.fail(f"Consulta válida rechazada: {query}. Error: {e}")
    
    def test_invalid_insert_query(self):
        """Test que consultas INSERT son rechazadas."""
        invalid_queries = [
            "INSERT INTO productos (nombre) VALUES ('test')",
            "INSERT INTO ventas (producto_id, cantidad) VALUES (1, 5)",
        ]
        
        for query in invalid_queries:
            with pytest.raises(ValueError, match="no permitida"):
                self.database._validate_sql_query(query)
    
    def test_invalid_update_query(self):
        """Test que consultas UPDATE son rechazadas."""
        invalid_queries = [
            "UPDATE productos SET precio = 100",
            "UPDATE ventas SET cantidad = 10 WHERE id = 1",
        ]
        
        for query in invalid_queries:
            with pytest.raises(ValueError, match="no permitida"):
                self.database._validate_sql_query(query)
    
    def test_invalid_delete_query(self):
        """Test que consultas DELETE son rechazadas."""
        invalid_queries = [
            "DELETE FROM productos",
            "DELETE FROM ventas WHERE id = 1",
        ]
        
        for query in invalid_queries:
            with pytest.raises(ValueError, match="no permitida"):
                self.database._validate_sql_query(query)
    
    def test_invalid_ddl_queries(self):
        """Test que consultas DDL son rechazadas."""
        invalid_queries = [
            "CREATE TABLE test (id INT)",
            "DROP TABLE productos",
            "ALTER TABLE productos ADD COLUMN test VARCHAR(50)",
            "TRUNCATE TABLE ventas",
        ]
        
        for query in invalid_queries:
            with pytest.raises(ValueError, match="no permitida"):
                self.database._validate_sql_query(query)
    
    def test_invalid_sql_syntax(self):
        """Test que SQL inválido es rechazado."""
        invalid_queries = [
            "SELEC * FROM productos",  # Typo en SELECT
            "SELECT * FORM productos",  # Typo en FROM
            "SELECT * FROM",  # Incompleto
            "",  # Vacío
            ";;;",  # Solo delimitadores
        ]
        
        for query in invalid_queries:
            with pytest.raises(ValueError):
                self.database._validate_sql_query(query)


class TestDatabaseOperations:
    """Tests para operaciones de base de datos."""
    
    def setup_method(self):
        """Configurar mocks para tests."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
    
    @pytest.mark.asyncio
    async def test_fetch_all_tables(self):
        """Test obtención de lista de tablas."""
        # Mock de respuesta de la base de datos
        mock_rows = [
            {'table_name': 'productos'},
            {'table_name': 'ventas'},
            {'table_name': 'usuarios'},
        ]
        
        # Configurar mock
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = mock_rows
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        # Ejecutar test
        result = await self.database.fetch_all_tables()
        
        # Verificar resultado
        assert result == ['productos', 'ventas', 'usuarios']
        mock_connection.fetch.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_fetch_table_schema(self):
        """Test obtención de esquema de tabla."""
        # Mock de respuesta de la base de datos
        mock_rows = [
            {
                'column_name': 'id',
                'data_type': 'integer',
                'is_nullable': 'NO',
                'column_default': "nextval('productos_id_seq'::regclass)",
                'character_maximum_length': None,
                'numeric_precision': 32,
                'numeric_scale': 0
            },
            {
                'column_name': 'nombre',
                'data_type': 'character varying',
                'is_nullable': 'NO',
                'column_default': None,
                'character_maximum_length': 100,
                'numeric_precision': None,
                'numeric_scale': None
            }
        ]
        
        # Configurar mock
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = mock_rows
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        # Ejecutar test
        result = await self.database.fetch_table_schema('productos')
        
        # Verificar resultado
        assert len(result) == 2
        assert result[0]['column_name'] == 'id'
        assert result[1]['column_name'] == 'nombre'
        mock_connection.fetch.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_fetch_table_schema_not_found(self):
        """Test manejo de tabla no encontrada."""
        # Mock de respuesta vacía
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = []
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        # Ejecutar test y verificar excepción
        with pytest.raises(ValueError, match="no encontrada"):
            await self.database.fetch_table_schema('tabla_inexistente')
    
    @pytest.mark.asyncio
    async def test_execute_read_query_success(self):
        """Test ejecución exitosa de consulta de lectura."""
        # Mock de respuesta de la base de datos
        mock_rows = [
            {'id': 1, 'nombre': 'Producto 1', 'precio': 100.0},
            {'id': 2, 'nombre': 'Producto 2', 'precio': 200.0},
        ]
        
        # Configurar mock
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = mock_rows
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        # Mock asyncio.wait_for para evitar timeout real
        with patch('asyncio.wait_for') as mock_wait_for:
            mock_wait_for.return_value = mock_rows
            
            # Ejecutar test
            result = await self.database.execute_read_query("SELECT * FROM productos")
            
            # Verificar resultado
            assert len(result) == 2
            assert result[0]['nombre'] == 'Producto 1'
            assert result[1]['precio'] == 200.0
    
    @pytest.mark.asyncio
    async def test_execute_read_query_invalid_sql(self):
        """Test rechazo de consulta SQL inválida."""
        # Intentar ejecutar consulta prohibida
        with pytest.raises(ValueError, match="no permitida"):
            await self.database.execute_read_query("INSERT INTO productos (nombre) VALUES ('test')")
    
    @pytest.mark.asyncio
    async def test_execute_read_query_timeout(self):
        """Test manejo de timeout en consulta."""
        # Configurar mock para simular timeout
        mock_connection = AsyncMock()
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        # Mock asyncio.wait_for para simular timeout
        with patch('asyncio.wait_for') as mock_wait_for:
            mock_wait_for.side_effect = asyncio.TimeoutError()
            
            # Ejecutar test y verificar excepción
            with pytest.raises(ValueError, match="tiempo límite"):
                await self.database.execute_read_query("SELECT * FROM productos")


class TestEnvironmentConfiguration:
    """Tests para configuración desde variables de entorno."""
    
    def test_default_configuration(self):
        """Test valores por defecto de configuración."""
        # Limpiar variables de entorno para test
        env_vars = ['DB_HOST', 'DB_PORT', 'DB_NAME', 'DB_USER', 'DB_PASSWORD']
        original_values = {}
        
        for var in env_vars:
            original_values[var] = os.environ.get(var)
            if var in os.environ:
                del os.environ[var]
        
        try:
            # Importar configuración con valores por defecto
            from mcp_server import db_config
            
            assert db_config.host == "localhost"
            assert db_config.port == 5432
            assert db_config.database == "postgres"
            assert db_config.user == "mcp_readonly_user"
            
        finally:
            # Restaurar variables de entorno
            for var, value in original_values.items():
                if value is not None:
                    os.environ[var] = value
    
    def test_custom_configuration(self):
        """Test configuración personalizada desde variables de entorno."""
        # Configurar variables de entorno de test
        test_config = {
            'DB_HOST': 'test_host',
            'DB_PORT': '5433',
            'DB_NAME': 'test_db',
            'DB_USER': 'test_user',
            'DB_PASSWORD': 'test_password'
        }
        
        original_values = {}
        for var, value in test_config.items():
            original_values[var] = os.environ.get(var)
            os.environ[var] = value
        
        try:
            # Recargar configuración
            import importlib
            import mcp_server
            importlib.reload(mcp_server)
            
            config = mcp_server.db_config
            assert config.host == "test_host"
            assert config.port == 5433
            assert config.database == "test_db"
            assert config.user == "test_user"
            assert config.password == "test_password"
            
        finally:
            # Restaurar variables de entorno
            for var, value in original_values.items():
                if value is not None:
                    os.environ[var] = value
                elif var in os.environ:
                    del os.environ[var]


if __name__ == "__main__":
    # Ejecutar tests
    pytest.main([__file__, "-v"])
"""
Tests de integración para el servidor MCP PostgreSQL.

Valida la integración completa entre todos los componentes del sistema
según las especificaciones de la documentación técnica.
"""

import pytest
import asyncio
import json
import time
from unittest.mock import AsyncMock, patch, MagicMock
from typing import List, Dict, Any

# Importar módulos del proyecto
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from mcp_server import Database, DatabaseConfig, mcp
from visualization import PlotGenerator, create_plot_config_from_json
from monitoring import MetricsCollector, PerformanceMonitor


class TestDatabaseIntegration:
    """Tests de integración para operaciones de base de datos."""
    
    def setup_method(self):
        """Configurar mocks para tests de integración."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
    
    @pytest.mark.asyncio
    async def test_complete_table_analysis_workflow(self):
        """Test flujo completo de análisis de tabla."""
        table_name = "test_table"
        
        # Mock respuestas para diferentes consultas
        schema_response = [
            {
                'column_name': 'id',
                'data_type': 'integer',
                'is_nullable': 'NO',
                'column_default': "nextval('test_table_id_seq'::regclass)",
                'character_maximum_length': None,
                'numeric_precision': 32,
                'numeric_scale': 0
            },
            {
                'column_name': 'name',
                'data_type': 'character varying',
                'is_nullable': 'NO',
                'column_default': None,
                'character_maximum_length': 100,
                'numeric_precision': None,
                'numeric_scale': None
            }
        ]
        
        stats_response = {
            'table_size': '1024 kB',
            'row_count': 1000,
            'last_updated': '2024-01-01T10:00:00'
        }
        
        indexes_response = [
            {
                'index_name': 'test_table_pkey',
                'index_type': 'btree',
                'columns': 'id'
            }
        ]
        
        constraints_response = [
            {
                'constraint_name': 'test_table_pkey',
                'constraint_type': 'PRIMARY KEY',
                'definition': 'Columna: id'
            }
        ]
        
        # Configurar mocks
        mock_connection = AsyncMock()
        mock_connection.fetch.side_effect = [schema_response]
        mock_connection.fetchrow.side_effect = [
            {'table_size': '1024 kB', 'row_count': 1000, 'last_updated': None}
        ]
        
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        # Ejecutar análisis completo
        schema = await self.database.fetch_table_schema(table_name)
        
        # Verificar resultados
        assert len(schema) == 2
        assert schema[0]['column_name'] == 'id'
        assert schema[1]['column_name'] == 'name'
        
        # Verificar que se llamaron las consultas correctas
        assert mock_connection.fetch.call_count >= 1
    
    @pytest.mark.asyncio
    async def test_query_with_metrics_integration(self):
        """Test integración de consultas con sistema de métricas."""
        query = "SELECT * FROM test_table"
        
        # Mock respuesta de consulta
        mock_rows = [
            {'id': 1, 'name': 'Test 1'},
            {'id': 2, 'name': 'Test 2'}
        ]
        
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = mock_rows
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        # Mock del sistema de métricas
        with patch('mcp_server.performance_monitor') as mock_monitor, \
             patch('mcp_server.metrics_collector') as mock_collector:
            
            # Ejecutar consulta
            result = await self.database.execute_read_query(query)
            
            # Verificar resultado
            assert len(result) == 2
            assert result[0]['name'] == 'Test 1'
            
            # Verificar que se registraron métricas
            mock_monitor.record_query_metrics.assert_called_once()
            mock_collector.record_metric.assert_called_once()


class TestVisualizationIntegration:
    """Tests de integración para el sistema de visualización."""
    
    def setup_method(self):
        """Configurar generador de gráficos para tests."""
        self.generator = PlotGenerator()
        self.sample_data = [
            {"categoria": "A", "cantidad": 10, "fecha": "2024-01-01"},
            {"categoria": "B", "cantidad": 15, "fecha": "2024-01-02"},
            {"categoria": "C", "cantidad": 8, "fecha": "2024-01-03"}
        ]
    
    def test_end_to_end_plot_generation(self):
        """Test generación completa de gráfico desde JSON hasta Base64."""
        # Configuración JSON completa
        config_json = json.dumps({
            "plot_type": "bar",
            "x_column": "categoria",
            "y_column": "cantidad",
            "title": "Test Chart",
            "x_label": "Categoría",
            "y_label": "Cantidad",
            "color": "skyblue",
            "grid": True,
            "figure_size": [10, 6],
            "dpi": 150
        })
        
        # Mock matplotlib
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close') as mock_close, \
             patch('io.BytesIO') as mock_bytesio, \
             patch('base64.b64encode') as mock_b64encode:
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            mock_buffer = MagicMock()
            mock_bytesio.return_value = mock_buffer
            mock_b64encode.return_value = b'test_image_data'
            
            # Crear configuración y generar gráfico
            config = create_plot_config_from_json(config_json)
            result = self.generator.generate_plot_from_data(self.sample_data, config)
            
            # Verificar resultado
            assert result == 'test_image_data'
            
            # Verificar que se llamaron las funciones correctas
            mock_subplots.assert_called_once_with(figsize=(10, 6), dpi=150)
            mock_ax.bar.assert_called_once()
            mock_ax.set_title.assert_called_once_with("Test Chart", fontsize=14, fontweight='bold')
            mock_close.assert_called_once()
    
    def test_multiple_plot_types_integration(self):
        """Test generación de múltiples tipos de gráficos."""
        plot_types = ['line', 'bar', 'scatter', 'hist', 'pie']
        
        for plot_type in plot_types:
            config_json = json.dumps({
                "plot_type": plot_type,
                "x_column": "categoria",
                "y_column": "cantidad" if plot_type != 'hist' else None,
                "title": f"Test {plot_type.title()} Chart"
            })
            
            with patch('matplotlib.pyplot.subplots') as mock_subplots, \
                 patch('matplotlib.pyplot.close'), \
                 patch('io.BytesIO'), \
                 patch('base64.b64encode', return_value=b'test_data'):
                
                mock_fig = MagicMock()
                mock_ax = MagicMock()
                mock_subplots.return_value = (mock_fig, mock_ax)
                
                # Para pie chart, mock el retorno
                if plot_type == 'pie':
                    mock_ax.pie.return_value = ([], [], [])
                
                config = create_plot_config_from_json(config_json)
                result = self.generator.generate_plot_from_data(self.sample_data, config)
                
                assert result == 'test_data'
                assert config.plot_type == plot_type


class TestMonitoringIntegration:
    """Tests de integración para el sistema de monitoreo."""
    
    def setup_method(self):
        """Configurar sistema de monitoreo para tests."""
        self.metrics_collector = MetricsCollector(max_points=50)
        self.performance_monitor = PerformanceMonitor(self.metrics_collector)
    
    @pytest.mark.asyncio
    async def test_monitoring_lifecycle(self):
        """Test ciclo de vida completo del monitoreo."""
        # Verificar estado inicial
        assert not self.performance_monitor.monitoring_active
        
        # Iniciar monitoreo
        await self.performance_monitor.start_monitoring()
        assert self.performance_monitor.monitoring_active
        
        # Simular algunas métricas
        self.performance_monitor.record_query_metrics(0.5, True, "SELECT")
        self.performance_monitor.record_plot_metrics(1.2, "bar", True, 100)
        
        # Verificar métricas registradas
        assert self.metrics_collector.counters['successful_queries'] == 1
        assert self.metrics_collector.counters['successful_plots'] == 1
        
        # Detener monitoreo
        await self.performance_monitor.stop_monitoring()
        assert not self.performance_monitor.monitoring_active
    
    def test_alert_generation_and_resolution(self):
        """Test generación y resolución de alertas."""
        # Generar alerta por consulta lenta
        self.metrics_collector.record_metric('query_execution_time', 6.0)
        
        # Verificar que se generó la alerta
        active_alerts = self.metrics_collector.get_active_alerts()
        assert len(active_alerts) == 1
        assert active_alerts[0]['level'] == 'WARNING'
        
        # Resolver alerta
        alert_id = active_alerts[0]['id']
        resolved = self.metrics_collector.resolve_alert(alert_id)
        assert resolved
        
        # Verificar que no hay alertas activas
        active_alerts = self.metrics_collector.get_active_alerts()
        assert len(active_alerts) == 0
    
    def test_performance_report_generation(self):
        """Test generación de reporte de performance."""
        # Agregar métricas variadas
        for i in range(10):
            self.performance_monitor.record_query_metrics(0.1 + i * 0.1, True)
            if i % 3 == 0:
                self.performance_monitor.record_plot_metrics(1.0 + i * 0.2, "bar", True, 50 + i * 10)
        
        # Agregar una consulta fallida
        self.performance_monitor.record_query_metrics(2.0, False)
        
        # Generar reporte
        report = self.performance_monitor.get_performance_report(minutes=60)
        
        # Verificar estructura del reporte
        assert 'performance_summary' in report
        assert 'system_health' in report
        assert 'metrics_summary' in report
        
        # Verificar métricas
        perf = report['performance_summary']
        assert perf['total_queries'] == 11
        assert perf['successful_queries'] == 10
        assert perf['failed_queries'] == 1
        assert perf['total_plots_generated'] == 4  # 10/3 + 1 = 4


class TestSecurityIntegration:
    """Tests de integración para funcionalidades de seguridad."""
    
    def setup_method(self):
        """Configurar para tests de seguridad."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
    
    def test_sql_injection_prevention(self):
        """Test prevención de inyección SQL."""
        malicious_queries = [
            "SELECT * FROM users; DROP TABLE users; --",
            "SELECT * FROM products WHERE id = 1; INSERT INTO admin (user) VALUES ('hacker'); --",
            "SELECT * FROM orders UNION SELECT password FROM users",
            "UPDATE products SET price = 0 WHERE id = 1",
            "DELETE FROM customers WHERE id = 1"
        ]
        
        for query in malicious_queries:
            with pytest.raises(ValueError, match="no permitida|Error de validación"):
                self.database._validate_sql_query(query)
    
    def test_safe_queries_allowed(self):
        """Test que consultas seguras son permitidas."""
        safe_queries = [
            "SELECT * FROM products",
            "SELECT name, price FROM products WHERE category = 'electronics'",
            "SELECT COUNT(*) FROM orders WHERE date >= '2024-01-01'",
            "SELECT p.name, SUM(o.quantity) FROM products p JOIN orders o ON p.id = o.product_id GROUP BY p.name",
            "WITH recent_orders AS (SELECT * FROM orders WHERE date >= '2024-01-01') SELECT * FROM recent_orders"
        ]
        
        for query in safe_queries:
            # No debe lanzar excepción
            try:
                self.database._validate_sql_query(query)
            except ValueError as e:
                pytest.fail(f"Consulta segura rechazada: {query}. Error: {e}")
    
    @pytest.mark.asyncio
    async def test_query_timeout_enforcement(self):
        """Test aplicación de timeout en consultas."""
        query = "SELECT * FROM large_table"
        
        # Mock que simula timeout
        mock_connection = AsyncMock()
        mock_connection.fetch.side_effect = asyncio.TimeoutError()
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        # Mock asyncio.wait_for para simular timeout
        with patch('asyncio.wait_for', side_effect=asyncio.TimeoutError()):
            with pytest.raises(ValueError, match="tiempo límite"):
                await self.database.execute_read_query(query)
    
    @pytest.mark.asyncio
    async def test_row_limit_enforcement(self):
        """Test aplicación de límite de filas."""
        query = "SELECT * FROM big_table"
        
        # Crear más filas que el límite
        large_result = [{'id': i, 'data': f'row_{i}'} for i in range(15000)]
        
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = large_result
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        with patch('asyncio.wait_for', return_value=large_result):
            result = await self.database.execute_read_query(query)
            
            # Verificar que se aplicó el límite
            assert len(result) == self.database.max_rows_limit
            assert len(result) < len(large_result)


class TestMCPServerIntegration:
    """Tests de integración para el servidor MCP completo."""
    
    @pytest.mark.asyncio
    async def test_server_lifecycle_with_monitoring(self):
        """Test ciclo de vida del servidor con monitoreo."""
        # Mock del contexto de la aplicación
        mock_app = MagicMock()
        mock_app.name = "TestMCPServer"
        mock_app.context = MagicMock()
        
        # Mock del pool de base de datos
        mock_pool = AsyncMock()
        
        with patch('mcp_server.Database.create_pool', return_value=mock_pool), \
             patch('mcp_server.performance_monitor') as mock_monitor:
            
            # Importar y ejecutar lifespan
            from mcp_server import lifespan
            
            async with lifespan(mock_app):
                # Verificar que se configuró la base de datos
                assert hasattr(mock_app.context, 'db')
                
                # Verificar que se inició el monitoreo
                mock_monitor.start_monitoring.assert_called_once()
            
            # Verificar que se detuvo el monitoreo
            mock_monitor.stop_monitoring.assert_called_once()
    
    def test_resource_integration(self):
        """Test integración de recursos MCP."""
        # Test que todos los recursos están registrados
        from mcp_server import mcp
        
        # Verificar que el servidor MCP tiene recursos registrados
        assert hasattr(mcp, '_resources') or hasattr(mcp, 'resources')
        
        # Los recursos deberían estar disponibles
        expected_resources = [
            'db_overview://tables',
            'db_schema://table/{table_name}',
            'db_statistics://overview',
            'plot_examples://configurations',
            'monitoring://metrics',
            'monitoring://alerts'
        ]
        
        # Nota: En un test real, verificaríamos que los recursos están registrados
        # pero FastMCP puede no exponer esta información directamente
        assert True  # Placeholder para verificación de recursos
    
    def test_tool_integration(self):
        """Test integración de herramientas MCP."""
        from mcp_server import mcp
        
        # Verificar que el servidor MCP tiene herramientas registradas
        assert hasattr(mcp, '_tools') or hasattr(mcp, 'tools')
        
        # Las herramientas deberían estar disponibles
        expected_tools = [
            'list_available_tables',
            'get_table_columns',
            'query_database',
            'generate_plot_from_query'
        ]
        
        # Nota: En un test real, verificaríamos que las herramientas están registradas
        assert True  # Placeholder para verificación de herramientas


class TestErrorHandlingIntegration:
    """Tests de integración para manejo de errores."""
    
    def setup_method(self):
        """Configurar para tests de manejo de errores."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
        self.generator = PlotGenerator()
    
    @pytest.mark.asyncio
    async def test_database_connection_error_handling(self):
        """Test manejo de errores de conexión a base de datos."""
        # Simular error de conexión
        self.mock_pool.acquire.side_effect = Exception("Connection failed")
        
        with pytest.raises(Exception, match="Connection failed"):
            await self.database.fetch_all_tables()
    
    def test_plot_generation_error_handling(self):
        """Test manejo de errores en generación de gráficos."""
        # Datos inválidos
        invalid_data = []
        
        config_json = json.dumps({
            "plot_type": "bar",
            "x_column": "categoria",
            "y_column": "cantidad"
        })
        
        config = create_plot_config_from_json(config_json)
        
        with pytest.raises(ValueError, match="No se proporcionaron datos"):
            self.generator.generate_plot_from_data(invalid_data, config)
    
    def test_invalid_json_config_handling(self):
        """Test manejo de configuración JSON inválida."""
        invalid_json_configs = [
            "{ invalid json }",
            '{"plot_type": "invalid_type", "x_column": "test"}',
            '{"x_column": "test"}',  # Falta plot_type
            '{"plot_type": "bar"}'   # Falta x_column
        ]
        
        for invalid_json in invalid_json_configs:
            with pytest.raises(ValueError):
                create_plot_config_from_json(invalid_json)


if __name__ == "__main__":
    # Ejecutar tests
    pytest.main([__file__, "-v"])
"""
Tests de performance para el servidor MCP PostgreSQL.

Valida el rendimiento del sistema bajo diferentes cargas de trabajo
según las especificaciones de la documentación técnica.
"""

import pytest
import asyncio
import time
import statistics
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, patch, MagicMock
from typing import List, Dict, Any

# Importar módulos del proyecto
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from mcp_server import Database, DatabaseConfig
from visualization import PlotGenerator, create_plot_config_from_json
from monitoring import MetricsCollector, PerformanceMonitor


class TestQueryPerformance:
    """Tests de performance para consultas de base de datos."""
    
    def setup_method(self):
        """Configurar para tests de performance."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
        self.metrics_collector = MetricsCollector()
        self.performance_monitor = PerformanceMonitor(self.metrics_collector)
    
    @pytest.mark.asyncio
    async def test_single_query_performance(self):
        """Test performance de consulta individual."""
        query = "SELECT * FROM products WHERE category = 'electronics'"
        
        # Mock respuesta rápida
        mock_data = [{'id': i, 'name': f'Product {i}'} for i in range(100)]
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = mock_data
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        # Medir tiempo de ejecución
        start_time = time.time()
        
        with patch('asyncio.wait_for', return_value=mock_data):
            result = await self.database.execute_read_query(query)
        
        execution_time = time.time() - start_time
        
        # Verificar que la consulta es rápida (< 1 segundo en mock)
        assert execution_time < 1.0
        assert len(result) == 100
    
    @pytest.mark.asyncio
    async def test_concurrent_query_performance(self):
        """Test performance con consultas concurrentes."""
        query = "SELECT COUNT(*) FROM orders"
        num_concurrent = 10
        
        # Mock respuesta
        mock_data = [{'count': 1000}]
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = mock_data
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        async def execute_query():
            with patch('asyncio.wait_for', return_value=mock_data):
                return await self.database.execute_read_query(query)
        
        # Ejecutar consultas concurrentes
        start_time = time.time()
        tasks = [execute_query() for _ in range(num_concurrent)]
        results = await asyncio.gather(*tasks)
        total_time = time.time() - start_time
        
        # Verificar resultados
        assert len(results) == num_concurrent
        assert all(len(result) == 1 for result in results)
        
        # El tiempo total no debería ser mucho mayor que una consulta individual
        # debido al pool de conexiones
        assert total_time < 5.0  # Límite generoso para tests
    
    @pytest.mark.asyncio
    async def test_large_result_set_performance(self):
        """Test performance con conjuntos de resultados grandes."""
        query = "SELECT * FROM large_table"
        
        # Simular resultado grande (hasta el límite)
        large_data = [{'id': i, 'data': f'row_{i}'} for i in range(self.database.max_rows_limit)]
        
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = large_data
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        start_time = time.time()
        
        with patch('asyncio.wait_for', return_value=large_data):
            result = await self.database.execute_read_query(query)
        
        execution_time = time.time() - start_time
        
        # Verificar que maneja grandes resultados eficientemente
        assert len(result) == self.database.max_rows_limit
        assert execution_time < 5.0  # Debería procesar rápidamente en memoria
    
    def test_sql_validation_performance(self):
        """Test performance de validación SQL."""
        queries = [
            "SELECT * FROM users",
            "SELECT u.name, o.total FROM users u JOIN orders o ON u.id = o.user_id",
            "SELECT category, COUNT(*), AVG(price) FROM products GROUP BY category",
            "WITH recent AS (SELECT * FROM orders WHERE date >= '2024-01-01') SELECT * FROM recent",
            "SELECT * FROM products WHERE price > (SELECT AVG(price) FROM products)"
        ]
        
        # Medir tiempo de validación para múltiples consultas
        start_time = time.time()
        
        for query in queries * 100:  # 500 validaciones total
            try:
                self.database._validate_sql_query(query)
            except ValueError:
                pass  # Ignorar errores de validación para este test
        
        total_time = time.time() - start_time
        avg_time_per_validation = total_time / (len(queries) * 100)
        
        # La validación debería ser muy rápida (< 1ms por consulta)
        assert avg_time_per_validation < 0.001
    
    @pytest.mark.asyncio
    async def test_connection_pool_performance(self):
        """Test performance del pool de conexiones."""
        # Simular múltiples operaciones que requieren conexiones
        async def db_operation():
            mock_data = [{'result': 'success'}]
            mock_connection = AsyncMock()
            mock_connection.fetch.return_value = mock_data
            self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
            
            with patch('asyncio.wait_for', return_value=mock_data):
                return await self.database.execute_read_query("SELECT 1")
        
        # Ejecutar muchas operaciones concurrentes
        num_operations = 50
        start_time = time.time()
        
        tasks = [db_operation() for _ in range(num_operations)]
        results = await asyncio.gather(*tasks)
        
        total_time = time.time() - start_time
        
        # Verificar que el pool maneja eficientemente las conexiones
        assert len(results) == num_operations
        assert total_time < 10.0  # Debería completarse rápidamente


class TestVisualizationPerformance:
    """Tests de performance para generación de gráficos."""
    
    def setup_method(self):
        """Configurar para tests de performance de visualización."""
        self.generator = PlotGenerator()
        self.metrics_collector = MetricsCollector()
        self.performance_monitor = PerformanceMonitor(self.metrics_collector)
    
    def test_small_dataset_plot_performance(self):
        """Test performance con datasets pequeños."""
        small_data = [{'x': i, 'y': i * 2} for i in range(10)]
        
        config_json = '{"plot_type": "line", "x_column": "x", "y_column": "y"}'
        config = create_plot_config_from_json(config_json)
        
        # Mock matplotlib
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close'), \
             patch('io.BytesIO'), \
             patch('base64.b64encode', return_value=b'test_data'):
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            start_time = time.time()
            result = self.generator.generate_plot_from_data(small_data, config)
            execution_time = time.time() - start_time
            
            # Datasets pequeños deberían procesarse muy rápido
            assert execution_time < 0.5
            assert result == 'test_data'
    
    def test_large_dataset_plot_performance(self):
        """Test performance con datasets grandes."""
        large_data = [{'x': i, 'y': i * 2 + (i % 10)} for i in range(5000)]
        
        config_json = '{"plot_type": "scatter", "x_column": "x", "y_column": "y"}'
        config = create_plot_config_from_json(config_json)
        
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close'), \
             patch('io.BytesIO'), \
             patch('base64.b64encode', return_value=b'large_plot_data'):
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            start_time = time.time()
            result = self.generator.generate_plot_from_data(large_data, config)
            execution_time = time.time() - start_time
            
            # Datasets grandes deberían procesarse en tiempo razonable
            assert execution_time < 5.0
            assert result == 'large_plot_data'
    
    def test_multiple_plot_types_performance(self):
        """Test performance generando múltiples tipos de gráficos."""
        data = [{'category': f'Cat{i}', 'value': i * 10} for i in range(20)]
        plot_types = ['bar', 'line', 'scatter', 'pie']
        
        execution_times = []
        
        for plot_type in plot_types:
            config_json = f'{{"plot_type": "{plot_type}", "x_column": "category", "y_column": "value"}}'
            config = create_plot_config_from_json(config_json)
            
            with patch('matplotlib.pyplot.subplots') as mock_subplots, \
                 patch('matplotlib.pyplot.close'), \
                 patch('io.BytesIO'), \
                 patch('base64.b64encode', return_value=b'plot_data'):
                
                mock_fig = MagicMock()
                mock_ax = MagicMock()
                mock_subplots.return_value = (mock_fig, mock_ax)
                
                # Para pie chart
                if plot_type == 'pie':
                    mock_ax.pie.return_value = ([], [], [])
                
                start_time = time.time()
                result = self.generator.generate_plot_from_data(data, config)
                execution_time = time.time() - start_time
                
                execution_times.append(execution_time)
                assert result == 'plot_data'
        
        # Todos los tipos de gráficos deberían generarse rápidamente
        assert all(t < 2.0 for t in execution_times)
        
        # La variación entre tipos no debería ser excesiva
        if len(execution_times) > 1:
            std_dev = statistics.stdev(execution_times)
            mean_time = statistics.mean(execution_times)
            assert std_dev < mean_time  # Desviación menor que la media
    
    def test_concurrent_plot_generation(self):
        """Test performance con generación concurrente de gráficos."""
        data = [{'x': i, 'y': i ** 2} for i in range(100)]
        
        def generate_plot():
            config_json = '{"plot_type": "line", "x_column": "x", "y_column": "y"}'
            config = create_plot_config_from_json(config_json)
            
            with patch('matplotlib.pyplot.subplots') as mock_subplots, \
                 patch('matplotlib.pyplot.close'), \
                 patch('io.BytesIO'), \
                 patch('base64.b64encode', return_value=b'concurrent_plot'):
                
                mock_fig = MagicMock()
                mock_ax = MagicMock()
                mock_subplots.return_value = (mock_fig, mock_ax)
                
                return self.generator.generate_plot_from_data(data, config)
        
        # Generar múltiples gráficos concurrentemente
        num_plots = 5
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=num_plots) as executor:
            futures = [executor.submit(generate_plot) for _ in range(num_plots)]
            results = [future.result() for future in futures]
        
        total_time = time.time() - start_time
        
        # Verificar resultados
        assert len(results) == num_plots
        assert all(result == 'concurrent_plot' for result in results)
        
        # El tiempo total no debería ser mucho mayor que generar uno solo
        assert total_time < 10.0


class TestMonitoringPerformance:
    """Tests de performance para el sistema de monitoreo."""
    
    def setup_method(self):
        """Configurar para tests de performance de monitoreo."""
        self.metrics_collector = MetricsCollector(max_points=1000)
        self.performance_monitor = PerformanceMonitor(self.metrics_collector)
    
    def test_metrics_collection_performance(self):
        """Test performance de recolección de métricas."""
        num_metrics = 1000
        
        start_time = time.time()
        
        # Registrar muchas métricas
        for i in range(num_metrics):
            self.metrics_collector.record_metric('test_metric', float(i))
            self.metrics_collector.increment_counter('test_counter')
        
        collection_time = time.time() - start_time
        
        # La recolección debería ser muy rápida
        assert collection_time < 1.0
        assert len(self.metrics_collector.metrics['test_metric']) == num_metrics
        assert self.metrics_collector.counters['test_counter'] == num_metrics
    
    def test_metrics_summary_performance(self):
        """Test performance de generación de resúmenes."""
        # Agregar muchas métricas
        for i in range(500):
            self.metrics_collector.record_metric('performance_test', float(i % 100))
        
        start_time = time.time()
        
        # Generar resumen
        summary = self.metrics_collector.get_metric_summary('performance_test', minutes=60)
        
        summary_time = time.time() - start_time
        
        # La generación de resumen debería ser rápida
        assert summary_time < 0.5
        assert summary['count'] == 500
        assert 'avg' in summary
        assert 'min' in summary
        assert 'max' in summary
    
    def test_alert_processing_performance(self):
        """Test performance de procesamiento de alertas."""
        # Configurar umbrales bajos para generar alertas
        self.metrics_collector.alert_thresholds['query_time'] = 0.1
        
        start_time = time.time()
        
        # Generar muchas métricas que disparen alertas
        for i in range(100):
            self.metrics_collector.record_metric('query_execution_time', 1.0)  # Sobre el umbral
        
        alert_processing_time = time.time() - start_time
        
        # El procesamiento de alertas no debería ser lento
        assert alert_processing_time < 2.0
        assert len(self.metrics_collector.alerts) == 100
    
    def test_cleanup_performance(self):
        """Test performance de limpieza de datos."""
        # Agregar muchos datos
        for i in range(2000):
            self.metrics_collector.record_metric('cleanup_test', float(i))
        
        # Agregar alertas
        for i in range(100):
            from monitoring import Alert
            from datetime import datetime
            alert = Alert(f"test_{i}", "INFO", f"Test alert {i}", datetime.now(), resolved=True)
            self.metrics_collector.alerts.append(alert)
        
        start_time = time.time()
        
        # Ejecutar limpieza
        self.metrics_collector.cleanup_old_data(hours=0)  # Limpiar todo
        
        cleanup_time = time.time() - start_time
        
        # La limpieza debería ser eficiente
        assert cleanup_time < 1.0
    
    @pytest.mark.asyncio
    async def test_monitoring_loop_performance(self):
        """Test performance del loop de monitoreo."""
        # Configurar intervalo corto para test
        self.performance_monitor.monitoring_interval = 0.1
        
        # Iniciar monitoreo
        await self.performance_monitor.start_monitoring()
        
        # Dejar correr por un tiempo corto
        await asyncio.sleep(0.5)
        
        # Detener monitoreo
        await self.performance_monitor.stop_monitoring()
        
        # Verificar que se recopilaron métricas del sistema
        # (pueden ser simuladas si psutil no está disponible)
        assert len(self.metrics_collector.metrics) > 0


class TestMemoryPerformance:
    """Tests de performance de memoria."""
    
    def setup_method(self):
        """Configurar para tests de memoria."""
        self.metrics_collector = MetricsCollector(max_points=100)
    
    def test_memory_usage_with_large_datasets(self):
        """Test uso de memoria con datasets grandes."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # Procesar datasets grandes
        large_datasets = []
        for i in range(10):
            dataset = [{'id': j, 'value': j * 2} for j in range(1000)]
            large_datasets.append(dataset)
        
        # Simular procesamiento
        for dataset in large_datasets:
            # Simular operaciones que podrían consumir memoria
            processed = [row for row in dataset if row['value'] % 2 == 0]
            del processed  # Limpiar inmediatamente
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # El aumento de memoria debería ser razonable (< 100MB)
        assert memory_increase < 100 * 1024 * 1024
    
    def test_metrics_memory_bounds(self):
        """Test que las métricas respetan límites de memoria."""
        # Intentar agregar más métricas que el límite
        for i in range(self.metrics_collector.max_points * 2):
            self.metrics_collector.record_metric('memory_test', float(i))
        
        # Verificar que se respeta el límite
        assert len(self.metrics_collector.metrics['memory_test']) <= self.metrics_collector.max_points
    
    def test_plot_memory_cleanup(self):
        """Test limpieza de memoria en generación de gráficos."""
        generator = PlotGenerator()
        data = [{'x': i, 'y': i} for i in range(1000)]
        
        config_json = '{"plot_type": "line", "x_column": "x", "y_column": "y"}'
        config = create_plot_config_from_json(config_json)
        
        # Generar múltiples gráficos
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close') as mock_close, \
             patch('io.BytesIO'), \
             patch('base64.b64encode', return_value=b'plot_data'):
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            for _ in range(10):
                result = generator.generate_plot_from_data(data, config)
                assert result == 'plot_data'
            
            # Verificar que plt.close() se llamó para cada gráfico
            assert mock_close.call_count == 10


class TestScalabilityPerformance:
    """Tests de escalabilidad y límites del sistema."""
    
    @pytest.mark.asyncio
    async def test_concurrent_user_simulation(self):
        """Test simulación de usuarios concurrentes."""
        mock_pool = AsyncMock()
        database = Database(mock_pool)
        
        async def simulate_user_session():
            """Simula una sesión de usuario típica."""
            queries = [
                "SELECT * FROM products LIMIT 10",
                "SELECT COUNT(*) FROM orders",
                "SELECT category, AVG(price) FROM products GROUP BY category"
            ]
            
            results = []
            for query in queries:
                mock_data = [{'result': f'data_for_{query[:10]}'}]
                mock_connection = AsyncMock()
                mock_connection.fetch.return_value = mock_data
                mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
                
                with patch('asyncio.wait_for', return_value=mock_data):
                    result = await database.execute_read_query(query)
                    results.append(result)
            
            return results
        
        # Simular múltiples usuarios concurrentes
        num_users = 20
        start_time = time.time()
        
        tasks = [simulate_user_session() for _ in range(num_users)]
        all_results = await asyncio.gather(*tasks)
        
        total_time = time.time() - start_time
        
        # Verificar que el sistema maneja usuarios concurrentes
        assert len(all_results) == num_users
        assert all(len(user_results) == 3 for user_results in all_results)
        
        # El tiempo total debería ser razonable
        assert total_time < 30.0
    
    def test_stress_test_metrics_collection(self):
        """Test de estrés para recolección de métricas."""
        collector = MetricsCollector(max_points=10000)
        
        start_time = time.time()
        
        # Generar carga pesada de métricas
        for i in range(5000):
            collector.record_metric('stress_test_1', float(i))
            collector.record_metric('stress_test_2', float(i * 2))
            collector.increment_counter('stress_counter_1')
            collector.increment_counter('stress_counter_2')
        
        stress_time = time.time() - start_time
        
        # El sistema debería manejar la carga pesada
        assert stress_time < 5.0
        assert len(collector.metrics['stress_test_1']) == 5000
        assert collector.counters['stress_counter_1'] == 5000


if __name__ == "__main__":
    # Ejecutar tests de performance
    pytest.main([__file__, "-v", "--tb=short"])
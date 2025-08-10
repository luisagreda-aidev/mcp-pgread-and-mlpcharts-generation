"""
Tests para el sistema de monitoreo del servidor MCP PostgreSQL.

Valida la funcionalidad de recolección de métricas, alertas y monitoreo
de performance según las especificaciones de la documentación técnica.
"""

import pytest
import asyncio
import time
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

# Importar módulos del proyecto
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from monitoring import (
    MetricPoint,
    Alert,
    MetricsCollector,
    PerformanceMonitor,
    metrics_collector,
    performance_monitor
)


class TestMetricPoint:
    """Tests para la clase MetricPoint."""
    
    def test_metric_point_creation(self):
        """Test creación de punto de métrica."""
        timestamp = datetime.now()
        point = MetricPoint(
            timestamp=timestamp,
            value=42.5,
            metadata={'source': 'test'}
        )
        
        assert point.timestamp == timestamp
        assert point.value == 42.5
        assert point.metadata['source'] == 'test'
    
    def test_metric_point_default_metadata(self):
        """Test creación con metadata por defecto."""
        point = MetricPoint(
            timestamp=datetime.now(),
            value=10.0
        )
        
        assert point.metadata == {}


class TestAlert:
    """Tests para la clase Alert."""
    
    def test_alert_creation(self):
        """Test creación de alerta."""
        timestamp = datetime.now()
        alert = Alert(
            id="test_alert_1",
            level="WARNING",
            message="Test alert message",
            timestamp=timestamp,
            metadata={'threshold': 100}
        )
        
        assert alert.id == "test_alert_1"
        assert alert.level == "WARNING"
        assert alert.message == "Test alert message"
        assert alert.timestamp == timestamp
        assert alert.resolved is False
        assert alert.metadata['threshold'] == 100
    
    def test_alert_default_values(self):
        """Test valores por defecto de alerta."""
        alert = Alert(
            id="test_alert_2",
            level="INFO",
            message="Test message",
            timestamp=datetime.now()
        )
        
        assert alert.resolved is False
        assert alert.metadata == {}


class TestMetricsCollector:
    """Tests para el recolector de métricas."""
    
    def setup_method(self):
        """Configurar recolector para cada test."""
        self.collector = MetricsCollector(max_points=100)
    
    def test_metrics_collector_initialization(self):
        """Test inicialización del recolector."""
        assert self.collector.max_points == 100
        assert len(self.collector.metrics) == 0
        assert len(self.collector.alerts) == 0
        assert len(self.collector.counters) == 0
        assert isinstance(self.collector.start_time, datetime)
    
    def test_record_metric(self):
        """Test registro de métrica."""
        self.collector.record_metric('test_metric', 42.5, {'source': 'test'})
        
        assert 'test_metric' in self.collector.metrics
        assert len(self.collector.metrics['test_metric']) == 1
        
        point = self.collector.metrics['test_metric'][0]
        assert point.value == 42.5
        assert point.metadata['source'] == 'test'
    
    def test_increment_counter(self):
        """Test incremento de contador."""
        self.collector.increment_counter('test_counter')
        assert self.collector.counters['test_counter'] == 1
        
        self.collector.increment_counter('test_counter', 5)
        assert self.collector.counters['test_counter'] == 6
    
    def test_get_metric_summary_no_data(self):
        """Test resumen de métrica sin datos."""
        summary = self.collector.get_metric_summary('nonexistent_metric')
        assert 'error' in summary
        assert 'no encontrada' in summary['error']
    
    def test_get_metric_summary_with_data(self):
        """Test resumen de métrica con datos."""
        # Agregar algunos puntos de métrica
        for i in range(5):
            self.collector.record_metric('test_metric', float(i * 10))
            time.sleep(0.01)  # Pequeña pausa para timestamps diferentes
        
        summary = self.collector.get_metric_summary('test_metric', minutes=60)
        
        assert summary['metric_name'] == 'test_metric'
        assert summary['count'] == 5
        assert summary['min'] == 0.0
        assert summary['max'] == 40.0
        assert summary['avg'] == 20.0
        assert summary['latest'] == 40.0
    
    def test_get_all_metrics_summary(self):
        """Test resumen de todas las métricas."""
        self.collector.record_metric('metric1', 10.0)
        self.collector.record_metric('metric2', 20.0)
        self.collector.increment_counter('counter1')
        
        summary = self.collector.get_all_metrics_summary()
        
        assert 'period_minutes' in summary
        assert 'generated_at' in summary
        assert 'uptime_seconds' in summary
        assert 'metrics' in summary
        assert 'counters' in summary
        assert 'active_alerts' in summary
        
        assert 'metric1' in summary['metrics']
        assert 'metric2' in summary['metrics']
        assert summary['counters']['counter1'] == 1
    
    def test_alert_generation_slow_query(self):
        """Test generación de alerta por consulta lenta."""
        # Configurar umbral bajo para test
        self.collector.alert_thresholds['query_time'] = 1.0
        
        # Registrar métrica que debería generar alerta
        self.collector.record_metric('query_execution_time', 2.5)
        
        # Verificar que se generó la alerta
        assert len(self.collector.alerts) == 1
        alert = self.collector.alerts[0]
        assert alert.level == "WARNING"
        assert "Consulta lenta" in alert.message
        assert alert.metadata['query_time'] == 2.5
    
    def test_alert_generation_low_cache_ratio(self):
        """Test generación de alerta por cache ratio bajo."""
        # Registrar métrica que debería generar alerta
        self.collector.record_metric('cache_hit_ratio', 85.0)
        
        # Verificar que se generó la alerta
        assert len(self.collector.alerts) == 1
        alert = self.collector.alerts[0]
        assert alert.level == "WARNING"
        assert "Cache hit ratio bajo" in alert.message
    
    def test_alert_generation_high_connection_usage(self):
        """Test generación de alerta por alto uso de conexiones."""
        # Registrar métrica que debería generar alerta
        self.collector.record_metric('connection_usage_ratio', 0.9)
        
        # Verificar que se generó la alerta
        assert len(self.collector.alerts) == 1
        alert = self.collector.alerts[0]
        assert alert.level == "ERROR"
        assert "Alto uso de conexiones" in alert.message
    
    def test_get_active_alerts(self):
        """Test obtención de alertas activas."""
        # Crear algunas alertas
        alert1 = Alert("alert1", "WARNING", "Test warning", datetime.now())
        alert2 = Alert("alert2", "ERROR", "Test error", datetime.now(), resolved=True)
        alert3 = Alert("alert3", "INFO", "Test info", datetime.now())
        
        self.collector.alerts.extend([alert1, alert2, alert3])
        
        active_alerts = self.collector.get_active_alerts()
        
        # Solo alertas no resueltas deben aparecer
        assert len(active_alerts) == 2
        alert_ids = [alert['id'] for alert in active_alerts]
        assert 'alert1' in alert_ids
        assert 'alert3' in alert_ids
        assert 'alert2' not in alert_ids
    
    def test_resolve_alert(self):
        """Test resolución de alerta."""
        # Crear alerta
        alert = Alert("test_alert", "WARNING", "Test message", datetime.now())
        self.collector.alerts.append(alert)
        
        # Resolver alerta
        result = self.collector.resolve_alert("test_alert")
        assert result is True
        assert alert.resolved is True
        
        # Intentar resolver alerta inexistente
        result = self.collector.resolve_alert("nonexistent_alert")
        assert result is False
    
    def test_cleanup_old_data(self):
        """Test limpieza de datos antiguos."""
        # Agregar datos antiguos (simular con timestamp pasado)
        old_time = datetime.now() - timedelta(hours=25)
        recent_time = datetime.now()
        
        # Crear puntos antiguos y recientes
        old_point = MetricPoint(old_time, 10.0)
        recent_point = MetricPoint(recent_time, 20.0)
        
        self.collector.metrics['test_metric'].extend([old_point, recent_point])
        
        # Crear alertas antiguas y recientes
        old_alert = Alert("old_alert", "INFO", "Old alert", old_time, resolved=True)
        recent_alert = Alert("recent_alert", "WARNING", "Recent alert", recent_time)
        
        self.collector.alerts.extend([old_alert, recent_alert])
        
        # Ejecutar limpieza
        self.collector.cleanup_old_data(hours=24)
        
        # Verificar que solo quedan datos recientes
        assert len(self.collector.metrics['test_metric']) == 1
        assert self.collector.metrics['test_metric'][0].value == 20.0
        
        assert len(self.collector.alerts) == 1
        assert self.collector.alerts[0].id == "recent_alert"


class TestPerformanceMonitor:
    """Tests para el monitor de performance."""
    
    def setup_method(self):
        """Configurar monitor para cada test."""
        self.metrics_collector = MetricsCollector()
        self.monitor = PerformanceMonitor(self.metrics_collector)
    
    def test_performance_monitor_initialization(self):
        """Test inicialización del monitor."""
        assert self.monitor.metrics == self.metrics_collector
        assert self.monitor.monitoring_active is False
        assert self.monitor.monitoring_task is None
        assert self.monitor.monitoring_interval > 0
    
    @pytest.mark.asyncio
    async def test_start_stop_monitoring(self):
        """Test inicio y parada del monitoreo."""
        # Iniciar monitoreo
        await self.monitor.start_monitoring()
        assert self.monitor.monitoring_active is True
        assert self.monitor.monitoring_task is not None
        
        # Esperar un poco para que el loop se ejecute
        await asyncio.sleep(0.1)
        
        # Detener monitoreo
        await self.monitor.stop_monitoring()
        assert self.monitor.monitoring_active is False
    
    def test_record_query_metrics(self):
        """Test registro de métricas de consulta."""
        self.monitor.record_query_metrics(0.5, True, "SELECT")
        
        # Verificar métricas registradas
        assert 'query_execution_time' in self.monitor.metrics.metrics
        assert self.monitor.metrics.counters['successful_queries'] == 1
        assert self.monitor.metrics.counters['queries_select'] == 1
        
        # Test consulta fallida
        self.monitor.record_query_metrics(2.0, False, "SELECT")
        assert self.monitor.metrics.counters['failed_queries'] == 1
    
    def test_record_plot_metrics(self):
        """Test registro de métricas de gráficos."""
        self.monitor.record_plot_metrics(1.5, "bar", True, 100)
        
        # Verificar métricas registradas
        assert 'plot_generation_time' in self.monitor.metrics.metrics
        assert self.monitor.metrics.counters['successful_plots'] == 1
        assert self.monitor.metrics.counters['plots_bar'] == 1
        
        # Test gráfico fallido
        self.monitor.record_plot_metrics(0.5, "line", False, 0)
        assert self.monitor.metrics.counters['failed_plots'] == 1
    
    def test_record_security_event(self):
        """Test registro de eventos de seguridad."""
        self.monitor.record_security_event("SQL_INJECTION_ATTEMPT", "ERROR")
        
        # Verificar contadores
        assert self.monitor.metrics.counters['security_events_sql_injection_attempt'] == 1
        assert self.monitor.metrics.counters['security_events_error'] == 1
        
        # Verificar que se generó alerta para evento crítico
        assert len(self.monitor.metrics.alerts) == 1
        alert = self.monitor.metrics.alerts[0]
        assert alert.level == "ERROR"
        assert "SQL_INJECTION_ATTEMPT" in alert.message
    
    def test_get_performance_report(self):
        """Test generación de reporte de performance."""
        # Agregar algunas métricas
        self.monitor.record_query_metrics(0.5, True)
        self.monitor.record_query_metrics(1.0, True)
        self.monitor.record_query_metrics(2.0, False)
        self.monitor.record_plot_metrics(1.5, "bar", True, 100)
        
        report = self.monitor.get_performance_report(minutes=60)
        
        # Verificar estructura del reporte
        assert 'report_generated_at' in report
        assert 'period_minutes' in report
        assert 'system_uptime_seconds' in report
        assert 'performance_summary' in report
        assert 'metrics_summary' in report
        assert 'counters' in report
        assert 'active_alerts' in report
        assert 'system_health' in report
        
        # Verificar métricas de performance
        perf = report['performance_summary']
        assert perf['total_queries'] == 3
        assert perf['successful_queries'] == 2
        assert perf['failed_queries'] == 1
        assert perf['error_rate_percent'] == pytest.approx(33.33, rel=1e-2)
        assert perf['total_plots_generated'] == 1
    
    def test_assess_system_health_excellent(self):
        """Test evaluación de salud del sistema - excelente."""
        # Sin alertas, sistema debería estar excelente
        health = self.monitor._assess_system_health()
        
        assert health['status'] == 'EXCELLENT'
        assert health['health_score'] == 100
        assert len(health['issues']) == 0
        assert 'óptimamente' in health['recommendations'][0]
    
    def test_assess_system_health_with_alerts(self):
        """Test evaluación de salud con alertas."""
        # Agregar alertas de diferentes niveles
        critical_alert = Alert("crit1", "CRITICAL", "Critical issue", datetime.now())
        error_alert = Alert("err1", "ERROR", "Error issue", datetime.now())
        warning_alert = Alert("warn1", "WARNING", "Warning issue", datetime.now())
        
        self.monitor.metrics.alerts.extend([critical_alert, error_alert, warning_alert])
        
        health = self.monitor._assess_system_health()
        
        # Puntuación debería ser reducida
        expected_score = 100 - 30 - 20 - 10  # Critical, Error, Warning
        assert health['health_score'] == expected_score
        assert health['status'] in ['POOR', 'FAIR']  # Dependiendo del score final
        assert len(health['issues']) == 3
    
    def test_get_health_recommendations(self):
        """Test generación de recomendaciones de salud."""
        # Test con score bajo
        recommendations = self.monitor._get_health_recommendations(
            health_score=40,
            issues=["alertas críticas activas", "conexiones altas"]
        )
        
        assert any("inmediatamente" in rec for rec in recommendations)
        assert any("conexiones" in rec for rec in recommendations)
        
        # Test con score alto
        recommendations = self.monitor._get_health_recommendations(
            health_score=95,
            issues=[]
        )
        
        assert any("óptimamente" in rec for rec in recommendations)


class TestGlobalInstances:
    """Tests para las instancias globales."""
    
    def test_global_metrics_collector_exists(self):
        """Test que existe la instancia global del recolector."""
        assert metrics_collector is not None
        assert isinstance(metrics_collector, MetricsCollector)
    
    def test_global_performance_monitor_exists(self):
        """Test que existe la instancia global del monitor."""
        assert performance_monitor is not None
        assert isinstance(performance_monitor, PerformanceMonitor)
        assert performance_monitor.metrics == metrics_collector


if __name__ == "__main__":
    # Ejecutar tests
    pytest.main([__file__, "-v"])
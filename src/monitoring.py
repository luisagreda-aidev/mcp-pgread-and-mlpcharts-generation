"""
Sistema de Monitoreo y Métricas para el Servidor MCP PostgreSQL.

Este módulo implementa un sistema completo de monitoreo, métricas de performance
y alertas según las especificaciones de la documentación técnica.
"""

import os
import time
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from collections import defaultdict, deque
import json

from logging_config import get_logger

# Logger para monitoreo
monitor_logger = get_logger("monitoring")


@dataclass
class MetricPoint:
    """Punto de métrica con timestamp y valor."""
    timestamp: datetime
    value: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Alert:
    """Alerta del sistema de monitoreo."""
    id: str
    level: str  # INFO, WARNING, ERROR, CRITICAL
    message: str
    timestamp: datetime
    resolved: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


class MetricsCollector:
    """
    Recolector de métricas del sistema.
    
    Recopila y almacena métricas de performance, uso y seguridad
    del servidor MCP PostgreSQL.
    """
    
    def __init__(self, max_points: int = 1000):
        """
        Inicializa el recolector de métricas.
        
        Args:
            max_points: Número máximo de puntos de métrica a mantener en memoria
        """
        self.max_points = max_points
        self.metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_points))
        self.alerts: List[Alert] = []
        self.start_time = datetime.now()
        
        # Contadores de eventos
        self.counters = defaultdict(int)
        
        # Configuración de alertas
        self.alert_thresholds = {
            'query_time': 5.0,  # segundos
            'error_rate': 0.1,  # 10% de errores
            'connection_usage': 0.8,  # 80% de conexiones máximas
            'cache_hit_ratio': 90.0,  # mínimo 90%
            'failed_queries_per_minute': 10
        }
        
        monitor_logger.info("MetricsCollector inicializado")
    
    def record_metric(self, metric_name: str, value: float, metadata: Dict[str, Any] = None) -> None:
        """
        Registra un punto de métrica.
        
        Args:
            metric_name: Nombre de la métrica
            value: Valor de la métrica
            metadata: Metadatos adicionales
        """
        point = MetricPoint(
            timestamp=datetime.now(),
            value=value,
            metadata=metadata or {}
        )
        
        self.metrics[metric_name].append(point)
        
        # Verificar alertas
        self._check_alerts(metric_name, value, metadata)
        
        monitor_logger.debug(f"Métrica registrada: {metric_name} = {value}")
    
    def increment_counter(self, counter_name: str, increment: int = 1) -> None:
        """
        Incrementa un contador.
        
        Args:
            counter_name: Nombre del contador
            increment: Cantidad a incrementar
        """
        self.counters[counter_name] += increment
        monitor_logger.debug(f"Contador incrementado: {counter_name} = {self.counters[counter_name]}")
    
    def get_metric_summary(self, metric_name: str, minutes: int = 60) -> Dict[str, Any]:
        """
        Obtiene un resumen de una métrica en un período de tiempo.
        
        Args:
            metric_name: Nombre de la métrica
            minutes: Período en minutos
            
        Returns:
            Diccionario con estadísticas de la métrica
        """
        if metric_name not in self.metrics:
            return {'error': f'Métrica {metric_name} no encontrada'}
        
        cutoff_time = datetime.now() - timedelta(minutes=minutes)
        recent_points = [
            point for point in self.metrics[metric_name]
            if point.timestamp >= cutoff_time
        ]
        
        if not recent_points:
            return {'error': f'No hay datos recientes para {metric_name}'}
        
        values = [point.value for point in recent_points]
        
        return {
            'metric_name': metric_name,
            'period_minutes': minutes,
            'count': len(values),
            'min': min(values),
            'max': max(values),
            'avg': sum(values) / len(values),
            'latest': values[-1] if values else None,
            'first_timestamp': recent_points[0].timestamp.isoformat(),
            'last_timestamp': recent_points[-1].timestamp.isoformat()
        }
    
    def get_all_metrics_summary(self, minutes: int = 60) -> Dict[str, Any]:
        """
        Obtiene un resumen de todas las métricas.
        
        Args:
            minutes: Período en minutos
            
        Returns:
            Diccionario con resumen de todas las métricas
        """
        summary = {
            'period_minutes': minutes,
            'generated_at': datetime.now().isoformat(),
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds(),
            'metrics': {},
            'counters': dict(self.counters),
            'active_alerts': len([a for a in self.alerts if not a.resolved])
        }
        
        for metric_name in self.metrics.keys():
            summary['metrics'][metric_name] = self.get_metric_summary(metric_name, minutes)
        
        return summary
    
    def _check_alerts(self, metric_name: str, value: float, metadata: Dict[str, Any] = None) -> None:
        """
        Verifica si se deben generar alertas basadas en la métrica.
        
        Args:
            metric_name: Nombre de la métrica
            value: Valor de la métrica
            metadata: Metadatos adicionales
        """
        alerts_generated = []
        
        # Verificar tiempo de consulta
        if metric_name == 'query_execution_time' and value > self.alert_thresholds['query_time']:
            alert = Alert(
                id=f"slow_query_{int(time.time())}",
                level="WARNING",
                message=f"Consulta lenta detectada: {value:.2f}s (umbral: {self.alert_thresholds['query_time']}s)",
                timestamp=datetime.now(),
                metadata={'query_time': value, 'threshold': self.alert_thresholds['query_time']}
            )
            alerts_generated.append(alert)
        
        # Verificar ratio de cache
        if metric_name == 'cache_hit_ratio' and value < self.alert_thresholds['cache_hit_ratio']:
            alert = Alert(
                id=f"low_cache_ratio_{int(time.time())}",
                level="WARNING",
                message=f"Cache hit ratio bajo: {value:.1f}% (mínimo: {self.alert_thresholds['cache_hit_ratio']}%)",
                timestamp=datetime.now(),
                metadata={'cache_ratio': value, 'threshold': self.alert_thresholds['cache_hit_ratio']}
            )
            alerts_generated.append(alert)
        
        # Verificar uso de conexiones
        if metric_name == 'connection_usage_ratio' and value > self.alert_thresholds['connection_usage']:
            alert = Alert(
                id=f"high_connection_usage_{int(time.time())}",
                level="ERROR",
                message=f"Alto uso de conexiones: {value:.1%} (umbral: {self.alert_thresholds['connection_usage']:.1%})",
                timestamp=datetime.now(),
                metadata={'usage_ratio': value, 'threshold': self.alert_thresholds['connection_usage']}
            )
            alerts_generated.append(alert)
        
        # Agregar alertas generadas
        for alert in alerts_generated:
            self.alerts.append(alert)
            monitor_logger.warning(f"Alerta generada: {alert.level} - {alert.message}")
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """
        Obtiene todas las alertas activas.
        
        Returns:
            Lista de alertas activas
        """
        active_alerts = [alert for alert in self.alerts if not alert.resolved]
        
        return [
            {
                'id': alert.id,
                'level': alert.level,
                'message': alert.message,
                'timestamp': alert.timestamp.isoformat(),
                'metadata': alert.metadata
            }
            for alert in active_alerts
        ]
    
    def resolve_alert(self, alert_id: str) -> bool:
        """
        Marca una alerta como resuelta.
        
        Args:
            alert_id: ID de la alerta a resolver
            
        Returns:
            True si la alerta fue encontrada y resuelta
        """
        for alert in self.alerts:
            if alert.id == alert_id and not alert.resolved:
                alert.resolved = True
                monitor_logger.info(f"Alerta resuelta: {alert_id}")
                return True
        
        return False
    
    def cleanup_old_data(self, hours: int = 24) -> None:
        """
        Limpia datos antiguos de métricas y alertas.
        
        Args:
            hours: Horas de datos a mantener
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        # Limpiar métricas antiguas
        for metric_name in self.metrics:
            original_count = len(self.metrics[metric_name])
            self.metrics[metric_name] = deque(
                [point for point in self.metrics[metric_name] if point.timestamp >= cutoff_time],
                maxlen=self.max_points
            )
            cleaned_count = original_count - len(self.metrics[metric_name])
            if cleaned_count > 0:
                monitor_logger.debug(f"Limpiados {cleaned_count} puntos antiguos de {metric_name}")
        
        # Limpiar alertas antiguas resueltas
        original_alert_count = len(self.alerts)
        self.alerts = [
            alert for alert in self.alerts
            if not alert.resolved or alert.timestamp >= cutoff_time
        ]
        cleaned_alert_count = original_alert_count - len(self.alerts)
        if cleaned_alert_count > 0:
            monitor_logger.debug(f"Limpiadas {cleaned_alert_count} alertas antiguas")


class PerformanceMonitor:
    """
    Monitor de performance del servidor MCP.
    
    Monitorea métricas de performance en tiempo real y genera
    reportes de estado del sistema.
    """
    
    def __init__(self, metrics_collector: MetricsCollector):
        """
        Inicializa el monitor de performance.
        
        Args:
            metrics_collector: Instancia del recolector de métricas
        """
        self.metrics = metrics_collector
        self.monitoring_active = False
        self.monitoring_task = None
        self.monitoring_interval = int(os.getenv("MONITORING_INTERVAL", "60"))  # segundos
        
        monitor_logger.info("PerformanceMonitor inicializado")
    
    async def start_monitoring(self) -> None:
        """Inicia el monitoreo automático de performance."""
        if self.monitoring_active:
            monitor_logger.warning("El monitoreo ya está activo")
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        monitor_logger.info("Monitoreo de performance iniciado")
    
    async def stop_monitoring(self) -> None:
        """Detiene el monitoreo automático de performance."""
        if not self.monitoring_active:
            return
        
        self.monitoring_active = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        monitor_logger.info("Monitoreo de performance detenido")
    
    async def _monitoring_loop(self) -> None:
        """Loop principal de monitoreo."""
        while self.monitoring_active:
            try:
                await self._collect_system_metrics()
                await asyncio.sleep(self.monitoring_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                monitor_logger.error(f"Error en loop de monitoreo: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    async def _collect_system_metrics(self) -> None:
        """Recopila métricas del sistema."""
        try:
            # Métricas de memoria (simuladas - en producción usar psutil)
            import psutil
            
            # CPU y memoria
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            self.metrics.record_metric('cpu_usage_percent', cpu_percent)
            self.metrics.record_metric('memory_usage_percent', memory.percent)
            self.metrics.record_metric('memory_available_mb', memory.available / 1024 / 1024)
            
            # Métricas de disco
            disk = psutil.disk_usage('/')
            self.metrics.record_metric('disk_usage_percent', disk.percent)
            
            monitor_logger.debug("Métricas del sistema recopiladas")
            
        except ImportError:
            # Si psutil no está disponible, usar métricas simuladas
            self.metrics.record_metric('cpu_usage_percent', 15.0)
            self.metrics.record_metric('memory_usage_percent', 45.0)
            self.metrics.record_metric('memory_available_mb', 2048.0)
            self.metrics.record_metric('disk_usage_percent', 60.0)
            
            monitor_logger.debug("Métricas del sistema simuladas (psutil no disponible)")
        except Exception as e:
            monitor_logger.error(f"Error recopilando métricas del sistema: {e}")
    
    def record_query_metrics(self, execution_time: float, success: bool, query_type: str = "SELECT") -> None:
        """
        Registra métricas de ejecución de consultas.
        
        Args:
            execution_time: Tiempo de ejecución en segundos
            success: Si la consulta fue exitosa
            query_type: Tipo de consulta
        """
        self.metrics.record_metric('query_execution_time', execution_time, {'query_type': query_type})
        
        if success:
            self.metrics.increment_counter('successful_queries')
        else:
            self.metrics.increment_counter('failed_queries')
        
        self.metrics.increment_counter(f'queries_{query_type.lower()}')
    
    def record_plot_metrics(self, generation_time: float, plot_type: str, success: bool, data_points: int = 0) -> None:
        """
        Registra métricas de generación de gráficos.
        
        Args:
            generation_time: Tiempo de generación en segundos
            plot_type: Tipo de gráfico generado
            success: Si la generación fue exitosa
            data_points: Número de puntos de datos procesados
        """
        self.metrics.record_metric('plot_generation_time', generation_time, {
            'plot_type': plot_type,
            'data_points': data_points
        })
        
        if success:
            self.metrics.increment_counter('successful_plots')
            self.metrics.increment_counter(f'plots_{plot_type}')
        else:
            self.metrics.increment_counter('failed_plots')
    
    def record_security_event(self, event_type: str, severity: str = "INFO") -> None:
        """
        Registra eventos de seguridad.
        
        Args:
            event_type: Tipo de evento de seguridad
            severity: Severidad del evento
        """
        self.metrics.increment_counter(f'security_events_{event_type.lower()}')
        self.metrics.increment_counter(f'security_events_{severity.lower()}')
        
        # Generar alerta si es un evento crítico
        if severity in ['ERROR', 'CRITICAL']:
            alert = Alert(
                id=f"security_{event_type}_{int(time.time())}",
                level=severity,
                message=f"Evento de seguridad: {event_type}",
                timestamp=datetime.now(),
                metadata={'event_type': event_type, 'severity': severity}
            )
            self.metrics.alerts.append(alert)
    
    def get_performance_report(self, minutes: int = 60) -> Dict[str, Any]:
        """
        Genera un reporte de performance del sistema.
        
        Args:
            minutes: Período en minutos para el reporte
            
        Returns:
            Diccionario con el reporte de performance
        """
        summary = self.metrics.get_all_metrics_summary(minutes)
        
        # Calcular métricas derivadas
        total_queries = self.metrics.counters.get('successful_queries', 0) + self.metrics.counters.get('failed_queries', 0)
        error_rate = (self.metrics.counters.get('failed_queries', 0) / total_queries) if total_queries > 0 else 0
        
        # Agregar información adicional
        report = {
            'report_generated_at': datetime.now().isoformat(),
            'period_minutes': minutes,
            'system_uptime_seconds': summary['uptime_seconds'],
            'performance_summary': {
                'total_queries': total_queries,
                'successful_queries': self.metrics.counters.get('successful_queries', 0),
                'failed_queries': self.metrics.counters.get('failed_queries', 0),
                'error_rate_percent': error_rate * 100,
                'total_plots_generated': self.metrics.counters.get('successful_plots', 0),
                'failed_plots': self.metrics.counters.get('failed_plots', 0)
            },
            'metrics_summary': summary['metrics'],
            'counters': summary['counters'],
            'active_alerts': self.metrics.get_active_alerts(),
            'system_health': self._assess_system_health()
        }
        
        return report
    
    def _assess_system_health(self) -> Dict[str, Any]:
        """
        Evalúa la salud general del sistema.
        
        Returns:
            Diccionario con evaluación de salud del sistema
        """
        health_score = 100
        issues = []
        
        # Verificar alertas activas
        active_alerts = self.metrics.get_active_alerts()
        critical_alerts = [a for a in active_alerts if a['level'] == 'CRITICAL']
        error_alerts = [a for a in active_alerts if a['level'] == 'ERROR']
        warning_alerts = [a for a in active_alerts if a['level'] == 'WARNING']
        
        if critical_alerts:
            health_score -= 30
            issues.append(f"{len(critical_alerts)} alertas críticas activas")
        
        if error_alerts:
            health_score -= 20
            issues.append(f"{len(error_alerts)} alertas de error activas")
        
        if warning_alerts:
            health_score -= 10
            issues.append(f"{len(warning_alerts)} alertas de advertencia activas")
        
        # Verificar métricas recientes
        recent_metrics = self.metrics.get_all_metrics_summary(15)  # últimos 15 minutos
        
        # Determinar estado general
        if health_score >= 90:
            status = "EXCELLENT"
        elif health_score >= 75:
            status = "GOOD"
        elif health_score >= 50:
            status = "FAIR"
        elif health_score >= 25:
            status = "POOR"
        else:
            status = "CRITICAL"
        
        return {
            'status': status,
            'health_score': max(0, health_score),
            'issues': issues,
            'recommendations': self._get_health_recommendations(health_score, issues)
        }
    
    def _get_health_recommendations(self, health_score: int, issues: List[str]) -> List[str]:
        """
        Genera recomendaciones basadas en la salud del sistema.
        
        Args:
            health_score: Puntuación de salud del sistema
            issues: Lista de problemas identificados
            
        Returns:
            Lista de recomendaciones
        """
        recommendations = []
        
        if health_score < 50:
            recommendations.append("Revisar inmediatamente las alertas críticas y de error")
            recommendations.append("Considerar reiniciar el servidor si los problemas persisten")
        
        if "alertas críticas" in str(issues):
            recommendations.append("Investigar y resolver alertas críticas de inmediato")
        
        if "conexiones" in str(issues):
            recommendations.append("Monitorear el uso de conexiones y considerar aumentar el pool")
        
        if "cache" in str(issues):
            recommendations.append("Revisar configuración de cache de PostgreSQL")
        
        if health_score >= 90:
            recommendations.append("Sistema funcionando óptimamente")
        
        return recommendations


# Instancia global del sistema de monitoreo
metrics_collector = MetricsCollector()
performance_monitor = PerformanceMonitor(metrics_collector)
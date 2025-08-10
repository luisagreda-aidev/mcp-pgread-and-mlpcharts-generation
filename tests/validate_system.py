#!/usr/bin/env python3
"""
Script de validación completa del sistema MCP PostgreSQL.

Este script ejecuta una validación exhaustiva de todas las funcionalidades
del servidor MCP según las especificaciones de la documentación técnica.
"""

import os
import sys
import asyncio
import subprocess
import time
import json
from pathlib import Path
from typing import Dict, List, Any, Tuple

# Agregar src al path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

# Colores para output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'


class SystemValidator:
    """Validador completo del sistema MCP PostgreSQL."""
    
    def __init__(self):
        """Inicializar el validador."""
        self.results = {
            'passed': 0,
            'failed': 0,
            'warnings': 0,
            'tests': []
        }
        self.start_time = time.time()
    
    def print_header(self, title: str):
        """Imprimir encabezado de sección."""
        print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}")
        print(f"{Colors.BOLD}{Colors.BLUE} {title}{Colors.END}")
        print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}")
    
    def print_test(self, name: str, status: str, details: str = ""):
        """Imprimir resultado de test."""
        if status == "PASS":
            icon = f"{Colors.GREEN}✅{Colors.END}"
            self.results['passed'] += 1
        elif status == "FAIL":
            icon = f"{Colors.RED}❌{Colors.END}"
            self.results['failed'] += 1
        elif status == "WARN":
            icon = f"{Colors.YELLOW}⚠️{Colors.END}"
            self.results['warnings'] += 1
        else:
            icon = f"{Colors.CYAN}ℹ️{Colors.END}"
        
        print(f"{icon} {name}")
        if details:
            print(f"   {Colors.WHITE}{details}{Colors.END}")
        
        self.results['tests'].append({
            'name': name,
            'status': status,
            'details': details
        })
    
    def validate_project_structure(self) -> bool:
        """Validar estructura del proyecto."""
        self.print_header("VALIDACIÓN DE ESTRUCTURA DEL PROYECTO")
        
        required_files = [
            'src/mcp_server.py',
            'src/visualization.py',
            'src/monitoring.py',
            'src/logging_config.py',
            'requirements.txt',
            '.env.example',
            'README.md',
            'TASKS.md',
            'config/setup_database.sql'
        ]
        
        required_dirs = [
            'src',
            'tests',
            'config',
            'docs'
        ]
        
        all_passed = True
        
        # Verificar directorios
        for directory in required_dirs:
            if os.path.isdir(directory):
                self.print_test(f"Directorio {directory}", "PASS")
            else:
                self.print_test(f"Directorio {directory}", "FAIL", "Directorio faltante")
                all_passed = False
        
        # Verificar archivos
        for file_path in required_files:
            if os.path.isfile(file_path):
                size = os.path.getsize(file_path)
                self.print_test(f"Archivo {file_path}", "PASS", f"Tamaño: {size} bytes")
            else:
                self.print_test(f"Archivo {file_path}", "FAIL", "Archivo faltante")
                all_passed = False
        
        return all_passed
    
    def validate_dependencies(self) -> bool:
        """Validar dependencias del proyecto."""
        self.print_header("VALIDACIÓN DE DEPENDENCIAS")
        
        required_packages = [
            'asyncpg',
            'matplotlib',
            'pandas',
            'numpy',
            'sqlglot',
            'pydantic',
            'psutil',
            'pytest'
        ]
        
        all_passed = True
        
        for package in required_packages:
            try:
                __import__(package)
                self.print_test(f"Paquete {package}", "PASS")
            except ImportError as e:
                self.print_test(f"Paquete {package}", "FAIL", f"No instalado: {e}")
                all_passed = False
        
        # Verificar versiones específicas
        try:
            import matplotlib
            version = matplotlib.__version__
            if version >= '3.8.0':
                self.print_test("Matplotlib versión", "PASS", f"v{version}")
            else:
                self.print_test("Matplotlib versión", "WARN", f"v{version} < 3.8.0")
        except Exception as e:
            self.print_test("Matplotlib versión", "FAIL", str(e))
            all_passed = False
        
        return all_passed
    
    def validate_code_imports(self) -> bool:
        """Validar que todos los módulos se importan correctamente."""
        self.print_header("VALIDACIÓN DE IMPORTACIONES")
        
        modules_to_test = [
            ('mcp_server', 'src.mcp_server'),
            ('visualization', 'src.visualization'),
            ('monitoring', 'src.monitoring'),
            ('logging_config', 'src.logging_config')
        ]
        
        all_passed = True
        
        for module_name, import_path in modules_to_test:
            try:
                module = __import__(import_path, fromlist=[module_name])
                self.print_test(f"Importación {module_name}", "PASS")
                
                # Verificar clases/funciones principales
                if module_name == 'mcp_server':
                    if hasattr(module, 'Database') and hasattr(module, 'mcp'):
                        self.print_test(f"Clases principales {module_name}", "PASS")
                    else:
                        self.print_test(f"Clases principales {module_name}", "FAIL", "Clases faltantes")
                        all_passed = False
                
                elif module_name == 'visualization':
                    if hasattr(module, 'PlotGenerator') and hasattr(module, 'PlotConfig'):
                        self.print_test(f"Clases principales {module_name}", "PASS")
                    else:
                        self.print_test(f"Clases principales {module_name}", "FAIL", "Clases faltantes")
                        all_passed = False
                
                elif module_name == 'monitoring':
                    if hasattr(module, 'MetricsCollector') and hasattr(module, 'PerformanceMonitor'):
                        self.print_test(f"Clases principales {module_name}", "PASS")
                    else:
                        self.print_test(f"Clases principales {module_name}", "FAIL", "Clases faltantes")
                        all_passed = False
                        
            except Exception as e:
                self.print_test(f"Importación {module_name}", "FAIL", str(e))
                all_passed = False
        
        return all_passed
    
    def validate_configuration(self) -> bool:
        """Validar configuración del sistema."""
        self.print_header("VALIDACIÓN DE CONFIGURACIÓN")
        
        all_passed = True
        
        # Verificar archivo .env.example
        if os.path.isfile('.env.example'):
            with open('.env.example', 'r') as f:
                env_content = f.read()
            
            required_vars = [
                'DB_HOST', 'DB_PORT', 'DB_NAME', 'DB_USER', 'DB_PASSWORD',
                'MCP_SERVER_NAME', 'QUERY_TIMEOUT', 'MAX_ROWS_LIMIT'
            ]
            
            for var in required_vars:
                if var in env_content:
                    self.print_test(f"Variable de entorno {var}", "PASS")
                else:
                    self.print_test(f"Variable de entorno {var}", "FAIL", "Variable faltante en .env.example")
                    all_passed = False
        else:
            self.print_test("Archivo .env.example", "FAIL", "Archivo faltante")
            all_passed = False
        
        # Verificar configuración por defecto
        try:
            from src.mcp_server import db_config
            
            if hasattr(db_config, 'host') and hasattr(db_config, 'port'):
                self.print_test("Configuración de BD", "PASS", f"Host: {db_config.host}:{db_config.port}")
            else:
                self.print_test("Configuración de BD", "FAIL", "Configuración incompleta")
                all_passed = False
                
        except Exception as e:
            self.print_test("Configuración de BD", "FAIL", str(e))
            all_passed = False
        
        return all_passed
    
    def validate_security_features(self) -> bool:
        """Validar características de seguridad."""
        self.print_header("VALIDACIÓN DE CARACTERÍSTICAS DE SEGURIDAD")
        
        all_passed = True
        
        try:
            from src.mcp_server import Database
            from unittest.mock import AsyncMock
            
            # Test validación SQL
            database = Database(AsyncMock())
            
            # Consultas que deberían ser rechazadas
            malicious_queries = [
                "DROP TABLE users",
                "INSERT INTO users VALUES ('hack')",
                "UPDATE users SET password = 'hack'",
                "DELETE FROM users"
            ]
            
            for query in malicious_queries:
                try:
                    database._validate_sql_query(query)
                    self.print_test(f"Bloqueo SQL: {query[:20]}...", "FAIL", "Consulta maliciosa permitida")
                    all_passed = False
                except ValueError:
                    self.print_test(f"Bloqueo SQL: {query[:20]}...", "PASS")
            
            # Consultas que deberían ser permitidas
            safe_queries = [
                "SELECT * FROM users",
                "SELECT COUNT(*) FROM products"
            ]
            
            for query in safe_queries:
                try:
                    database._validate_sql_query(query)
                    self.print_test(f"Permitir SQL: {query[:20]}...", "PASS")
                except ValueError:
                    self.print_test(f"Permitir SQL: {query[:20]}...", "FAIL", "Consulta segura rechazada")
                    all_passed = False
            
            # Verificar configuración de timeouts
            if database.query_timeout > 0 and database.query_timeout <= 60:
                self.print_test("Timeout de consultas", "PASS", f"{database.query_timeout}s")
            else:
                self.print_test("Timeout de consultas", "WARN", f"Timeout: {database.query_timeout}s")
            
            # Verificar límite de filas
            if database.max_rows_limit > 0 and database.max_rows_limit <= 50000:
                self.print_test("Límite de filas", "PASS", f"{database.max_rows_limit} filas")
            else:
                self.print_test("Límite de filas", "WARN", f"Límite: {database.max_rows_limit} filas")
                
        except Exception as e:
            self.print_test("Validación de seguridad", "FAIL", str(e))
            all_passed = False
        
        return all_passed
    
    def validate_visualization_features(self) -> bool:
        """Validar características de visualización."""
        self.print_header("VALIDACIÓN DE CARACTERÍSTICAS DE VISUALIZACIÓN")
        
        all_passed = True
        
        try:
            from src.visualization import PlotGenerator, create_plot_config_from_json
            
            generator = PlotGenerator()
            
            # Verificar tipos de gráficos soportados
            expected_types = ['line', 'bar', 'scatter', 'hist', 'pie', 'area', 'box', 'heatmap']
            
            for plot_type in expected_types:
                if plot_type in generator.supported_types:
                    self.print_test(f"Tipo de gráfico {plot_type}", "PASS")
                else:
                    self.print_test(f"Tipo de gráfico {plot_type}", "FAIL", "Tipo no soportado")
                    all_passed = False
            
            # Test configuración JSON
            test_config = {
                "plot_type": "bar",
                "x_column": "test_x",
                "y_column": "test_y",
                "title": "Test Chart"
            }
            
            try:
                config = create_plot_config_from_json(json.dumps(test_config))
                self.print_test("Configuración JSON", "PASS")
            except Exception as e:
                self.print_test("Configuración JSON", "FAIL", str(e))
                all_passed = False
            
            # Verificar configuración de matplotlib
            import matplotlib
            backend = matplotlib.get_backend()
            if backend == 'Agg':
                self.print_test("Matplotlib backend", "PASS", f"Backend: {backend}")
            else:
                self.print_test("Matplotlib backend", "WARN", f"Backend: {backend} (esperado: Agg)")
                
        except Exception as e:
            self.print_test("Validación de visualización", "FAIL", str(e))
            all_passed = False
        
        return all_passed
    
    def validate_monitoring_features(self) -> bool:
        """Validar características de monitoreo."""
        self.print_header("VALIDACIÓN DE CARACTERÍSTICAS DE MONITOREO")
        
        all_passed = True
        
        try:
            from src.monitoring import MetricsCollector, PerformanceMonitor
            
            # Test MetricsCollector
            collector = MetricsCollector()
            collector.record_metric('test_metric', 42.0)
            collector.increment_counter('test_counter')
            
            if 'test_metric' in collector.metrics:
                self.print_test("Recolección de métricas", "PASS")
            else:
                self.print_test("Recolección de métricas", "FAIL", "Métrica no registrada")
                all_passed = False
            
            if collector.counters['test_counter'] == 1:
                self.print_test("Contadores", "PASS")
            else:
                self.print_test("Contadores", "FAIL", "Contador no incrementado")
                all_passed = False
            
            # Test PerformanceMonitor
            monitor = PerformanceMonitor(collector)
            monitor.record_query_metrics(0.5, True)
            
            if collector.counters['successful_queries'] == 1:
                self.print_test("Monitoreo de consultas", "PASS")
            else:
                self.print_test("Monitoreo de consultas", "FAIL", "Métrica no registrada")
                all_passed = False
            
            # Test generación de reportes
            report = monitor.get_performance_report()
            if 'performance_summary' in report and 'system_health' in report:
                self.print_test("Generación de reportes", "PASS")
            else:
                self.print_test("Generación de reportes", "FAIL", "Reporte incompleto")
                all_passed = False
                
        except Exception as e:
            self.print_test("Validación de monitoreo", "FAIL", str(e))
            all_passed = False
        
        return all_passed
    
    def run_unit_tests(self) -> bool:
        """Ejecutar tests unitarios."""
        self.print_header("EJECUCIÓN DE TESTS UNITARIOS")
        
        test_files = [
            'tests/test_basic_functionality.py',
            'tests/test_visualization.py',
            'tests/test_monitoring.py',
            'tests/test_integration.py',
            'tests/test_security.py'
        ]
        
        all_passed = True
        
        for test_file in test_files:
            if os.path.isfile(test_file):
                try:
                    # Ejecutar pytest para el archivo específico
                    result = subprocess.run([
                        sys.executable, '-m', 'pytest', test_file, '-v', '--tb=short'
                    ], capture_output=True, text=True, timeout=60)
                    
                    if result.returncode == 0:
                        self.print_test(f"Tests {test_file}", "PASS", "Todos los tests pasaron")
                    else:
                        self.print_test(f"Tests {test_file}", "FAIL", "Algunos tests fallaron")
                        all_passed = False
                        
                except subprocess.TimeoutExpired:
                    self.print_test(f"Tests {test_file}", "FAIL", "Timeout en ejecución")
                    all_passed = False
                except Exception as e:
                    self.print_test(f"Tests {test_file}", "FAIL", str(e))
                    all_passed = False
            else:
                self.print_test(f"Tests {test_file}", "WARN", "Archivo de test no encontrado")
        
        return all_passed
    
    def validate_documentation(self) -> bool:
        """Validar documentación."""
        self.print_header("VALIDACIÓN DE DOCUMENTACIÓN")
        
        all_passed = True
        
        doc_files = [
            ('README.md', 'Documentación principal'),
            ('TASKS.md', 'Plan de desarrollo'),
            ('DEVELOPMENT_STATUS_UPDATED.md', 'Estado del desarrollo')
        ]
        
        for file_path, description in doc_files:
            if os.path.isfile(file_path):
                size = os.path.getsize(file_path)
                if size > 1000:  # Al menos 1KB de contenido
                    self.print_test(description, "PASS", f"Tamaño: {size} bytes")
                else:
                    self.print_test(description, "WARN", f"Archivo pequeño: {size} bytes")
            else:
                self.print_test(description, "FAIL", "Archivo faltante")
                all_passed = False
        
        return all_passed
    
    def print_summary(self):
        """Imprimir resumen final."""
        total_time = time.time() - self.start_time
        
        self.print_header("RESUMEN DE VALIDACIÓN")
        
        total_tests = self.results['passed'] + self.results['failed'] + self.results['warnings']
        
        print(f"{Colors.BOLD}Tiempo total: {total_time:.2f} segundos{Colors.END}")
        print(f"{Colors.BOLD}Tests ejecutados: {total_tests}{Colors.END}")
        print(f"{Colors.GREEN}✅ Pasaron: {self.results['passed']}{Colors.END}")
        print(f"{Colors.RED}❌ Fallaron: {self.results['failed']}{Colors.END}")
        print(f"{Colors.YELLOW}⚠️ Advertencias: {self.results['warnings']}{Colors.END}")
        
        if self.results['failed'] == 0:
            print(f"\n{Colors.BOLD}{Colors.GREEN}🎉 VALIDACIÓN EXITOSA - Sistema listo para producción{Colors.END}")
            return True
        else:
            print(f"\n{Colors.BOLD}{Colors.RED}❌ VALIDACIÓN FALLIDA - Revisar errores antes de continuar{Colors.END}")
            return False
    
    def run_full_validation(self) -> bool:
        """Ejecutar validación completa del sistema."""
        print(f"{Colors.BOLD}{Colors.PURPLE}🔍 INICIANDO VALIDACIÓN COMPLETA DEL SISTEMA MCP POSTGRESQL{Colors.END}")
        
        validation_steps = [
            ("Estructura del proyecto", self.validate_project_structure),
            ("Dependencias", self.validate_dependencies),
            ("Importaciones de código", self.validate_code_imports),
            ("Configuración", self.validate_configuration),
            ("Características de seguridad", self.validate_security_features),
            ("Características de visualización", self.validate_visualization_features),
            ("Características de monitoreo", self.validate_monitoring_features),
            ("Tests unitarios", self.run_unit_tests),
            ("Documentación", self.validate_documentation)
        ]
        
        all_validations_passed = True
        
        for step_name, validation_func in validation_steps:
            try:
                if not validation_func():
                    all_validations_passed = False
            except Exception as e:
                self.print_test(f"Error en {step_name}", "FAIL", str(e))
                all_validations_passed = False
        
        return self.print_summary() and all_validations_passed


def main():
    """Función principal."""
    validator = SystemValidator()
    
    try:
        success = validator.run_full_validation()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}⚠️ Validación interrumpida por el usuario{Colors.END}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.RED}❌ Error inesperado durante la validación: {e}{Colors.END}")
        sys.exit(1)


if __name__ == "__main__":
    main()
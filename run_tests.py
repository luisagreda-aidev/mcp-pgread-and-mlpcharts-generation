#!/usr/bin/env python3
"""
Script para ejecutar todos los tests del servidor MCP PostgreSQL.

Este script ejecuta una suite completa de tests incluyendo:
- Tests unitarios básicos
- Tests de visualización
- Tests de monitoreo
- Tests de integración
- Tests de seguridad
- Tests de performance
"""

import os
import sys
import subprocess
import time
from pathlib import Path


def print_header(title: str):
    """Imprimir encabezado de sección."""
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60)


def run_command(command: list, description: str) -> bool:
    """Ejecutar comando y mostrar resultado."""
    print(f"\n🔄 {description}...")
    
    try:
        start_time = time.time()
        result = subprocess.run(command, capture_output=True, text=True, timeout=300)
        execution_time = time.time() - start_time
        
        if result.returncode == 0:
            print(f"✅ {description} - Completado en {execution_time:.2f}s")
            if result.stdout:
                print("📋 Output:")
                print(result.stdout)
            return True
        else:
            print(f"❌ {description} - Falló en {execution_time:.2f}s")
            if result.stderr:
                print("🚨 Error:")
                print(result.stderr)
            if result.stdout:
                print("📋 Output:")
                print(result.stdout)
            return False
            
    except subprocess.TimeoutExpired:
        print(f"⏰ {description} - Timeout después de 5 minutos")
        return False
    except Exception as e:
        print(f"💥 {description} - Error: {e}")
        return False


def main():
    """Función principal."""
    print("🧪 EJECUTANDO SUITE COMPLETA DE TESTS - SERVIDOR MCP POSTGRESQL")
    
    # Verificar que estamos en el directorio correcto
    if not os.path.isfile('src/mcp_server.py'):
        print("❌ Error: Ejecutar desde el directorio raíz del proyecto")
        sys.exit(1)
    
    start_time = time.time()
    results = []
    
    # 1. Linting y formato de código
    print_header("ANÁLISIS DE CÓDIGO")
    
    # Verificar formato con black
    results.append(run_command([
        sys.executable, '-m', 'black', '--check', '--diff', 'src/', 'tests/'
    ], "Verificación de formato (black)"))
    
    # Análisis estático con flake8
    results.append(run_command([
        sys.executable, '-m', 'flake8', 'src/', 'tests/', '--max-line-length=100', '--ignore=E203,W503'
    ], "Análisis estático (flake8)"))
    
    # 2. Tests unitarios básicos
    print_header("TESTS UNITARIOS BÁSICOS")
    
    results.append(run_command([
        sys.executable, '-m', 'pytest', 'tests/test_basic_functionality.py', '-v'
    ], "Tests de funcionalidad básica"))
    
    # 3. Tests de visualización
    print_header("TESTS DE VISUALIZACIÓN")
    
    results.append(run_command([
        sys.executable, '-m', 'pytest', 'tests/test_visualization.py', '-v'
    ], "Tests de generación de gráficos"))
    
    # 4. Tests de monitoreo
    print_header("TESTS DE MONITOREO")
    
    results.append(run_command([
        sys.executable, '-m', 'pytest', 'tests/test_monitoring.py', '-v'
    ], "Tests de sistema de monitoreo"))
    
    # 5. Tests de integración
    print_header("TESTS DE INTEGRACIÓN")
    
    results.append(run_command([
        sys.executable, '-m', 'pytest', 'tests/test_integration.py', '-v'
    ], "Tests de integración de componentes"))
    
    # 6. Tests de seguridad
    print_header("TESTS DE SEGURIDAD")
    
    results.append(run_command([
        sys.executable, '-m', 'pytest', 'tests/test_security.py', '-v'
    ], "Tests de seguridad y validación SQL"))
    
    # 7. Tests de performance
    print_header("TESTS DE PERFORMANCE")
    
    results.append(run_command([
        sys.executable, '-m', 'pytest', 'tests/test_performance.py', '-v', '-m', 'not slow'
    ], "Tests de performance (rápidos)"))
    
    # 8. Cobertura de código
    print_header("ANÁLISIS DE COBERTURA")
    
    results.append(run_command([
        sys.executable, '-m', 'pytest', 'tests/', '--cov=src', '--cov-report=term-missing', '--cov-report=html'
    ], "Análisis de cobertura de código"))
    
    # 9. Validación completa del sistema
    print_header("VALIDACIÓN COMPLETA DEL SISTEMA")
    
    results.append(run_command([
        sys.executable, 'tests/validate_system.py'
    ], "Validación completa del sistema"))
    
    # Resumen final
    total_time = time.time() - start_time
    passed = sum(results)
    total = len(results)
    
    print_header("RESUMEN DE EJECUCIÓN")
    
    print(f"⏱️  Tiempo total: {total_time:.2f} segundos")
    print(f"📊 Tests ejecutados: {total}")
    print(f"✅ Pasaron: {passed}")
    print(f"❌ Fallaron: {total - passed}")
    print(f"📈 Tasa de éxito: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("\n🎉 ¡TODOS LOS TESTS PASARON! Sistema listo para producción.")
        
        # Información adicional
        print("\n📋 Próximos pasos:")
        print("   1. Revisar reporte de cobertura en htmlcov/index.html")
        print("   2. Configurar base de datos PostgreSQL")
        print("   3. Ejecutar setup.py para configuración automática")
        print("   4. Iniciar servidor MCP con python src/mcp_server.py")
        
        return True
    else:
        print(f"\n💥 {total - passed} TESTS FALLARON. Revisar errores antes de continuar.")
        
        print("\n🔧 Acciones recomendadas:")
        print("   1. Revisar logs de error arriba")
        print("   2. Corregir problemas identificados")
        print("   3. Ejecutar tests individuales para debugging")
        print("   4. Volver a ejecutar suite completa")
        
        return False


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⚠️ Ejecución interrumpida por el usuario")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Error inesperado: {e}")
        sys.exit(1)
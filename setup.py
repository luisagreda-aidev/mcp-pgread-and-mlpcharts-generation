#!/usr/bin/env python3
"""
Script de configuración automática para el Servidor MCP PostgreSQL.

Este script automatiza la configuración inicial del proyecto siguiendo
las especificaciones de la documentación técnica.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def print_header(title: str):
    """Imprime un encabezado formateado."""
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60)


def print_step(step: str):
    """Imprime un paso de configuración."""
    print(f"\n🔧 {step}")


def print_success(message: str):
    """Imprime un mensaje de éxito."""
    print(f"✅ {message}")


def print_error(message: str):
    """Imprime un mensaje de error."""
    print(f"❌ {message}")


def print_warning(message: str):
    """Imprime un mensaje de advertencia."""
    print(f"⚠️  {message}")


def check_python_version():
    """Verifica que la versión de Python sea compatible."""
    print_step("Verificando versión de Python...")
    
    if sys.version_info < (3, 8):
        print_error(f"Python 3.8+ requerido. Versión actual: {sys.version}")
        return False
    
    print_success(f"Python {sys.version.split()[0]} ✓")
    return True


def check_postgresql():
    """Verifica que PostgreSQL esté disponible."""
    print_step("Verificando PostgreSQL...")
    
    try:
        result = subprocess.run(['psql', '--version'], 
                              capture_output=True, text=True, check=True)
        version = result.stdout.strip()
        print_success(f"PostgreSQL encontrado: {version}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print_error("PostgreSQL no encontrado. Por favor instalar PostgreSQL 12+")
        print("  - Ubuntu/Debian: sudo apt-get install postgresql postgresql-contrib")
        print("  - CentOS/RHEL: sudo yum install postgresql-server postgresql-contrib")
        print("  - macOS: brew install postgresql")
        print("  - Windows: Descargar desde https://www.postgresql.org/download/")
        return False


def create_virtual_environment():
    """Crea y configura el entorno virtual."""
    print_step("Configurando entorno virtual...")
    
    venv_path = Path("venv")
    
    if venv_path.exists():
        print_warning("Entorno virtual ya existe. Saltando creación.")
        return True
    
    try:
        subprocess.run([sys.executable, '-m', 'venv', 'venv'], check=True)
        print_success("Entorno virtual creado")
        return True
    except subprocess.CalledProcessError as e:
        print_error(f"Error creando entorno virtual: {e}")
        return False


def get_pip_command():
    """Obtiene el comando pip correcto para el entorno virtual."""
    if os.name == 'nt':  # Windows
        return os.path.join("venv", "Scripts", "pip")
    else:  # Unix/Linux/macOS
        return os.path.join("venv", "bin", "pip")


def install_dependencies():
    """Instala las dependencias del proyecto."""
    print_step("Instalando dependencias...")
    
    pip_cmd = get_pip_command()
    
    if not os.path.exists(pip_cmd):
        print_error("No se encontró pip en el entorno virtual")
        return False
    
    try:
        # Actualizar pip
        subprocess.run([pip_cmd, 'install', '--upgrade', 'pip'], check=True)
        
        # Instalar dependencias
        subprocess.run([pip_cmd, 'install', '-r', 'requirements.txt'], check=True)
        
        print_success("Dependencias instaladas correctamente")
        return True
    except subprocess.CalledProcessError as e:
        print_error(f"Error instalando dependencias: {e}")
        return False


def setup_environment_file():
    """Configura el archivo de variables de entorno."""
    print_step("Configurando archivo de entorno...")
    
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        print_warning("Archivo .env ya existe. No se sobrescribirá.")
        return True
    
    if not env_example.exists():
        print_error("Archivo .env.example no encontrado")
        return False
    
    try:
        shutil.copy(env_example, env_file)
        print_success("Archivo .env creado desde .env.example")
        print_warning("IMPORTANTE: Editar .env con las credenciales correctas de PostgreSQL")
        return True
    except Exception as e:
        print_error(f"Error creando archivo .env: {e}")
        return False


def check_database_connection():
    """Verifica la conexión a la base de datos."""
    print_step("Verificando conexión a PostgreSQL...")
    
    # Cargar variables de entorno
    env_file = Path(".env")
    if not env_file.exists():
        print_warning("Archivo .env no encontrado. Saltando verificación de conexión.")
        return True
    
    # Leer configuración básica
    db_host = "localhost"
    db_port = "5432"
    db_name = "postgres"
    
    try:
        with open(env_file, 'r') as f:
            for line in f:
                if line.startswith('DB_HOST='):
                    db_host = line.split('=', 1)[1].strip()
                elif line.startswith('DB_PORT='):
                    db_port = line.split('=', 1)[1].strip()
                elif line.startswith('DB_NAME='):
                    db_name = line.split('=', 1)[1].strip()
    except Exception:
        pass
    
    try:
        # Intentar conexión básica
        result = subprocess.run([
            'psql', 
            '-h', db_host, 
            '-p', db_port, 
            '-d', db_name, 
            '-c', 'SELECT version();'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print_success("Conexión a PostgreSQL exitosa")
            return True
        else:
            print_warning("No se pudo conectar a PostgreSQL. Verificar configuración.")
            return True  # No es crítico para el setup
            
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        print_warning("No se pudo verificar conexión a PostgreSQL")
        return True  # No es crítico para el setup


def run_tests():
    """Ejecuta los tests básicos."""
    print_step("Ejecutando tests básicos...")
    
    python_cmd = sys.executable
    if os.name == 'nt':  # Windows
        python_cmd = os.path.join("venv", "Scripts", "python")
    else:  # Unix/Linux/macOS
        python_cmd = os.path.join("venv", "bin", "python")
    
    try:
        result = subprocess.run([
            python_cmd, '-m', 'pytest', 
            'tests/test_basic_functionality.py', 
            '-v'
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print_success("Tests básicos pasaron correctamente")
            return True
        else:
            print_warning("Algunos tests fallaron. Revisar configuración.")
            print(result.stdout)
            print(result.stderr)
            return True  # No es crítico para el setup
            
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        print_warning("No se pudieron ejecutar los tests")
        return True  # No es crítico para el setup


def print_next_steps():
    """Imprime los siguientes pasos para el usuario."""
    print_header("CONFIGURACIÓN COMPLETADA")
    
    print("\n📋 Siguientes pasos:")
    print("\n1. Configurar PostgreSQL:")
    print("   psql -U postgres")
    print("   \\i config/setup_database.sql")
    
    print("\n2. Editar archivo .env con credenciales correctas:")
    print("   DB_PASSWORD=tu_contraseña_segura")
    
    print("\n3. Activar entorno virtual:")
    if os.name == 'nt':  # Windows
        print("   venv\\Scripts\\activate")
    else:  # Unix/Linux/macOS
        print("   source venv/bin/activate")
    
    print("\n4. Ejecutar servidor MCP:")
    print("   python src/mcp_server.py")
    
    print("\n5. El servidor estará disponible en:")
    print("   http://localhost:8000")
    
    print("\n📚 Documentación:")
    print("   - README.md - Guía de uso")
    print("   - TASKS.md - Plan de desarrollo")
    print("   - MCP Python_ Lectura PostgreSQL Dinámica_.md - Documentación técnica")


def main():
    """Función principal del script de configuración."""
    print_header("CONFIGURACIÓN SERVIDOR MCP POSTGRESQL")
    print("Configuración automática siguiendo especificaciones técnicas")
    
    # Lista de pasos de configuración
    steps = [
        ("Verificar Python", check_python_version),
        ("Verificar PostgreSQL", check_postgresql),
        ("Crear entorno virtual", create_virtual_environment),
        ("Instalar dependencias", install_dependencies),
        ("Configurar entorno", setup_environment_file),
        ("Verificar conexión DB", check_database_connection),
        ("Ejecutar tests", run_tests),
    ]
    
    # Ejecutar pasos
    success_count = 0
    for step_name, step_func in steps:
        try:
            if step_func():
                success_count += 1
            else:
                print_error(f"Falló: {step_name}")
        except Exception as e:
            print_error(f"Error en {step_name}: {e}")
    
    # Resumen
    print_header("RESUMEN DE CONFIGURACIÓN")
    print(f"✅ Pasos completados: {success_count}/{len(steps)}")
    
    if success_count >= len(steps) - 2:  # Permitir que fallen tests y conexión DB
        print_success("Configuración básica completada exitosamente")
        print_next_steps()
    else:
        print_error("Configuración incompleta. Revisar errores anteriores.")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
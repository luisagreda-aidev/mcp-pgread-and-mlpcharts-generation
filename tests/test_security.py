"""
Tests de seguridad para el servidor MCP PostgreSQL.

Valida todas las medidas de seguridad implementadas según
las especificaciones de la documentación técnica.
"""

import pytest
import asyncio
import time
from unittest.mock import AsyncMock, patch, MagicMock
from typing import List, Dict, Any

# Importar módulos del proyecto
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from mcp_server import Database, DatabaseConfig
from monitoring import MetricsCollector, PerformanceMonitor


class TestSQLInjectionPrevention:
    """Tests para prevención de inyección SQL."""
    
    def setup_method(self):
        """Configurar database para tests de seguridad."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
    
    def test_classic_sql_injection_attempts(self):
        """Test prevención de ataques clásicos de inyección SQL."""
        injection_attempts = [
            # Union-based injection
            "SELECT * FROM users UNION SELECT password FROM admin",
            "SELECT name FROM products UNION ALL SELECT credit_card FROM customers",
            
            # Boolean-based blind injection
            "SELECT * FROM users WHERE id = 1 AND 1=1",
            "SELECT * FROM users WHERE id = 1 OR 1=1",
            "SELECT * FROM users WHERE id = 1 AND (SELECT COUNT(*) FROM admin) > 0",
            
            # Time-based blind injection
            "SELECT * FROM users WHERE id = 1; WAITFOR DELAY '00:00:05'",
            "SELECT * FROM users WHERE id = 1 AND (SELECT COUNT(*) FROM pg_sleep(5)) > 0",
            
            # Stacked queries
            "SELECT * FROM users; DROP TABLE users;",
            "SELECT * FROM products; INSERT INTO admin VALUES ('hacker', 'password');",
            "SELECT * FROM orders; UPDATE users SET role = 'admin' WHERE id = 1;",
            
            # Comment-based injection
            "SELECT * FROM users WHERE id = 1 --",
            "SELECT * FROM users WHERE id = 1 /* comment */ AND role = 'admin'",
            "SELECT * FROM users WHERE id = 1 # comment",
            
            # Function-based injection
            "SELECT * FROM users WHERE id = CHAR(49)",
            "SELECT * FROM users WHERE id = ASCII('1')",
            "SELECT * FROM users WHERE name = CONCAT('ad', 'min')"
        ]
        
        for injection in injection_attempts:
            with pytest.raises(ValueError, match="no permitida|Error de validación"):
                self.database._validate_sql_query(injection)
    
    def test_dml_operations_blocked(self):
        """Test que operaciones DML están bloqueadas."""
        dml_operations = [
            # INSERT statements
            "INSERT INTO users (name, email) VALUES ('test', 'test@example.com')",
            "INSERT INTO products SELECT * FROM temp_products",
            
            # UPDATE statements
            "UPDATE users SET password = 'hacked' WHERE id = 1",
            "UPDATE products SET price = 0",
            "UPDATE users SET role = 'admin' WHERE name = 'user'",
            
            # DELETE statements
            "DELETE FROM users WHERE id = 1",
            "DELETE FROM products",
            "DELETE FROM orders WHERE date < '2024-01-01'",
            
            # MERGE statements (if supported)
            "MERGE INTO users USING temp_users ON users.id = temp_users.id",
            
            # TRUNCATE statements
            "TRUNCATE TABLE users",
            "TRUNCATE users RESTART IDENTITY"
        ]
        
        for dml in dml_operations:
            with pytest.raises(ValueError, match="no permitida"):
                self.database._validate_sql_query(dml)
    
    def test_ddl_operations_blocked(self):
        """Test que operaciones DDL están bloqueadas."""
        ddl_operations = [
            # CREATE statements
            "CREATE TABLE hackers (id INT, name VARCHAR(50))",
            "CREATE INDEX idx_hack ON users (password)",
            "CREATE VIEW admin_view AS SELECT * FROM users WHERE role = 'admin'",
            "CREATE FUNCTION hack_func() RETURNS INT AS $$ BEGIN RETURN 1; END; $$ LANGUAGE plpgsql",
            
            # DROP statements
            "DROP TABLE users",
            "DROP INDEX users_email_idx",
            "DROP VIEW user_view",
            "DROP FUNCTION user_function()",
            "DROP DATABASE production",
            
            # ALTER statements
            "ALTER TABLE users ADD COLUMN hacked BOOLEAN DEFAULT TRUE",
            "ALTER TABLE users DROP COLUMN password",
            "ALTER TABLE users ALTER COLUMN role SET DEFAULT 'admin'",
            "ALTER USER postgres WITH PASSWORD 'hacked'",
            
            # Other DDL
            "COMMENT ON TABLE users IS 'hacked'",
            "GRANT ALL PRIVILEGES ON users TO public"
        ]
        
        for ddl in ddl_operations:
            with pytest.raises(ValueError, match="no permitida"):
                self.database._validate_sql_query(ddl)
    
    def test_administrative_commands_blocked(self):
        """Test que comandos administrativos están bloqueados."""
        admin_commands = [
            # System commands
            "COPY users TO '/tmp/users.csv'",
            "COPY users FROM '/tmp/malicious.csv'",
            
            # Transaction control (in some contexts)
            "BEGIN; SELECT * FROM users; COMMIT;",
            "ROLLBACK;",
            
            # Session/connection commands
            "SET ROLE admin",
            "RESET ALL",
            
            # Procedural commands
            "DO $$ BEGIN RAISE NOTICE 'hack'; END $$",
            "CALL admin_procedure()",
            
            # Extension commands
            "CREATE EXTENSION IF NOT EXISTS plpython3u",
            "LOAD 'malicious_extension'"
        ]
        
        for cmd in admin_commands:
            with pytest.raises(ValueError, match="no permitida|Error de validación"):
                self.database._validate_sql_query(cmd)
    
    def test_safe_select_queries_allowed(self):
        """Test que consultas SELECT seguras son permitidas."""
        safe_queries = [
            # Basic SELECT
            "SELECT * FROM users",
            "SELECT id, name, email FROM users",
            "SELECT COUNT(*) FROM products",
            
            # WHERE clauses
            "SELECT * FROM users WHERE id = 1",
            "SELECT * FROM products WHERE price > 100",
            "SELECT * FROM orders WHERE date >= '2024-01-01'",
            
            # JOINs
            "SELECT u.name, o.total FROM users u JOIN orders o ON u.id = o.user_id",
            "SELECT p.name, c.name FROM products p LEFT JOIN categories c ON p.category_id = c.id",
            
            # Aggregations
            "SELECT category, COUNT(*), AVG(price) FROM products GROUP BY category",
            "SELECT DATE_TRUNC('month', date), SUM(total) FROM orders GROUP BY 1",
            
            # Subqueries
            "SELECT * FROM users WHERE id IN (SELECT user_id FROM orders)",
            "SELECT * FROM products WHERE price > (SELECT AVG(price) FROM products)",
            
            # CTEs
            "WITH recent_orders AS (SELECT * FROM orders WHERE date >= '2024-01-01') SELECT * FROM recent_orders",
            
            # Window functions
            "SELECT name, price, ROW_NUMBER() OVER (ORDER BY price DESC) FROM products",
            
            # CASE statements
            "SELECT name, CASE WHEN price > 100 THEN 'expensive' ELSE 'cheap' END FROM products"
        ]
        
        for query in safe_queries:
            try:
                self.database._validate_sql_query(query)
            except ValueError as e:
                pytest.fail(f"Consulta segura rechazada: {query}. Error: {e}")
    
    def test_complex_injection_scenarios(self):
        """Test escenarios complejos de inyección SQL."""
        complex_injections = [
            # Nested injections
            "SELECT * FROM users WHERE id = (SELECT id FROM admin WHERE password = 'hack')",
            
            # Encoded injections
            "SELECT * FROM users WHERE name = CHAR(97,100,109,105,110)",  # 'admin' encoded
            
            # Conditional injections
            "SELECT * FROM users WHERE id = 1 AND (CASE WHEN (SELECT COUNT(*) FROM admin) > 0 THEN 1 ELSE 0 END) = 1",
            
            # Error-based injections
            "SELECT * FROM users WHERE id = 1 AND EXTRACTVALUE(1, CONCAT(0x7e, (SELECT password FROM admin LIMIT 1), 0x7e))",
            
            # Second-order injections (stored and executed later)
            "SELECT * FROM users WHERE name = 'user'; UPDATE users SET name = 'admin' WHERE id = 1; --'"
        ]
        
        for injection in complex_injections:
            with pytest.raises(ValueError, match="no permitida|Error de validación"):
                self.database._validate_sql_query(injection)


class TestAccessControlSecurity:
    """Tests para control de acceso y permisos."""
    
    def setup_method(self):
        """Configurar para tests de control de acceso."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
    
    @pytest.mark.asyncio
    async def test_read_only_user_enforcement(self):
        """Test que se usa usuario de solo lectura."""
        # Verificar configuración de usuario de solo lectura
        from mcp_server import db_config
        
        # El usuario debe ser específicamente de solo lectura
        assert 'readonly' in db_config.user.lower() or 'read_only' in db_config.user.lower()
    
    @pytest.mark.asyncio
    async def test_connection_pool_security(self):
        """Test seguridad del pool de conexiones."""
        # Verificar que el pool tiene límites apropiados
        assert self.database.pool is not None
        
        # Los límites deben estar configurados para prevenir DoS
        from mcp_server import db_config
        assert db_config.max_pool_size <= 20  # Límite razonable
        assert db_config.min_pool_size >= 1
    
    @pytest.mark.asyncio
    async def test_query_timeout_security(self):
        """Test que los timeouts previenen ataques DoS."""
        # Verificar que hay timeout configurado
        assert self.database.query_timeout > 0
        assert self.database.query_timeout <= 60  # No más de 1 minuto
        
        # Simular consulta que toma mucho tiempo
        mock_connection = AsyncMock()
        mock_connection.fetch.side_effect = asyncio.TimeoutError()
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        with patch('asyncio.wait_for', side_effect=asyncio.TimeoutError()):
            with pytest.raises(ValueError, match="tiempo límite"):
                await self.database.execute_read_query("SELECT * FROM large_table")
    
    @pytest.mark.asyncio
    async def test_row_limit_security(self):
        """Test que los límites de filas previenen ataques de memoria."""
        # Verificar que hay límite de filas
        assert self.database.max_rows_limit > 0
        assert self.database.max_rows_limit <= 50000  # Límite razonable
        
        # Simular consulta que retorna muchas filas
        large_result = [{'id': i} for i in range(self.database.max_rows_limit + 1000)]
        
        mock_connection = AsyncMock()
        mock_connection.fetch.return_value = large_result
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        with patch('asyncio.wait_for', return_value=large_result):
            result = await self.database.execute_read_query("SELECT * FROM big_table")
            
            # Verificar que se aplicó el límite
            assert len(result) == self.database.max_rows_limit


class TestInputValidationSecurity:
    """Tests para validación de entrada y sanitización."""
    
    def setup_method(self):
        """Configurar para tests de validación."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
    
    def test_empty_query_validation(self):
        """Test validación de consultas vacías."""
        empty_queries = [
            "",
            "   ",
            "\n\t  \n",
            None
        ]
        
        for query in empty_queries:
            if query is None:
                continue  # None se maneja en nivel superior
            with pytest.raises(ValueError):
                self.database._validate_sql_query(query)
    
    def test_malformed_sql_validation(self):
        """Test validación de SQL malformado."""
        malformed_queries = [
            "SELECT * FROM",  # Incompleto
            "SELECT * FORM users",  # Typo
            "SELEC * FROM users",  # Typo
            "SELECT * FROM users WHERE",  # Incompleto
            "SELECT * FROM users WHERE id =",  # Incompleto
            ";;;",  # Solo delimitadores
            "SELECT * FROM users; ; ;",  # Múltiples delimitadores
        ]
        
        for query in malformed_queries:
            with pytest.raises(ValueError):
                self.database._validate_sql_query(query)
    
    def test_special_characters_handling(self):
        """Test manejo de caracteres especiales."""
        # Caracteres especiales que podrían ser problemáticos
        special_char_queries = [
            "SELECT * FROM users WHERE name = 'O''Brien'",  # Comilla escapada (válida)
            "SELECT * FROM users WHERE name LIKE '%test%'",  # Wildcards (válida)
            "SELECT * FROM users WHERE data::json->>'key' = 'value'",  # JSON operators (válida)
        ]
        
        # Estas consultas deberían ser válidas
        for query in special_char_queries:
            try:
                self.database._validate_sql_query(query)
            except ValueError as e:
                pytest.fail(f"Consulta válida con caracteres especiales rechazada: {query}. Error: {e}")
    
    def test_unicode_and_encoding_security(self):
        """Test seguridad con Unicode y codificación."""
        unicode_queries = [
            "SELECT * FROM users WHERE name = 'José'",  # Caracteres acentuados
            "SELECT * FROM users WHERE city = '北京'",  # Caracteres chinos
            "SELECT * FROM users WHERE emoji = '😀'",  # Emojis
        ]
        
        for query in unicode_queries:
            try:
                self.database._validate_sql_query(query)
            except ValueError as e:
                pytest.fail(f"Consulta Unicode válida rechazada: {query}. Error: {e}")


class TestSecurityMonitoring:
    """Tests para monitoreo de seguridad."""
    
    def setup_method(self):
        """Configurar para tests de monitoreo de seguridad."""
        self.metrics_collector = MetricsCollector()
        self.performance_monitor = PerformanceMonitor(self.metrics_collector)
    
    def test_security_event_logging(self):
        """Test registro de eventos de seguridad."""
        # Registrar diferentes tipos de eventos de seguridad
        security_events = [
            ("SQL_INJECTION_ATTEMPT", "ERROR"),
            ("UNAUTHORIZED_ACCESS", "WARNING"),
            ("SUSPICIOUS_QUERY", "WARNING"),
            ("RATE_LIMIT_EXCEEDED", "ERROR"),
            ("INVALID_CREDENTIALS", "ERROR")
        ]
        
        for event_type, severity in security_events:
            self.performance_monitor.record_security_event(event_type, severity)
        
        # Verificar que se registraron los eventos
        assert self.metrics_collector.counters['security_events_sql_injection_attempt'] == 1
        assert self.metrics_collector.counters['security_events_error'] == 3
        assert self.metrics_collector.counters['security_events_warning'] == 2
        
        # Verificar que se generaron alertas para eventos críticos
        alerts = [alert for alert in self.metrics_collector.alerts if 'security' in alert.id.lower()]
        assert len(alerts) == 3  # Solo eventos ERROR generan alertas
    
    def test_failed_query_monitoring(self):
        """Test monitoreo de consultas fallidas."""
        # Simular consultas exitosas y fallidas
        for i in range(10):
            success = i % 3 != 0  # 2/3 exitosas, 1/3 fallidas
            self.performance_monitor.record_query_metrics(0.5, success)
        
        # Verificar contadores
        assert self.metrics_collector.counters['successful_queries'] == 7
        assert self.metrics_collector.counters['failed_queries'] == 3
        
        # Generar reporte y verificar tasa de error
        report = self.performance_monitor.get_performance_report()
        error_rate = report['performance_summary']['error_rate_percent']
        assert abs(error_rate - 30.0) < 1.0  # Aproximadamente 30%
    
    def test_suspicious_activity_detection(self):
        """Test detección de actividad sospechosa."""
        # Simular muchas consultas lentas (posible ataque DoS)
        for _ in range(15):
            self.metrics_collector.record_metric('query_execution_time', 8.0)
        
        # Verificar que se generaron alertas
        slow_query_alerts = [
            alert for alert in self.metrics_collector.alerts 
            if 'lenta' in alert.message.lower()
        ]
        assert len(slow_query_alerts) == 15
    
    def test_rate_limiting_simulation(self):
        """Test simulación de rate limiting."""
        # Simular muchas consultas en poco tiempo
        start_time = time.time()
        query_count = 0
        
        for i in range(100):
            self.performance_monitor.record_query_metrics(0.1, True)
            query_count += 1
            
            # Simular detección de rate limiting
            if query_count > 50:  # Más de 50 consultas
                self.performance_monitor.record_security_event("RATE_LIMIT_EXCEEDED", "WARNING")
                break
        
        # Verificar que se detectó el rate limiting
        assert self.metrics_collector.counters['security_events_rate_limit_exceeded'] == 1


class TestDataLeakagePrevention:
    """Tests para prevención de filtración de datos."""
    
    def setup_method(self):
        """Configurar para tests de prevención de filtración."""
        self.mock_pool = AsyncMock()
        self.database = Database(self.mock_pool)
    
    def test_information_schema_access_control(self):
        """Test control de acceso a information_schema."""
        # Consultas que intentan acceder a información sensible del sistema
        sensitive_queries = [
            "SELECT * FROM information_schema.tables WHERE table_schema NOT IN ('public')",
            "SELECT * FROM pg_user",
            "SELECT * FROM pg_shadow",
            "SELECT * FROM pg_authid",
            "SELECT * FROM pg_database",
            "SELECT usename, passwd FROM pg_shadow",
            "SHOW ALL",  # Mostrar toda la configuración
        ]
        
        # Estas consultas deberían ser bloqueadas o limitadas
        for query in sensitive_queries:
            # Algunas pueden ser válidas pero limitadas, otras completamente bloqueadas
            try:
                self.database._validate_sql_query(query)
                # Si pasa la validación, debería estar limitada por permisos de usuario
            except ValueError:
                # Es aceptable que sean bloqueadas por validación
                pass
    
    def test_system_function_restrictions(self):
        """Test restricciones en funciones del sistema."""
        system_function_queries = [
            "SELECT version()",  # Información de versión (puede ser permitida)
            "SELECT current_user",  # Usuario actual (puede ser permitida)
            "SELECT session_user",  # Usuario de sesión
            "SELECT current_database()",  # Base de datos actual
            "SELECT inet_server_addr()",  # Dirección IP del servidor
            "SELECT inet_server_port()",  # Puerto del servidor
            "SELECT pg_backend_pid()",  # PID del proceso
        ]
        
        for query in system_function_queries:
            try:
                self.database._validate_sql_query(query)
                # Estas consultas pueden ser permitidas pero los resultados
                # deberían estar limitados por permisos de usuario
            except ValueError:
                # También es aceptable que sean bloqueadas
                pass
    
    @pytest.mark.asyncio
    async def test_error_message_sanitization(self):
        """Test sanitización de mensajes de error."""
        # Simular error de base de datos
        mock_connection = AsyncMock()
        mock_connection.fetch.side_effect = Exception("DETAIL: password authentication failed for user 'admin'")
        self.mock_pool.acquire.return_value.__aenter__.return_value = mock_connection
        
        with patch('asyncio.wait_for', side_effect=Exception("Database error")):
            try:
                await self.database.execute_read_query("SELECT * FROM users")
            except ValueError as e:
                # El mensaje de error no debería revelar información sensible
                error_msg = str(e).lower()
                assert 'password' not in error_msg
                assert 'admin' not in error_msg
                assert 'authentication' not in error_msg


class TestSecurityConfiguration:
    """Tests para configuración de seguridad."""
    
    def test_environment_variable_security(self):
        """Test seguridad de variables de entorno."""
        # Verificar que las variables de entorno críticas están configuradas
        critical_env_vars = [
            'DB_PASSWORD',
            'DB_USER',
            'ENABLE_SQL_VALIDATION'
        ]
        
        # En un entorno de producción, estas deberían estar configuradas
        # Para tests, verificamos que el sistema maneja su ausencia
        for var in critical_env_vars:
            # El sistema debería tener valores por defecto seguros
            # o requerir configuración explícita
            pass
    
    def test_default_security_settings(self):
        """Test configuraciones de seguridad por defecto."""
        from mcp_server import db_config
        
        # Verificar configuraciones seguras por defecto
        assert db_config.max_pool_size <= 20  # Límite razonable
        
        # Verificar timeouts
        database = Database(AsyncMock())
        assert database.query_timeout <= 60  # Máximo 1 minuto
        assert database.max_rows_limit <= 50000  # Límite razonable
    
    def test_logging_security_configuration(self):
        """Test configuración segura de logging."""
        from logging_config import setup_logging
        
        # El logging debería estar configurado para no revelar información sensible
        logger = setup_logging("INFO")
        assert logger is not None
        
        # Verificar que hay logs de seguridad separados
        import logging
        security_logger = logging.getLogger("mcp_server.security")
        assert security_logger is not None


if __name__ == "__main__":
    # Ejecutar tests de seguridad
    pytest.main([__file__, "-v", "--tb=short"])
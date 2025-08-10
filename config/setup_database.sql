-- Configuración de Base de Datos PostgreSQL para Servidor MCP
-- Script para crear usuario de solo lectura y datos de ejemplo
-- Basado en las especificaciones de seguridad de la documentación técnica

-- =====================================================
-- CONFIGURACIÓN DE USUARIO DE SOLO LECTURA
-- =====================================================

-- Crear usuario de solo lectura (cambiar contraseña en producción)
CREATE USER mcp_readonly_user WITH PASSWORD 'mcp_secure_password_2024';

-- Otorgar permisos mínimos necesarios
GRANT CONNECT ON DATABASE postgres TO mcp_readonly_user;
GRANT USAGE ON SCHEMA public TO mcp_readonly_user;

-- Otorgar permisos SELECT en todas las tablas existentes
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly_user;

-- Otorgar permisos SELECT en tablas futuras automáticamente
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO mcp_readonly_user;

-- Otorgar acceso a secuencias (para información de esquema)
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO mcp_readonly_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON SEQUENCES TO mcp_readonly_user;

-- =====================================================
-- CREACIÓN DE TABLAS DE EJEMPLO PARA TESTING
-- =====================================================

-- Tabla de productos y ventas
CREATE TABLE IF NOT EXISTS productos (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    categoria VARCHAR(50) NOT NULL,
    precio DECIMAL(10,2) NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de ventas
CREATE TABLE IF NOT EXISTS ventas (
    id SERIAL PRIMARY KEY,
    producto_id INTEGER REFERENCES productos(id),
    cantidad INTEGER NOT NULL,
    precio_unitario DECIMAL(10,2) NOT NULL,
    total DECIMAL(10,2) GENERATED ALWAYS AS (cantidad * precio_unitario) STORED,
    fecha_venta DATE NOT NULL DEFAULT CURRENT_DATE,
    vendedor VARCHAR(50),
    region VARCHAR(30)
);

-- Tabla de usuarios/clientes
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    edad INTEGER CHECK (edad >= 0 AND edad <= 120),
    ciudad VARCHAR(50),
    pais VARCHAR(50),
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    activo BOOLEAN DEFAULT true
);

-- Tabla de eventos/logs para análisis temporal
CREATE TABLE IF NOT EXISTS eventos (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER REFERENCES usuarios(id),
    tipo_evento VARCHAR(50) NOT NULL,
    descripcion TEXT,
    timestamp_evento TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    datos_adicionales JSONB,
    ip_address INET
);

-- Tabla de métricas de rendimiento
CREATE TABLE IF NOT EXISTS metricas_rendimiento (
    id SERIAL PRIMARY KEY,
    fecha DATE NOT NULL,
    metrica VARCHAR(50) NOT NULL,
    valor DECIMAL(15,4) NOT NULL,
    unidad VARCHAR(20),
    categoria VARCHAR(30)
);

-- =====================================================
-- INSERCIÓN DE DATOS DE EJEMPLO
-- =====================================================

-- Datos de productos
INSERT INTO productos (nombre, categoria, precio, stock) VALUES
('Laptop Dell XPS 13', 'Electrónicos', 1299.99, 25),
('iPhone 15 Pro', 'Electrónicos', 999.99, 50),
('Escritorio Ergonómico', 'Muebles', 299.99, 15),
('Silla Oficina Premium', 'Muebles', 199.99, 30),
('Cafetera Espresso', 'Hogar', 89.99, 40),
('Libro Python Avanzado', 'Libros', 45.99, 100),
('Monitor 4K 27"', 'Electrónicos', 399.99, 20),
('Teclado Mecánico', 'Electrónicos', 129.99, 35),
('Mouse Inalámbrico', 'Electrónicos', 29.99, 80),
('Lámpara LED Escritorio', 'Hogar', 39.99, 60);

-- Datos de usuarios
INSERT INTO usuarios (nombre, email, edad, ciudad, pais) VALUES
('Ana García', 'ana.garcia@email.com', 28, 'Madrid', 'España'),
('Carlos López', 'carlos.lopez@email.com', 35, 'Barcelona', 'España'),
('María Rodríguez', 'maria.rodriguez@email.com', 42, 'Valencia', 'España'),
('José Martínez', 'jose.martinez@email.com', 31, 'Sevilla', 'España'),
('Laura Sánchez', 'laura.sanchez@email.com', 26, 'Bilbao', 'España'),
('David González', 'david.gonzalez@email.com', 39, 'Málaga', 'España'),
('Carmen Pérez', 'carmen.perez@email.com', 33, 'Zaragoza', 'España'),
('Miguel Torres', 'miguel.torres@email.com', 45, 'Murcia', 'España'),
('Isabel Ruiz', 'isabel.ruiz@email.com', 29, 'Palma', 'España'),
('Francisco Jiménez', 'francisco.jimenez@email.com', 37, 'Las Palmas', 'España');

-- Datos de ventas (últimos 3 meses)
INSERT INTO ventas (producto_id, cantidad, precio_unitario, fecha_venta, vendedor, region) VALUES
(1, 2, 1299.99, '2024-01-15', 'Juan Pérez', 'Norte'),
(2, 1, 999.99, '2024-01-16', 'Ana López', 'Centro'),
(3, 1, 299.99, '2024-01-17', 'Carlos Ruiz', 'Sur'),
(4, 3, 199.99, '2024-01-18', 'María García', 'Norte'),
(5, 2, 89.99, '2024-01-19', 'Juan Pérez', 'Centro'),
(1, 1, 1299.99, '2024-02-01', 'Ana López', 'Sur'),
(6, 5, 45.99, '2024-02-02', 'Carlos Ruiz', 'Norte'),
(7, 2, 399.99, '2024-02-03', 'María García', 'Centro'),
(8, 4, 129.99, '2024-02-04', 'Juan Pérez', 'Sur'),
(9, 10, 29.99, '2024-02-05', 'Ana López', 'Norte'),
(10, 3, 39.99, '2024-02-06', 'Carlos Ruiz', 'Centro'),
(2, 2, 999.99, '2024-03-01', 'María García', 'Sur'),
(4, 2, 199.99, '2024-03-02', 'Juan Pérez', 'Norte'),
(5, 1, 89.99, '2024-03-03', 'Ana López', 'Centro'),
(7, 1, 399.99, '2024-03-04', 'Carlos Ruiz', 'Sur');

-- Datos de eventos
INSERT INTO eventos (usuario_id, tipo_evento, descripcion, datos_adicionales) VALUES
(1, 'login', 'Usuario inició sesión', '{"dispositivo": "mobile", "navegador": "Chrome"}'),
(2, 'compra', 'Compra realizada', '{"producto_id": 1, "cantidad": 1, "total": 1299.99}'),
(3, 'logout', 'Usuario cerró sesión', '{"duracion_sesion": 1800}'),
(4, 'registro', 'Nuevo usuario registrado', '{"origen": "web", "referido": "google"}'),
(5, 'login', 'Usuario inició sesión', '{"dispositivo": "desktop", "navegador": "Firefox"}'),
(1, 'compra', 'Compra realizada', '{"producto_id": 2, "cantidad": 1, "total": 999.99}'),
(6, 'login', 'Usuario inició sesión', '{"dispositivo": "tablet", "navegador": "Safari"}'),
(7, 'logout', 'Usuario cerró sesión', '{"duracion_sesion": 2400}'),
(8, 'compra', 'Compra realizada', '{"producto_id": 3, "cantidad": 2, "total": 599.98}'),
(9, 'login', 'Usuario inició sesión', '{"dispositivo": "mobile", "navegador": "Chrome"}');

-- Datos de métricas de rendimiento
INSERT INTO metricas_rendimiento (fecha, metrica, valor, unidad, categoria) VALUES
('2024-01-01', 'ventas_diarias', 15420.50, 'EUR', 'Ventas'),
('2024-01-02', 'ventas_diarias', 18750.25, 'EUR', 'Ventas'),
('2024-01-03', 'ventas_diarias', 12300.75, 'EUR', 'Ventas'),
('2024-01-04', 'ventas_diarias', 21500.00, 'EUR', 'Ventas'),
('2024-01-05', 'ventas_diarias', 16800.30, 'EUR', 'Ventas'),
('2024-01-01', 'usuarios_activos', 1250, 'usuarios', 'Engagement'),
('2024-01-02', 'usuarios_activos', 1380, 'usuarios', 'Engagement'),
('2024-01-03', 'usuarios_activos', 1150, 'usuarios', 'Engagement'),
('2024-01-04', 'usuarios_activos', 1420, 'usuarios', 'Engagement'),
('2024-01-05', 'usuarios_activos', 1320, 'usuarios', 'Engagement'),
('2024-01-01', 'tiempo_respuesta', 0.245, 'segundos', 'Performance'),
('2024-01-02', 'tiempo_respuesta', 0.198, 'segundos', 'Performance'),
('2024-01-03', 'tiempo_respuesta', 0.312, 'segundos', 'Performance'),
('2024-01-04', 'tiempo_respuesta', 0.156, 'segundos', 'Performance'),
('2024-01-05', 'tiempo_respuesta', 0.223, 'segundos', 'Performance');

-- =====================================================
-- VERIFICACIÓN DE PERMISOS
-- =====================================================

-- Verificar que el usuario de solo lectura puede acceder a las tablas
-- (Ejecutar como usuario mcp_readonly_user para verificar)

-- SELECT COUNT(*) FROM productos;
-- SELECT COUNT(*) FROM ventas;
-- SELECT COUNT(*) FROM usuarios;
-- SELECT COUNT(*) FROM eventos;
-- SELECT COUNT(*) FROM metricas_rendimiento;

-- =====================================================
-- CONSULTAS DE EJEMPLO PARA TESTING
-- =====================================================

-- Consultas básicas para probar el servidor MCP:

-- 1. Listar todas las tablas
-- SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';

-- 2. Obtener esquema de una tabla
-- SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'productos';

-- 3. Consultas de datos para gráficos
-- SELECT categoria, COUNT(*) as cantidad FROM productos GROUP BY categoria;
-- SELECT fecha_venta, SUM(total) as ventas_diarias FROM ventas GROUP BY fecha_venta ORDER BY fecha_venta;
-- SELECT region, SUM(total) as total_ventas FROM ventas GROUP BY region;

-- 4. Consultas temporales
-- SELECT DATE_TRUNC('month', fecha_venta) as mes, SUM(total) as ventas_mensuales 
-- FROM ventas GROUP BY mes ORDER BY mes;

-- 5. Consultas con JOIN
-- SELECT p.nombre, SUM(v.cantidad) as total_vendido, SUM(v.total) as ingresos_totales
-- FROM productos p JOIN ventas v ON p.id = v.producto_id 
-- GROUP BY p.id, p.nombre ORDER BY ingresos_totales DESC;

COMMIT;
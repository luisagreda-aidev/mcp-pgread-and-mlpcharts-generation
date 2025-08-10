<!--
Autoría: Luis Agreda
Licencia: GNU General Public License v2.0 (GPL-2.0)

Este documento se distribuye bajo los términos de la GPL-2.0. Puede
redistribuirlo y/o modificarlo bajo los términos de dicha licencia.
Se proporciona “TAL CUAL”, sin garantía alguna. Véase la licencia para detalles.
-->

# Plan de Desarrollo: Servidor MCP PostgreSQL de Solo Lectura con Generación de Gráficos

## Resumen Ejecutivo

Este documento presenta un plan de desarrollo completo para la construcción de un servidor del Protocolo de Contexto del Modelo (MCP) que permite a los LLMs acceder de forma segura a bases de datos PostgreSQL de solo lectura y generar visualizaciones dinámicas con Matplotlib. El proyecto implementa un enfoque de seguridad multicapa y capacidades de generación de gráficos en tiempo real.

## Arquitectura del Sistema

### Componentes Principales
- **Servidor MCP FastMCP**: Interfaz principal para LLMs
- **Capa de Seguridad**: Validación SQL con SQLGlot + usuario de solo lectura
- **Motor de Base de Datos**: PostgreSQL con asyncpg para conectividad asíncrona
- **Motor de Visualización**: Matplotlib para generación de gráficos dinámicos
- **Gestión de Configuración**: Variables de entorno con python-dotenv

## Fase 1: Configuración del Entorno y Dependencias

### Tarea 1.1: Configuración del Proyecto
**Prioridad**: Alta  
**Estimación**: 2 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Crear estructura de directorios del proyecto
- [ ] Inicializar entorno virtual Python
- [ ] Configurar archivo `requirements.txt` con dependencias principales:
  - `mcp[cli]>=1.0.0` - SDK oficial de Python para MCP
  - `asyncpg>=0.29.0` - Driver PostgreSQL asíncrono de alto rendimiento
  - `matplotlib>=3.8.0` - Librería de visualización
  - `python-dotenv>=1.0.0` - Gestión de variables de entorno
  - `sqlglot>=20.0.0` - Parser y validador SQL
  - `pydantic>=2.0.0` - Validación de datos
- [ ] Crear archivo `.env.example` con variables de configuración
- [ ] Configurar `.gitignore` para Python y archivos sensibles

#### Criterios de Aceptación:
- Entorno virtual funcional
- Todas las dependencias instaladas correctamente
- Estructura de proyecto organizada

### Tarea 1.2: Configuración de Base de Datos PostgreSQL
**Prioridad**: Alta  
**Estimación**: 3 horas  
**Responsable**: Administrador de BD / Desarrollador

#### Subtareas:
- [ ] Instalar y configurar PostgreSQL (si no existe)
- [ ] Crear base de datos de prueba con datos de ejemplo
- [ ] Crear usuario de solo lectura con permisos mínimos:
  ```sql
  CREATE USER mcp_readonly WITH PASSWORD 'secure_password';
  GRANT CONNECT ON DATABASE test_db TO mcp_readonly;
  GRANT USAGE ON SCHEMA public TO mcp_readonly;
  GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_readonly;
  ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO mcp_readonly;
  ```
- [ ] Crear tablas de ejemplo para testing:
  - Tabla de ventas (productos, fechas, cantidades, precios)
  - Tabla de usuarios (demografía básica)
  - Tabla de eventos (logs temporales)
- [ ] Verificar conectividad con asyncpg

#### Criterios de Aceptación:
- Usuario de solo lectura configurado correctamente
- Datos de prueba disponibles
- Conexión asyncpg funcional

## Fase 2: Implementación del Core del Servidor MCP

### Tarea 2.1: Configuración Base del Servidor FastMCP
**Prioridad**: Alta  
**Estimación**: 4 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Crear clase `DatabaseConfig` para configuración de conexión
- [ ] Implementar clase `Database` con pool de conexiones asyncpg
- [ ] Configurar gestión de ciclo de vida con `asynccontextmanager`
- [ ] Crear instancia FastMCP con configuración básica
- [ ] Implementar carga de configuración desde variables de entorno
- [ ] Configurar logging básico

#### Criterios de Aceptación:
- Servidor MCP se inicia correctamente
- Pool de conexiones funcional
- Configuración cargada desde .env

### Tarea 2.2: Implementación de Validación SQL con SQLGlot
**Prioridad**: Alta  
**Estimación**: 5 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Crear función de validación SQL que detecte:
  - Operaciones DML (INSERT, UPDATE, DELETE)
  - Operaciones DDL (CREATE, DROP, ALTER)
  - Comandos administrativos peligrosos
- [ ] Implementar parser SQLGlot con dialecto PostgreSQL
- [ ] Crear sistema de whitelist para comandos permitidos
- [ ] Implementar manejo de errores detallado
- [ ] Crear tests unitarios para validación SQL

#### Criterios de Aceptación:
- Solo consultas SELECT son permitidas
- Validación robusta contra inyección SQL
- Mensajes de error informativos

### Tarea 2.3: Herramientas MCP Básicas
**Prioridad**: Alta  
**Estimación**: 6 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Implementar herramienta `list_available_tables()`:
  - Consulta a `information_schema.tables`
  - Filtrado de tablas del sistema
  - Retorno de lista de nombres de tablas
- [ ] Implementar herramienta `get_table_columns(table_name)`:
  - Consulta a `information_schema.columns`
  - Retorno de nombres y tipos de columnas
  - Validación de existencia de tabla
- [ ] Implementar herramienta `query_database(sql_query)`:
  - Validación SQL previa con SQLGlot
  - Ejecución segura con asyncpg
  - Retorno de resultados como lista de diccionarios
  - Manejo de errores de ejecución

#### Criterios de Aceptación:
- Todas las herramientas funcionan correctamente
- Validación de entrada robusta
- Manejo de errores apropiado

## Fase 3: Implementación del Motor de Visualización

### Tarea 3.1: Integración de Matplotlib
**Prioridad**: Media  
**Estimación**: 4 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Configurar Matplotlib para operación headless (sin GUI)
- [ ] Implementar función de generación de gráficos base
- [ ] Configurar codificación Base64 para imágenes
- [ ] Implementar limpieza automática de memoria (plt.close())
- [ ] Crear configuración de estilos por defecto

#### Criterios de Aceptación:
- Matplotlib funciona en modo headless
- Generación de imágenes Base64 exitosa
- No hay memory leaks

### Tarea 3.2: Herramienta de Generación de Gráficos
**Prioridad**: Media  
**Estimación**: 8 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Implementar herramienta `generate_plot_from_query()` con parámetros:
  - `sql_query`: Consulta SQL de datos
  - `plot_config_json`: Configuración del gráfico en JSON
- [ ] Soportar tipos de gráficos básicos:
  - Gráficos de líneas (`line`)
  - Gráficos de barras (`bar`)
  - Gráficos de dispersión (`scatter`)
  - Histogramas (`hist`)
- [ ] Implementar configuración dinámica:
  - Columnas X e Y
  - Títulos y etiquetas
  - Colores y estilos
  - Tamaño de figura
  - Grid y otros elementos visuales
- [ ] Validación de datos y configuración
- [ ] Manejo de errores específicos de visualización

#### Criterios de Aceptación:
- Generación exitosa de múltiples tipos de gráficos
- Configuración flexible via JSON
- Validación robusta de parámetros

### Tarea 3.3: Tipos de Gráficos Avanzados
**Prioridad**: Baja  
**Estimación**: 6 horas  
**Responsable**: Desarrollador Secundario

#### Subtareas:
- [ ] Implementar gráficos adicionales:
  - Gráficos de pastel (`pie`)
  - Gráficos de área (`area`)
  - Box plots (`box`)
  - Heatmaps (`heatmap`)
- [ ] Configuraciones avanzadas:
  - Múltiples series de datos
  - Subplots
  - Anotaciones personalizadas
  - Escalas logarítmicas

#### Criterios de Aceptación:
- Tipos de gráficos adicionales funcionales
- Configuración avanzada disponible

## Fase 4: Recursos y Funcionalidades Avanzadas

### Tarea 4.1: Implementación de Recursos MCP
**Prioridad**: Media  
**Estimación**: 3 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Implementar recurso `db_overview://tables`:
  - Resumen de tablas disponibles
  - Información de esquema básica
  - Estadísticas de filas (si es eficiente)
- [ ] Implementar recurso `db_schema://table/{table_name}`:
  - Esquema detallado de tabla específica
  - Información de índices
  - Restricciones y relaciones
- [ ] Cache inteligente para recursos estáticos

#### Criterios de Aceptación:
- Recursos accesibles via MCP
- Información útil y actualizada
- Performance adecuada

### Tarea 4.2: Sistema de Logging y Monitoreo
**Prioridad**: Media  
**Estimación**: 4 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Configurar logging estructurado con niveles apropiados
- [ ] Implementar métricas básicas:
  - Número de consultas ejecutadas
  - Tiempo de respuesta promedio
  - Errores por tipo
- [ ] Logging de seguridad:
  - Intentos de consultas no permitidas
  - Errores de conexión
  - Accesos exitosos
- [ ] Rotación de logs automática

#### Criterios de Aceptación:
- Logging completo y estructurado
- Métricas útiles disponibles
- Información de seguridad registrada

## Fase 5: Testing y Validación

### Tarea 5.1: Tests Unitarios
**Prioridad**: Alta  
**Estimación**: 8 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Tests para validación SQL:
  - Consultas permitidas (SELECT)
  - Consultas prohibidas (INSERT, UPDATE, DELETE, DDL)
  - Casos edge de inyección SQL
- [ ] Tests para herramientas MCP:
  - Listado de tablas
  - Obtención de esquemas
  - Ejecución de consultas
- [ ] Tests para generación de gráficos:
  - Diferentes tipos de gráficos
  - Configuraciones válidas e inválidas
  - Manejo de datos vacíos
- [ ] Tests de integración con base de datos

#### Criterios de Aceptación:
- Cobertura de tests > 80%
- Todos los tests pasan
- Tests de seguridad robustos

### Tarea 5.2: Tests de Integración
**Prioridad**: Media  
**Estimación**: 6 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Tests end-to-end con MCP Inspector
- [ ] Tests de performance con datasets grandes
- [ ] Tests de concurrencia (múltiples consultas simultáneas)
- [ ] Tests de failover y recuperación
- [ ] Validación con diferentes versiones de PostgreSQL

#### Criterios de Aceptación:
- Funcionalidad end-to-end verificada
- Performance aceptable bajo carga
- Estabilidad en condiciones adversas

### Tarea 5.3: Tests de Seguridad
**Prioridad**: Alta  
**Estimación**: 4 horas  
**Responsable**: Especialista en Seguridad

#### Subtareas:
- [ ] Penetration testing para inyección SQL
- [ ] Validación de permisos de usuario de BD
- [ ] Tests de escalación de privilegios
- [ ] Validación de sanitización de entrada
- [ ] Tests de denegación de servicio (DoS)

#### Criterios de Aceptación:
- No vulnerabilidades críticas encontradas
- Validación de seguridad completa
- Documentación de hallazgos

## Fase 6: Documentación y Despliegue

### Tarea 6.1: Documentación Técnica
**Prioridad**: Media  
**Estimación**: 6 horas  
**Responsable**: Desarrollador Principal

#### Subtareas:
- [ ] Documentación de API:
  - Descripción de todas las herramientas MCP
  - Ejemplos de uso
  - Parámetros y tipos de retorno
- [ ] Guía de instalación:
  - Requisitos del sistema
  - Pasos de configuración
  - Configuración de PostgreSQL
- [ ] Guía de configuración:
  - Variables de entorno
  - Opciones de seguridad
  - Tuning de performance
- [ ] Ejemplos de uso con diferentes LLMs

#### Criterios de Aceptación:
- Documentación completa y clara
- Ejemplos funcionales
- Guías paso a paso

### Tarea 6.2: Configuración de Despliegue
**Prioridad**: Media  
**Estimación**: 5 horas  
**Responsable**: DevOps Engineer

#### Subtareas:
- [ ] Crear Dockerfile para containerización
- [ ] Configurar docker-compose para desarrollo
- [ ] Scripts de despliegue automatizado
- [ ] Configuración de variables de entorno para producción
- [ ] Health checks y monitoring básico

#### Criterios de Aceptación:
- Despliegue containerizado funcional
- Scripts de automatización listos
- Monitoring básico configurado

### Tarea 6.3: Guías de Usuario
**Prioridad**: Baja  
**Estimación**: 4 horas  
**Responsable**: Technical Writer

#### Subtareas:
- [ ] Tutorial básico de uso
- [ ] Ejemplos de consultas comunes
- [ ] Guía de generación de gráficos
- [ ] Troubleshooting común
- [ ] Best practices de seguridad

#### Criterios de Aceptación:
- Guías claras para usuarios finales
- Ejemplos prácticos incluidos
- Información de troubleshooting útil

## Fase 7: Optimización y Funcionalidades Avanzadas

### Tarea 7.1: Optimización de Performance
**Prioridad**: Baja  
**Estimación**: 6 horas  
**Responsable**: Desarrollador Senior

#### Subtareas:
- [ ] Implementar cache de resultados para consultas frecuentes
- [ ] Optimización de pool de conexiones
- [ ] Paginación para resultados grandes
- [ ] Compresión de respuestas
- [ ] Profiling y optimización de bottlenecks

#### Criterios de Aceptación:
- Mejora medible en tiempo de respuesta
- Uso eficiente de recursos
- Escalabilidad mejorada

### Tarea 7.2: Funcionalidades Avanzadas de Visualización
**Prioridad**: Baja  
**Estimación**: 8 horas  
**Responsable**: Desarrollador Especialista

#### Subtareas:
- [ ] Gráficos interactivos (si es posible con Matplotlib)
- [ ] Exportación en múltiples formatos (PNG, SVG, PDF)
- [ ] Templates de gráficos predefinidos
- [ ] Gráficos combinados (múltiples tipos en una figura)
- [ ] Animaciones básicas

#### Criterios de Aceptación:
- Funcionalidades avanzadas operativas
- Múltiples formatos de exportación
- Templates útiles disponibles

### Tarea 7.3: Integración con Herramientas Externas
**Prioridad**: Baja  
**Estimación**: 10 horas  
**Responsable**: Desarrollador de Integración

#### Subtareas:
- [ ] Integración con Claude Desktop
- [ ] Configuración para otros LLMs compatibles con MCP
- [ ] API REST opcional para acceso directo
- [ ] Webhooks para notificaciones
- [ ] Integración con sistemas de monitoreo

#### Criterios de Aceptación:
- Integración exitosa con al menos 2 LLMs
- API REST funcional (si implementada)
- Documentación de integración completa

## Cronograma y Recursos

### Estimación Total de Tiempo
- **Fase 1**: 5 horas
- **Fase 2**: 15 horas
- **Fase 3**: 18 horas
- **Fase 4**: 7 horas
- **Fase 5**: 18 horas
- **Fase 6**: 15 horas
- **Fase 7**: 24 horas

**Total Estimado**: 102 horas (~13 días de trabajo)

### Recursos Necesarios
- **Desarrollador Principal**: 70 horas
- **Desarrollador Secundario**: 15 horas
- **Especialista en Seguridad**: 4 horas
- **DevOps Engineer**: 5 horas
- **Technical Writer**: 4 horas
- **Desarrollador Senior**: 6 horas
- **Desarrollador Especialista**: 8 horas
- **Desarrollador de Integración**: 10 horas

### Dependencias Críticas
1. **PostgreSQL configurado** - Requerido para Fase 2
2. **Validación SQL funcional** - Requerido para todas las fases posteriores
3. **Herramientas MCP básicas** - Requerido para Fase 3
4. **Tests de seguridad** - Requerido antes de despliegue

## Riesgos y Mitigaciones

### Riesgos Técnicos
1. **Vulnerabilidades de seguridad**
   - Mitigación: Tests exhaustivos de penetración
   - Revisión de código por especialista en seguridad

2. **Performance con datasets grandes**
   - Mitigación: Implementar paginación y límites
   - Tests de carga temprano en el desarrollo

3. **Compatibilidad entre versiones de librerías**
   - Mitigación: Versionado estricto de dependencias
   - Tests en múltiples entornos

### Riesgos de Proyecto
1. **Retrasos en configuración de infraestructura**
   - Mitigación: Configuración temprana de entornos
   - Uso de containers para consistencia

2. **Cambios en especificaciones MCP**
   - Mitigación: Seguimiento de actualizaciones del protocolo
   - Arquitectura flexible para adaptaciones

## Criterios de Éxito

### Funcionales
- [ ] Servidor MCP funcional con todas las herramientas básicas
- [ ] Validación SQL robusta que previene modificaciones
- [ ] Generación de gráficos en al menos 4 tipos diferentes
- [ ] Integración exitosa con al menos un LLM

### No Funcionales
- [ ] Tiempo de respuesta < 2 segundos para consultas típicas
- [ ] Disponibilidad > 99% en entorno de producción
- [ ] Cero vulnerabilidades de seguridad críticas
- [ ] Documentación completa y actualizada

### Calidad
- [ ] Cobertura de tests > 80%
- [ ] Código revisado y aprobado por pares
- [ ] Cumplimiento de estándares de codificación Python
- [ ] Logs estructurados y monitoring implementado

## Conclusión

Este plan de desarrollo proporciona una hoja de ruta completa para la implementación de un servidor MCP PostgreSQL de solo lectura con capacidades de visualización. El enfoque por fases permite un desarrollo incremental con validación continua de seguridad y funcionalidad.

La arquitectura propuesta garantiza:
- **Seguridad**: Múltiples capas de validación y permisos mínimos
- **Escalabilidad**: Pool de conexiones asíncronas y optimizaciones de performance
- **Flexibilidad**: Configuración dinámica y soporte para múltiples tipos de gráficos
- **Mantenibilidad**: Código bien estructurado, documentado y testeado

El proyecto está diseñado para ser una solución robusta y segura que permita a los LLMs interactuar de manera efectiva con datos PostgreSQL mientras mantiene la integridad y seguridad de la base de datos.
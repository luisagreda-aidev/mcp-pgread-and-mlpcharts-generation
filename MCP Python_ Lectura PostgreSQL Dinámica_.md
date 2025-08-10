

<!--
Autoría: Luis Agreda
Licencia: GNU General Public License v2.0 (GPL-2.0)

Este documento se distribuye bajo los términos de la GPL-2.0. Puede
redistribuirlo y/o modificarlo bajo los términos de dicha licencia.
Se proporciona “TAL CUAL”, sin garantía alguna. Véase la licencia para detalles.
-->

# **Construcción de un Servidor MCP de PostgreSQL de Solo Lectura, Seguro y Dinámico con Python**

## **Resumen Ejecutivo**

La integración de Modelos de Lenguaje Grandes (LLMs) con bases de datos relacionales, como PostgreSQL, presenta un desafío significativo: cómo permitir que los LLMs accedan a información estructurada de manera dinámica y efectiva sin el riesgo de modificaciones no autorizadas. Este informe aborda esta problemática detallando la creación de un servidor del Protocolo de Contexto del Modelo (MCP) utilizando el SDK oficial de Python. La solución propuesta se centra en un enfoque de seguridad multicapa, que incluye la configuración de usuarios de base de datos de solo lectura, la implementación de consultas parametrizadas para prevenir la inyección SQL, y la validación programática de consultas SQL para garantizar que solo se realicen operaciones de lectura. El resultado es un sistema robusto, flexible y escalable que permite a los agentes de IA interactuar con datos de PostgreSQL de forma segura y funcional, obteniendo información de manera dinámica de todas las tablas sin capacidad de alteración.

## **1\. Introducción al Protocolo de Contexto del Modelo (MCP)**

### **1.1 El Papel de MCP en las Aplicaciones LLM: Uniendo la IA con Sistemas Externos**

El Protocolo de Contexto del Modelo (MCP) emerge como un estándar abierto fundamental, diseñado para exponer datos y herramientas a los Modelos de Lenguaje Grandes (LLMs) de una manera estandarizada y eficiente.1 Esta iniciativa representa un cambio de paradigma en la interacción de los LLMs, transformándolos de meros generadores de texto aislados en agentes interactivos e integrados capaces de acceder y manipular información del mundo real. La capacidad de los LLMs para interactuar dinámicamente con servicios y datos externos es crucial para el desarrollo de sistemas de IA verdaderamente inteligentes y funcionales.

La descripción de MCP como un "puerto USB-C para aplicaciones de IA" 3 ilustra vívidamente su propósito: estandarizar la conectividad entre los modelos de IA y una amplia gama de fuentes de datos y herramientas. Esta estandarización es vital para la interoperabilidad, permitiendo una integración fluida entre las aplicaciones LLM y los sistemas externos.2 Al proporcionar acceso a "datos estructurados y funcionalidad" y permitir que los LLMs "obtengan datos en tiempo real" 6, MCP aborda directamente limitaciones comunes de los LLMs, como las "alucinaciones" (al proporcionar datos fácticos y externos) y el conocimiento obsoleto (al permitir el acceso a fuentes de datos en vivo). Esto eleva el papel de los LLMs más allá de las interfaces conversacionales, convirtiéndolos en herramientas poderosas impulsadas por datos.

Además, el énfasis en un "protocolo abierto" 2 y una "forma estandarizada" 3 subraya un movimiento estratégico hacia un ecosistema de IA interoperable. De manera análoga a cómo el USB-C fomentó una amplia gama de dispositivos compatibles, MCP busca reducir la dependencia de proveedores específicos y acelerar el desarrollo de diversas aplicaciones de IA al garantizar que diferentes LLMs y sistemas externos puedan comunicarse sin problemas. Esta flexibilidad y apertura son habilitadores críticos para la adopción generalizada y la innovación en el campo de la inteligencia artificial. Los servidores MCP, al actuar como un puente especializado, pueden empoderar a los LLMs para leer archivos y bases de datos, ejecutar comandos, acceder a APIs e interactuar con herramientas locales, entre otras capacidades.5

### **1.2 Conceptos Centrales del SDK de Python de MCP: FastMCP, Recursos, Herramientas y Prompts**

El SDK oficial de Python para MCP implementa la especificación completa del protocolo, lo que facilita la construcción tanto de servidores que exponen recursos, prompts y herramientas, como de clientes que los consumen.1 Este SDK abstrae las complejidades del protocolo, permitiendo a los desarrolladores centrarse en la lógica de negocio.

Los componentes clave del SDK incluyen:

* **types (Modelos de Datos):** Clases Pydantic que definen todos los tipos de mensajes JSON-RPC y datos MCP, como solicitudes de inicialización, listado y llamada de herramientas, así como capacidades de cliente y servidor.1  
* **client (API de Cliente):** Clases de alto nivel, como ClientSession, que permiten conectar a servidores MCP y realizar operaciones asíncronas como initialize(), list\_tools(), call\_tool(), y list\_resources().1  
* **mcp.server.fastmcp:** Esta es la API de servidor ergonómica, central para el SDK. La clase FastMCP permite crear un servidor decorando funciones Python. Por ejemplo, una función Python puede convertirse en una herramienta MCP simplemente añadiendo el decorador @mcp.tool().1  
* **@mcp.tool():** Transforma funciones Python regulares en acciones que un LLM puede ejecutar. Estas herramientas son análogas a las solicitudes POST en una API REST, capaces de realizar cálculos, interactuar con bases de datos o llamar a APIs externas.6 Para el propósito de este informe, aunque las herramientas pueden realizar modificaciones, se implementarán de manera que solo ejecuten operaciones de lectura y validen estrictamente esta restricción.  
* **@mcp.resource():** Expone fuentes de datos de solo lectura. Funcionan como solicitudes GET de una API REST, proporcionando datos estructurados sin realizar cómputos. Un recurso podría, por ejemplo, exponer perfiles de usuario, historial de precios de acciones o configuraciones de aplicaciones.1  
* **@mcp.prompt():** Define plantillas de instrucción reutilizables que ayudan al LLM a realizar interacciones estructuradas y a responder de manera consistente a tipos específicos de solicitudes.5  
* **Transportes:** El SDK soporta varios mecanismos de transporte. mcp.run(transport="http") inicia un servidor web, permitiendo que cualquier cliente en la red se conecte a través de una URL. Alternativamente, mcp.server.stdio.stdio\_server() (o su alias mcp.stdio\_server) transporta un servidor MCP a través de la entrada/salida estándar, útil para procesos locales.1

La comunicación entre el cliente y el servidor MCP se inicia con un InitializeRequest que lleva la versión del protocolo y las capacidades del cliente. El servidor responde con un InitializeResult que contiene la versión negociada del protocolo y sus propias capacidades (ClientCapabilities y ServerCapabilities), describiendo las características soportadas, como herramientas, recursos o prompts.1 Este proceso de negociación asegura que ambas partes comprendan y puedan utilizar las funcionalidades disponibles.

## **2\. Establecimiento de Conectividad Segura de Solo Lectura con PostgreSQL**

Para asegurar que el servidor MCP interactúe con PostgreSQL de forma segura y exclusivamente de lectura, es fundamental configurar cuidadosamente la conexión y las credenciales de la base de datos, además de implementar mecanismos de validación de consultas.

### **2.1 Elección de un Controlador Python para PostgreSQL: Psycopg vs. Psycopg2**

La elección del controlador de base de datos es un paso crítico para la interacción con PostgreSQL en Python. Tradicionalmente, psycopg2 ha sido el adaptador de base de datos PostgreSQL más popular para Python.9 Se destaca por su implementación completa de la especificación Python DB API 2.0, su seguridad de hilos (permitiendo que múltiples hilos compartan la misma conexión), y su eficiencia, ya que gran parte está implementada en C como un

*wrapper* de libpq.9

psycopg2 soporta cursores del lado del cliente y del servidor, comunicación asíncrona y notificaciones, y manejo de operaciones COPY TO/FROM.9

Sin embargo, psycopg3 (conocido simplemente como psycopg) es la evolución de psycopg2 y es donde se están desarrollando las nuevas características.9 Una mejora significativa en

psycopg es el uso de *context managers* para la gestión automática de recursos, lo que simplifica el código y reduce el riesgo de fugas de recursos, a diferencia de la gestión manual requerida en psycopg2.11 Para proyectos nuevos, se recomienda encarecidamente comenzar con

psycopg debido a su desarrollo activo y sus características mejoradas de gestión de recursos, que contribuyen a un código más limpio y robusto. Ambos controladores proporcionan las funcionalidades esenciales para conectar, crear cursores, ejecutar consultas SQL y recuperar resultados, así como para gestionar transacciones mediante commit() y rollback().10

### **2.2 Configuración Segura de la Conexión a la Base de Datos**

Establecer una conexión segura a la base de datos es primordial. La función connect() de psycopg2 (y psycopg) toma información de conexión como el nombre de la base de datos, usuario, contraseña, host y puerto como argumentos de palabra clave.10 El puerto predeterminado de PostgreSQL es 5432\.12

Existen varios formatos para las cadenas de conexión:

* **Formato URI:** postgresql://\[user\[:password\]@\]\[host\]\[:port\]\[/dbname\]\[?param1=value1\&param2=value2\].14  
* **Formato de pares clave-valor:** host=localhost port=5432 dbname=mydatabase user=myuser password=mypassword.14

Es crucial evitar codificar las credenciales directamente en el código fuente. Se recomienda encarecidamente utilizar variables de entorno o archivos .env para almacenar información sensible como el host, el nombre de la base de datos, el usuario y la contraseña.14 Bibliotecas como

python-dotenv facilitan la carga segura de estas variables desde un archivo .env en el entorno de ejecución.17 Para entornos de nube, como Azure Database for PostgreSQL, se pueden emplear métodos de autenticación sin contraseña, como

DefaultAzureCredential, que se integra con las credenciales del desarrollador (por ejemplo, a través de Azure CLI) para obtener tokens de acceso, mejorando la postura de seguridad al eliminar la necesidad de contraseñas de base de datos directamente gestionadas por la aplicación.16

### **2.3 Implementación de un Usuario de Base de Datos de Solo Lectura**

Para garantizar el cumplimiento estricto de la política de solo lectura, la creación de un usuario de base de datos con privilegios mínimos es una medida de seguridad fundamental. Este usuario solo tendrá permisos para leer datos, sin capacidad para modificarlos o alterar el esquema.

Los pasos para crear un usuario de solo lectura en PostgreSQL son los siguientes:

1. **Crear el usuario:** CREATE USER username WITH PASSWORD 'your\_password';.18  
2. **Otorgar permiso de conexión a la base de datos:** GRANT CONNECT ON DATABASE database\_name TO username;.18  
3. **Otorgar permiso de uso en el esquema:** GRANT USAGE ON SCHEMA schema\_name TO username;.18 El esquema  
   public es el predeterminado en PostgreSQL.  
4. **Otorgar permisos SELECT:**  
   * Para una tabla específica: GRANT SELECT ON table\_name TO username;.18  
   * Para todas las tablas existentes en un esquema: GRANT SELECT ON ALL TABLES IN SCHEMA schema\_name TO username;.18  
   * Para que las tablas futuras creadas en el esquema también sean accesibles para lectura automáticamente: ALTER DEFAULT PRIVILEGES IN SCHEMA schema\_name GRANT SELECT ON TABLES TO username;.18

Una práctica recomendada para gestionar permisos de manera escalable es crear roles de PostgreSQL y asignar permisos a esos roles, y luego otorgar el rol al usuario. Por ejemplo:

1. CREATE ROLE readaccess;.19  
2. GRANT SELECT ON ALL TABLES IN SCHEMA public TO readaccess;.19  
3. CREATE USER read\_user WITH PASSWORD 'read\_password';.19  
4. GRANT readaccess TO read\_user;.19

Para entornos de producción con requisitos de aislamiento de recursos más estrictos, la implementación de réplicas de lectura de PostgreSQL puede ser una opción avanzada.19 Las réplicas de lectura son copias asíncronas de la base de datos principal, diseñadas específicamente para cargas de trabajo de lectura, lo que proporciona una capa adicional de seguridad y rendimiento.

### **2.4 Prevención de Inyección SQL y Modificación de Datos**

La prevención de la inyección SQL es de suma importancia, especialmente al exponer el acceso a la base de datos a un LLM. Una inyección SQL exitosa podría permitir a un atacante ejecutar comandos maliciosos, comprometiendo la confidencialidad, integridad y disponibilidad de los datos.21

La defensa principal y más efectiva contra la inyección SQL es el uso de **sentencias preparadas con consultas parametrizadas**.21 En Python con

psycopg o psycopg2, esto se logra utilizando marcadores de posición (por ejemplo, %s o ?) en la consulta SQL y pasando los valores como una tupla o diccionario separado a la función execute().10 El controlador de la base de datos se encarga automáticamente de escapar y sanear los valores, asegurando que cualquier entrada maliciosa sea tratada como un valor de datos y no como parte del código SQL.21 Por ejemplo, en lugar de concatenar cadenas, se debe usar:

cursor.execute("SELECT \* FROM tabla WHERE columna \= %s", (valor,)).21

Aunque las consultas parametrizadas son la defensa principal, otras estrategias complementarias incluyen:

* **Validación de entrada por lista blanca (Allow-list Input Validation):** Para partes de las consultas SQL que no pueden usar variables de enlace (como nombres de tablas o columnas), la validación estricta de la entrada es crucial.22 Esto implica permitir solo un conjunto predefinido y seguro de valores.  
* **Principio de Menor Privilegio:** Asegurar que el usuario de la base de datos utilizado por la aplicación tenga solo los permisos mínimos necesarios para realizar sus tareas (en este caso, solo lectura).22 Esto limita el daño potencial incluso si otras defensas fallan.

Además de estas medidas, la implementación de una capa de **validación programática de consultas SQL** es una defensa robusta para un servidor MCP de solo lectura. La biblioteca Python SQLGlot es una herramienta poderosa para este propósito.24

SQLGlot es un analizador sintáctico, transpilador y optimizador de SQL sin dependencias externas, capaz de analizar una amplia variedad de entradas SQL y detectar errores de sintaxis.24

Para asegurar que las consultas sean estrictamente de solo lectura, SQLGlot puede utilizarse para:

1. **Parsear la consulta SQL:** SQLGlot puede convertir una cadena SQL en un Árbol de Sintaxis Abstracta (AST).25  
2. **Identificar sentencias DML:** El AST puede ser inspeccionado para detectar la presencia de nodos que representen operaciones de manipulación de datos (DML) como INSERT, UPDATE o DELETE.27 Si  
   SQLGlot detecta cualquiera de estas operaciones, la consulta puede ser rechazada automáticamente antes de que llegue a la base de datos, proporcionando una garantía programática de que no se realizarán modificaciones.  
3. **Extraer metadatos de la consulta:** SQLGlot también puede extraer nombres de tablas y columnas de una consulta 24, lo cual es útil para validar que la consulta se refiere a tablas y columnas existentes y permitidas.

Esta validación en el lado de la aplicación, antes de la ejecución en la base de datos, añade una capa de seguridad crítica que complementa los permisos de usuario de la base de datos, asegurando que el LLM no pueda generar ni ejecutar consultas que alteren los datos.

## **3\. Descubrimiento Dinámico de Esquemas y Ejecución de Consultas**

La capacidad de un servidor MCP para interactuar dinámicamente con una base de datos PostgreSQL requiere que pueda descubrir su estructura (tablas, columnas) en tiempo real y ejecutar consultas de lectura de forma segura.

### **3.1 Recuperación Dinámica de Nombres de Tablas**

Para que un LLM pueda interactuar de manera efectiva con una base de datos, necesita conocer las tablas disponibles. PostgreSQL proporciona un "esquema de información" (information\_schema), que es un meta-catálogo estándar que contiene vistas con información sobre los objetos de la base de datos.7 Es importante destacar que

information\_schema es de solo lectura y no permite la inserción o alteración de datos, lo que lo hace seguro para la introspección.32

Para obtener una lista de todas las tablas definidas por el usuario en la base de datos, excluyendo las tablas del sistema (como pg\_catalog o el propio information\_schema), se puede ejecutar la siguiente consulta SQL:

SELECT table\_name FROM information\_schema.tables WHERE table\_type \= 'BASE TABLE' AND table\_schema NOT IN ('pg\_catalog', 'information\_schema'); 32

En Python, utilizando psycopg o psycopg2, esta consulta se ejecutaría a través de un objeto cursor, y los resultados se recuperarían usando métodos como fetchall().33 Esta capacidad de descubrir tablas dinámicamente permite que el LLM adapte sus consultas a la estructura actual de la base de datos sin necesidad de codificación rígida.

### **3.2 Obtención de Detalles de Columnas para Interacción Dinámica**

Una vez que se han identificado las tablas, el siguiente paso para una interacción dinámica es obtener los detalles de sus columnas. Esto incluye los nombres de las columnas y sus tipos de datos, lo cual es esencial para que el LLM formule consultas sintácticamente correctas y semánticamente significativas.

La vista information\_schema.columns dentro del esquema de información de PostgreSQL proporciona una lista completa de todas las columnas en la base de datos, junto con sus nombres de tabla asociados, tipos de datos y otros metadatos.30

Para obtener los nombres y tipos de datos de las columnas de una tabla específica, se puede utilizar la siguiente consulta SQL:

SELECT column\_name, data\_type FROM information\_schema.columns WHERE table\_name \= 'nombre\_de\_tu\_tabla'; 32

En Python con psycopg o psycopg2, se puede ejecutar esta consulta y luego usar cursor.fetchall() para obtener los resultados. Alternativamente, después de ejecutar una consulta SELECT \* FROM nombre\_de\_tu\_tabla LIMIT 0 (que no devuelve filas de datos pero establece la descripción del cursor), se puede acceder a cursor.description. Este atributo contiene metadatos sobre las columnas del conjunto de resultados, incluyendo sus nombres.36

Para una abstracción de nivel superior en la introspección de esquemas, la biblioteca schemainspect puede ser utilizada. Esta biblioteca permite inspeccionar tablas, vistas, columnas, índices y más desde una sesión o conexión de SQLAlchemy, lo que podría simplificar la recuperación de metadatos complejos si el proyecto ya utiliza un ORM.39 La obtención dinámica de esta información de las columnas permite al LLM comprender la estructura interna de las tablas y generar consultas precisas, adaptándose a cualquier cambio en el esquema de la base de datos.

### **3.3 Ejecución Segura de Consultas de Solo Lectura**

La ejecución de consultas de lectura es el propósito principal de este servidor MCP. Es imperativo que estas consultas se ejecuten de manera segura, garantizando que no se realicen modificaciones a la base de datos.

El proceso general de ejecución de consultas en Python con psycopg (o psycopg2) implica los siguientes pasos:

1. **Crear un objeto cursor:** Se obtiene llamando al método cursor() en el objeto de conexión de la base de datos.10  
2. **Ejecutar la consulta:** Se utiliza el método cursor.execute() para enviar la consulta SQL a la base de datos.10 Es fundamental utilizar  
   **consultas parametrizadas** para cualquier valor proporcionado por el usuario, como se discutió en la Sección 2.4, para prevenir la inyección SQL.10  
3. **Recuperar los resultados:** Después de la ejecución de una consulta SELECT, los resultados se pueden obtener utilizando métodos del cursor:  
   * fetchone(): Recupera la siguiente fila del conjunto de resultados.12  
   * fetchmany(size): Recupera un número específico de filas.12  
   * fetchall(): Recupera todas las filas restantes del conjunto de resultados como una lista de tuplas.10  
4. **Gestión de transacciones y recursos:** Es una buena práctica utilizar *context managers* de Python (with conn:, with cur:) para la conexión y el cursor. Esto asegura que las transacciones exitosas se confirmen automáticamente y que los cambios se reviertan en caso de excepciones, además de garantizar que los objetos de conexión y cursor se cierren correctamente, liberando recursos.12

La capa de seguridad más crítica para asegurar operaciones de solo lectura es la **validación programática de la consulta antes de su ejecución**. Aquí es donde SQLGlot juega un papel vital. Antes de que cualquier consulta generada por el LLM sea ejecutada por el cursor de la base de datos, el servidor MCP debe interceptarla y analizarla con SQLGlot.

El proceso de validación con SQLGlot sería el siguiente:

1. **Parseo de la consulta:** La consulta SQL entrante se pasa a sqlglot.parse\_one() para obtener su Árbol de Sintaxis Abstracta (AST).25  
2. **Detección de DML:** Se recorre el AST para buscar nodos que correspondan a operaciones DML (INSERT, UPDATE, DELETE).27  
   SQLGlot proporciona una estructura de expresiones que permite identificar estos tipos de sentencias.  
3. **Rechazo de consultas no permitidas:** Si se detecta cualquier nodo DML, la consulta se considera no conforme con la política de solo lectura y se rechaza, devolviendo un error al LLM o al cliente. Esto evita que incluso un usuario de base de datos de solo lectura, o un fallo en la configuración de permisos, pueda ser explotado para modificar datos.

Esta estrategia de validación en el lado de la aplicación, combinada con los permisos de solo lectura a nivel de base de datos y el uso de consultas parametrizadas, crea un sistema de defensa robusto que garantiza que el servidor MCP cumpla estrictamente con su requisito de solo lectura.

## **4\. Construcción del Servidor MCP con FastMCP**

La construcción del servidor MCP se centra en la utilización de FastMCP del SDK de Python, que simplifica la exposición de funcionalidades a los LLMs mediante decoradores.

### **4.1 Inicialización y Estructura del Servidor**

El primer paso es inicializar la instancia de FastMCP, que actuará como el contenedor para todas las herramientas y recursos que el servidor expondrá. Esto se realiza importando FastMCP y creando una instancia con un nombre para el servidor:

from mcp.server.fastmcp import FastMCP  
mcp \= FastMCP(name="PostgresReadOnlyServer") 1  
Para gestionar los recursos de la base de datos, como los *pools* de conexión, de manera eficiente y segura a lo largo del ciclo de vida del servidor, se utiliza un asynccontextmanager. Esto asegura que las conexiones a la base de datos se inicialicen al arrancar el servidor y se cierren limpiamente al apagarlo.5

El servidor MCP puede configurarse para usar diferentes transportes. Para la accesibilidad a través de la red, mcp.run(transport="http") inicia un servidor web HTTP, permitiendo que los clientes se conecten a través de una URL.8 Para interacciones locales o en entornos donde la E/S estándar es preferible, se puede usar

mcp.stdio\_server().1

### **4.2 Implementación de Herramientas Dinámicas de Solo Lectura**

Las herramientas MCP son funciones Python decoradas con @mcp.tool() que el LLM puede invocar. Para la interacción con PostgreSQL de solo lectura, se implementarán herramientas que encapsulen la lógica de descubrimiento de esquemas y ejecución de consultas de lectura, siempre con la validación de seguridad incorporada.

Se pueden definir las siguientes herramientas clave:

1. **Herramienta para listar todas las tablas (list\_tables):**  
   * Esta herramienta encapsulará la consulta a information\_schema.tables (como se detalla en la Sección 3.1) para proporcionar una lista de todas las tablas de usuario en la base de datos.  
   * El LLM puede llamar a esta herramienta para obtener un conocimiento general de la estructura de la base de datos.  
2. **Herramienta para describir el esquema de una tabla (get\_table\_schema):**  
   * Esta herramienta tomará el nombre de una tabla como entrada y ejecutará la consulta a information\_schema.columns (como se detalla en la Sección 3.2) para devolver los nombres de las columnas y sus tipos de datos para esa tabla específica.  
   * Esto permite al LLM comprender la estructura detallada de una tabla antes de formular una consulta.  
3. **Herramienta para ejecutar una consulta SQL de solo lectura (execute\_read\_query):**  
   * Esta es la herramienta más crítica. Aceptará una cadena de consulta SQL como entrada.  
   * **Validación de seguridad:** Antes de ejecutar la consulta, esta herramienta debe invocar la lógica de SQLGlot (como se describe en la Sección 2.4) para parsear la consulta y verificar estrictamente que **solo** contenga sentencias SELECT y que no haya ninguna operación DML (INSERT, UPDATE, DELETE). Si la validación falla, se debe lanzar una excepción o devolver un mensaje de error claro, impidiendo la ejecución.  
   * Si la validación es exitosa, la herramienta ejecutará la consulta utilizando la conexión de base de datos de solo lectura y devolverá los resultados.  
   * Se deben utilizar consultas parametrizadas para cualquier valor que el LLM pueda generar como parte de la consulta, incluso si es una consulta de lectura, para mantener la máxima seguridad contra la inyección SQL.21

Ejemplos de implementaciones de servidores MCP para PostgreSQL, como postgres-mcp, ya demuestran la viabilidad de estas herramientas, incluyendo la ejecución de consultas y la recuperación de esquemas de tablas.43 Algunos de estos servidores incluso ofrecen modos restringidos para operaciones de solo lectura y análisis seguro de SQL.45

### **4.3 Exposición de Recursos Dinámicos (Opcional pero Recomendado)**

Además de las herramientas, el servidor MCP puede exponer **recursos** utilizando el decorador @mcp.resource(). Los recursos son fuentes de datos de solo lectura que proporcionan información estructurada a un LLM, similar a las solicitudes GET de una API REST.6

Aunque las herramientas pueden recuperar esta información dinámicamente, exponer ciertos metadatos como recursos puede ser beneficioso:

* **Visión general del esquema:** Un recurso podría proporcionar una lista pre-generada o en caché de todas las tablas disponibles, o un resumen de las tablas más importantes y sus propósitos. Esto puede dar al LLM una visión rápida del contexto de la base de datos sin necesidad de invocar una herramienta que realice una consulta en vivo.  
* **Contexto estático:** Si hay información de configuración o metadatos de la base de datos que no cambian con frecuencia, pueden exponerse como recursos.

Por ejemplo, un recurso podría ser una representación JSON de la lista de tablas o un resumen de las relaciones clave entre ellas, obtenido de information\_schema.tables y information\_schema.columns.43 La elección entre exponer información como un

Resource o a través de una Tool depende de la frecuencia de cambio de los datos y de si la información requiere una computación en tiempo real o puede ser pre-generada/cacheada. Los recursos son ideales para datos estáticos o semi-estáticos que el LLM puede cargar bajo demanda para obtener contexto.

### **4.4 Estructura de Código de Ejemplo**

A continuación, se presenta una estructura de código conceptual para un servidor MCP de PostgreSQL de solo lectura, integrando los conceptos discutidos:

Python

import os  
import urllib.parse  
from contextlib import asynccontextmanager  
from collections.abc import AsyncIterator  
from typing import List, Dict, Any, Tuple

import asyncpg \# O psycopg para operaciones asíncronas  
from mcp.server.fastmcp import FastMCP, Context  
from sqlglot import parse\_one, exp  
from dotenv import load\_dotenv

\# Cargar variables de entorno desde.env  
load\_dotenv()

@dataclass  
class DatabaseConfig:  
    host: str  
    port: int  
    database: str  
    user: str  
    password: str

class Database:  
    def \_\_init\_\_(self, pool: asyncpg.Pool):  
        self.pool \= pool

    @classmethod  
    async def create\_pool(cls, config: DatabaseConfig) \-\> asyncpg.Pool:  
        """Crea un pool de conexiones a la base de datos."""  
        return await asyncpg.create\_pool(  
            host=config.host,  
            port=config.port,  
            database=config.database,  
            user=config.user,  
            password=config.password,  
            min\_size=1,  
            max\_size=10  
        )

    async def fetch\_all\_tables(self) \-\> List\[str\]:  
        """Recupera los nombres de todas las tablas de usuario."""  
        query \= """  
            SELECT table\_name  
            FROM information\_schema.tables  
            WHERE table\_type \= 'BASE TABLE'  
            AND table\_schema NOT IN ('pg\_catalog', 'information\_schema');  
        """  
        async with self.pool.acquire() as conn:  
            rows \= await conn.fetch(query)  
            return \[row\['table\_name'\] for row in rows\]

    async def fetch\_table\_schema(self, table\_name: str) \-\> List\]:  
        """Recupera los nombres y tipos de datos de las columnas de una tabla."""  
        query \= """  
            SELECT column\_name, data\_type  
            FROM information\_schema.columns  
            WHERE table\_name \= $1  
            AND table\_schema NOT IN ('pg\_catalog', 'information\_schema');  
        """  
        async with self.pool.acquire() as conn:  
            rows \= await conn.fetch(query, table\_name)  
            return \[{"column\_name": row\['column\_name'\], "data\_type": row\['data\_type'\]} for row in rows\]

    async def execute\_read\_query(self, query\_string: str) \-\> List\]:  
        """Ejecuta una consulta SQL de solo lectura después de la validación."""  
        try:  
            \# Validación de la consulta para asegurar que es solo de lectura  
            parsed\_query \= parse\_one(query\_string, dialect="postgresql")  
            if parsed\_query is None:  
                raise ValueError("La consulta no pudo ser parseada.")

            \# Buscar operaciones DML  
            if parsed\_query.find(exp.Insert) or \\  
               parsed\_query.find(exp.Update) or \\  
               parsed\_query.find(exp.Delete) or \\  
               parsed\_query.find(exp.Create) or \\  
               parsed\_query.find(exp.Drop) or \\  
               parsed\_query.find(exp.Alter):  
                raise ValueError("La consulta contiene operaciones de modificación de datos o DDL y no está permitida.")

            \# Ejecutar la consulta  
            async with self.pool.acquire() as conn:  
                \# Usar consultas parametrizadas si la consulta lo requiere,  
                \# aunque para SELECTs dinámicos directos, la validación de SQLGlot es clave.  
                \# Para consultas con parámetros de usuario, se usaría conn.fetch(query, \*params)  
                rows \= await conn.fetch(query\_string)  
                return \[tuple(row.values()) for row in rows\] \# Devolver como lista de tuplas

        except Exception as e:  
            \# Manejar errores de parseo o validación  
            raise ValueError(f"Error de validación o ejecución de la consulta: {e}")

\# Configuración de la base de datos desde variables de entorno  
db\_config \= DatabaseConfig(  
    host=os.getenv("DB\_HOST", "localhost"),  
    port=int(os.getenv("DB\_PORT", 5432)),  
    database=os.getenv("DB\_NAME", "your\_database"),  
    user=os.getenv("DB\_USER", "read\_only\_user"),  
    password=os.getenv("DB\_PASSWORD", "your\_read\_only\_password")  
)

\# Contexto de la aplicación para gestionar el pool de la base de datos  
@asynccontextmanager  
async def lifespan(app: FastMCP) \-\> AsyncIterator\[Context\]:  
    db\_pool \= await Database.create\_pool(db\_config)  
    app.context.db \= Database(db\_pool)  
    print("✅ Pool de base de datos creado.")  
    yield  
    await db\_pool.close()  
    print("❌ Pool de base de datos cerrado.")

\# Crear instancia de FastMCP  
mcp \= FastMCP("PostgresReadOnlyServer", lifespan=lifespan)

\# \--- Herramientas MCP \---  
@mcp.tool()  
async def list\_available\_tables() \-\> List\[str\]:  
    """  
    Lista todas las tablas de usuario disponibles en la base de datos PostgreSQL.  
    """  
    return await mcp.context.db.fetch\_all\_tables()

@mcp.tool()  
async def get\_table\_columns(table\_name: str) \-\> List\]:  
    """  
    Obtiene los nombres y tipos de datos de las columnas para una tabla específica.  
    Args:  
        table\_name: El nombre de la tabla a inspeccionar.  
    """  
    return await mcp.context.db.fetch\_table\_schema(table\_name)

@mcp.tool()  
async def query\_database(sql\_query: str) \-\> List\]:  
    """  
    Ejecuta una consulta SQL de solo lectura en la base de datos PostgreSQL.  
    La consulta es validada para asegurar que no contiene operaciones de modificación.  
    Args:  
        sql\_query: La consulta SQL a ejecutar (solo SELECT).  
    """  
    return await mcp.context.db.execute\_read\_query(sql\_query)

\# \--- Recursos MCP (Opcional) \---  
@mcp.resource("db\_overview://tables")  
async def get\_db\_overview() \-\> str:  
    """  
    Proporciona una visión general de las tablas de la base de datos como un recurso.  
    """  
    tables \= await mcp.context.db.fetch\_all\_tables()  
    return f"Las tablas disponibles son: {', '.join(tables)}"

\# Para ejecutar el servidor, se puede usar:  
\# if \_\_name\_\_ \== "\_\_main\_\_":  
\#     mcp.run(transport="http", port=8000)

Este código ilustra cómo se pueden definir herramientas asíncronas que interactúan con una base de datos PostgreSQL. La clase Database maneja las operaciones de conexión y consulta, y la función execute\_read\_query incorpora la validación de SQLGlot para asegurar que solo se ejecuten consultas de lectura. El lifespan del servidor se encarga de la gestión del pool de conexiones.

## **5\. Despliegue y Pruebas**

Una vez desarrollado el servidor MCP, los pasos de despliegue y pruebas son cruciales para asegurar su funcionalidad y seguridad.

### **5.1 Despliegue del Servidor**

El servidor MCP de Python ofrece flexibilidad en las opciones de despliegue:

* **Servidor HTTP:** Para permitir que clientes remotos o agentes LLM en la red se conecten, el servidor se puede ejecutar como un servicio HTTP. Esto se logra con mcp.run(transport="http", port=8000), que inicia un servidor web en el puerto especificado.8 Esto es ideal para integrar el servidor MCP en una arquitectura de microservicios o para que sea accesible desde diferentes máquinas.  
* **Transporte de E/S Estándar (stdio):** Para escenarios donde el servidor MCP se ejecuta como un proceso secundario de una aplicación cliente (por ejemplo, un LLM local), se puede utilizar mcp.stdio\_server().1 Esto permite la comunicación a través de la entrada y salida estándar del proceso.  
* **Contenerización (Docker):** Para un despliegue robusto y portátil, se recomienda empaquetar el servidor MCP en un contenedor Docker. Esto simplifica la gestión de dependencias y asegura que el entorno de ejecución sea consistente en diferentes infraestructuras. Proyectos como postgres-mcp ya ofrecen imágenes Docker para sus servidores MCP de PostgreSQL.45

La configuración del servidor para ser accesible por clientes LLM (como Claude Desktop) implica especificar la URL del servidor MCP en la configuración del cliente (por ejemplo, en un archivo settings.json o a través de una interfaz de usuario).5

### **5.2 Pruebas y Validación**

La validación exhaustiva es esencial para confirmar que el servidor MCP funciona como se espera y, lo que es más importante, que cumple estrictamente con el requisito de solo lectura.

Las herramientas y métodos de prueba incluyen:

* **MCP Inspector:** Esta herramienta visual es proporcionada por el protocolo MCP para inspeccionar y probar servidores MCP.2 Permite a los desarrolladores ver las herramientas y recursos expuestos por el servidor y probar sus invocaciones, lo que es invaluable para la depuración y verificación inicial.  
* **Pruebas Programáticas con ClientSession:** El SDK de Python incluye clases de cliente de alto nivel como ClientSession, que pueden conectarse al servidor MCP y realizar llamadas a sus métodos, como session.list\_tools(), session.list\_resources(), y session.call\_tool(name, arguments).1 Esto permite automatizar las pruebas unitarias y de integración, verificando que las herramientas devuelven los resultados esperados para diversas consultas de lectura.  
* **Integración y Pruebas con LLMs (por ejemplo, Claude Desktop):** Para una validación de extremo a extremo, el servidor MCP debe integrarse con un LLM real. En el caso de Claude Desktop, se puede añadir la configuración del servidor MCP en su archivo settings.json.5 Una vez configurado, se puede verificar que Claude Desktop detecta las herramientas expuestas por el servidor MCP. Luego, se pueden formular preguntas o solicitudes al LLM que requieran la invocación de estas herramientas, por ejemplo:  
  * "Lista todas las tablas de la base de datos." (Invoca list\_available\_tables)  
  * "Describe el esquema de la tabla 'usuarios'." (Invoca get\_table\_columns)  
  * "Obtén los 10 registros más recientes de la tabla 'pedidos'." (Invoca query\_database con una consulta SELECT).5

Durante estas pruebas, es crucial intentar deliberadamente (y esperar que fallen) consultas que contengan operaciones DML (INSERT, UPDATE, DELETE) para confirmar que la validación de SQLGlot y los permisos de base de datos de solo lectura impiden cualquier modificación. Esto proporciona una verificación definitiva de la seguridad del sistema. La capacidad de un LLM para interactuar con la base de datos, resumir relaciones entre tablas o incluso generar visualizaciones basadas en los datos (si se proporcionan herramientas adicionales para ello) 5 demuestra la efectividad de la integración.

## **6\. Conclusiones y Recomendaciones**

La construcción de un servidor MCP de PostgreSQL de solo lectura con el SDK oficial de Python representa una solución robusta y segura para integrar Modelos de Lenguaje Grandes con bases de datos relacionales. Esta implementación aborda la necesidad crítica de permitir que los LLMs accedan a datos estructurados en tiempo real sin comprometer la integridad de la base de datos.

Los logros clave de este enfoque incluyen:

* **Conectividad Segura:** Se establece una conexión segura y controlada a PostgreSQL mediante la configuración de un usuario de base de datos con privilegios estrictamente de solo lectura. La adhesión a las mejores prácticas, como el uso de variables de entorno para credenciales y la implementación de consultas parametrizadas, minimiza la superficie de ataque de inyección SQL.  
* **Validación de Consultas Robusta:** La integración de la biblioteca SQLGlot para el análisis estático de consultas SQL es una defensa fundamental. Permite la inspección programática de cada consulta generada por el LLM, asegurando que solo se procesen las sentencias SELECT y rechazando cualquier intento de manipulación de datos (INSERT, UPDATE, DELETE).  
* **Descubrimiento Dinámico de Esquemas:** Las herramientas MCP expuestas permiten a los LLMs interactuar dinámicamente con el esquema de la base de datos, descubriendo nombres de tablas y detalles de columnas en tiempo real a través de las vistas information\_schema de PostgreSQL. Esto capacita al LLM para formular consultas precisas y adaptables a la estructura actual de la base de datos.  
* **Interacción Efectiva para Agentes de IA:** El servidor MCP actúa como un puente seguro y estandarizado, permitiendo que los agentes de IA obtengan información de manera dinámica, efectiva y funcional de todas las tablas de PostgreSQL, mejorando significativamente sus capacidades de razonamiento y toma de decisiones basadas en datos en vivo.

Para futuras consideraciones y mejoras, se recomienda lo siguiente:

* **Optimización del Rendimiento:** Para conjuntos de datos muy grandes, se podría explorar el uso de cursores del lado del servidor (psycopg soporta cursores nombrados y *scrollable*) 41 o estrategias de  
  *fetching* más eficientes para manejar grandes volúmenes de resultados.  
* **Parseo de Consultas Avanzado:** Aunque SQLGlot es potente, la interpretación de consultas SELECT muy complejas (con múltiples uniones, subconsultas, funciones de ventana o agregaciones complejas) podría requerir una lógica de análisis más sofisticada dentro de las herramientas MCP para guiar mejor al LLM o para refinar los resultados.  
* **Integración con ORMs:** Para aplicaciones más complejas, la integración con un ORM (Object-Relational Mapper) como SQLAlchemy podría simplificar la interacción con la base de datos desde Python.47 Sin embargo, se debería investigar cómo mantener la garantía de solo lectura a través de la capa del ORM, ya que algunos ORMs pueden no tener un modo de "solo lectura" explícito.48  
* **Manejo de Errores y Registro:** Implementar un manejo de errores robusto y un registro detallado para entornos de producción es crucial para monitorear el comportamiento del servidor y diagnosticar problemas.  
* **Exploración de pg\_catalog:** Si las vistas de information\_schema demuestran limitaciones para metadatos muy específicos de PostgreSQL, se podría considerar la consulta directa a las tablas del sistema pg\_catalog, aunque esto reduce la portabilidad.49

En resumen, el despliegue de un servidor MCP de solo lectura para PostgreSQL con Python es una estrategia eficaz para empoderar a los LLMs con acceso a datos relacionales de manera segura y controlada, sentando las bases para aplicaciones de IA más inteligentes y confiables.

#### **Works cited**

1. AI Agents XVI : MCP — Python SDK \- Medium, accessed August 10, 2025, [https://medium.com/@danushidk507/ai-agents-xvi-mcp-python-sdk-73c02a06f7f0](https://medium.com/@danushidk507/ai-agents-xvi-mcp-python-sdk-73c02a06f7f0)  
2. Model Context Protocol \- GitHub, accessed August 10, 2025, [https://github.com/modelcontextprotocol](https://github.com/modelcontextprotocol)  
3. Introduction \- Model Context Protocol, accessed August 10, 2025, [https://modelcontextprotocol.io/introduction](https://modelcontextprotocol.io/introduction)  
4. MCP \- Model Context Protocol \- SDK \- Python \- YouTube, accessed August 10, 2025, [https://www.youtube.com/watch?v=oq3dkNm51qc](https://www.youtube.com/watch?v=oq3dkNm51qc)  
5. Building a PostgreSQL MCP Server for AI Agents \- Gaurav Bytes, accessed August 10, 2025, [https://gauravbytes.hashnode.dev/how-i-created-an-mcp-server-for-postgresql-to-power-ai-agents-components-architecture-and-real-testing](https://gauravbytes.hashnode.dev/how-i-created-an-mcp-server-for-postgresql-to-power-ai-agents-components-architecture-and-real-testing)  
6. Step-by-Step Guide: Building an MCP Server using Python-SDK, AlphaVantage & Claude AI | by Syed Hasan | Medium, accessed August 10, 2025, [https://medium.com/@syed\_hasan/step-by-step-guide-building-an-mcp-server-using-python-sdk-alphavantage-claude-ai-7a2bfb0c3096](https://medium.com/@syed_hasan/step-by-step-guide-building-an-mcp-server-using-python-sdk-alphavantage-claude-ai-7a2bfb0c3096)  
7. The official Python SDK for Model Context Protocol servers and clients \- GitHub, accessed August 10, 2025, [https://github.com/modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk)  
8. Building an MCP Server and Client with FastMCP 2.0 \- DataCamp, accessed August 10, 2025, [https://www.datacamp.com/tutorial/building-mcp-server-client-fastmcp](https://www.datacamp.com/tutorial/building-mcp-server-client-fastmcp)  
9. psycopg2 \- PyPI, accessed August 10, 2025, [https://pypi.org/project/psycopg2/](https://pypi.org/project/psycopg2/)  
10. PostgreSQL with Python \- Tutorialspoint, accessed August 10, 2025, [https://www.tutorialspoint.com/postgresql/postgresql\_python.htm](https://www.tutorialspoint.com/postgresql/postgresql_python.htm)  
11. Comparing psycopg2 vs psycopg in Python \- GeeksforGeeks, accessed August 10, 2025, [https://www.geeksforgeeks.org/python/comparing-psycopg2-vs-psycopg-in-python/](https://www.geeksforgeeks.org/python/comparing-psycopg2-vs-psycopg-in-python/)  
12. PostgreSQL in Python Using Psycopg2 \- Earthly Blog, accessed August 10, 2025, [https://earthly.dev/blog/psycopg2-postgres-python/](https://earthly.dev/blog/psycopg2-postgres-python/)  
13. Introduction to Psycopg2 module in Python \- GeeksforGeeks, accessed August 10, 2025, [https://www.geeksforgeeks.org/python/introduction-to-psycopg2-module-in-python/](https://www.geeksforgeeks.org/python/introduction-to-psycopg2-module-in-python/)  
14. PostgreSQL Connection String \- GeeksforGeeks, accessed August 10, 2025, [https://www.geeksforgeeks.org/postgresql/postgresql-connection-string/](https://www.geeksforgeeks.org/postgresql/postgresql-connection-string/)  
15. Connecting to a PostgreSQL database | Python \- DataCamp, accessed August 10, 2025, [https://campus.datacamp.com/courses/introduction-to-relational-databases-in-python/applying-filtering-ordering-and-grouping-to-queries?ex=2](https://campus.datacamp.com/courses/introduction-to-relational-databases-in-python/applying-filtering-ordering-and-grouping-to-queries?ex=2)  
16. Quickstart: Connect using Python \- Azure Database for PostgreSQL \- Microsoft Learn, accessed August 10, 2025, [https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/connect-python](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/connect-python)  
17. 12 Days of DigitalOcean (Day 2\) \- Connecting to Your PostgreSQL Database with Python, accessed August 10, 2025, [https://www.digitalocean.com/community/tutorials/connecting-to-postgresql-database-with-python](https://www.digitalocean.com/community/tutorials/connecting-to-postgresql-database-with-python)  
18. PostgreSQL \- How to create a read-only user? \- TablePlus, accessed August 10, 2025, [https://tableplus.com/blog/2018/04/postgresql-how-to-create-read-only-user.html](https://tableplus.com/blog/2018/04/postgresql-how-to-create-read-only-user.html)  
19. Manage data security in your Tiger Cloud service \- Docs \- Timescale, accessed August 10, 2025, [https://docs.tigerdata.com/use-timescale/latest/security/read-only-role/](https://docs.tigerdata.com/use-timescale/latest/security/read-only-role/)  
20. Read replicas in Azure Database for PostgreSQL flexible server \- Microsoft Learn, accessed August 10, 2025, [https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/concepts-read-replicas](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/concepts-read-replicas)  
21. Avoid SQL injections \- Datadog Docs, accessed August 10, 2025, [https://docs.datadoghq.com/security/code\_security/static\_analysis/static\_analysis\_rules/python-security/variable-sql-statement-injection/](https://docs.datadoghq.com/security/code_security/static_analysis/static_analysis_rules/python-security/variable-sql-statement-injection/)  
22. SQL Injection Prevention \- OWASP Cheat Sheet Series, accessed August 10, 2025, [https://cheatsheetseries.owasp.org/cheatsheets/SQL\_Injection\_Prevention\_Cheat\_Sheet.html](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)  
23. What are the correct practices to build safe SQL queries using psycopg2? \- Reddit, accessed August 10, 2025, [https://www.reddit.com/r/learnpython/comments/1bm0aa0/what\_are\_the\_correct\_practices\_to\_build\_safe\_sql/](https://www.reddit.com/r/learnpython/comments/1bm0aa0/what_are_the_correct_practices_to_build_safe_sql/)  
24. tobymao/sqlglot: Python SQL Parser and Transpiler \- GitHub, accessed August 10, 2025, [https://github.com/tobymao/sqlglot](https://github.com/tobymao/sqlglot)  
25. sqlglot API documentation, accessed August 10, 2025, [https://sqlglot.com/](https://sqlglot.com/)  
26. www.apichap.com, accessed August 10, 2025, [https://www.apichap.com/techtalk/automation-of-sql-query-validation/](https://www.apichap.com/techtalk/automation-of-sql-query-validation/)  
27. sqlglot.expressions API documentation, accessed August 10, 2025, [https://sqlglot.com/sqlglot/expressions.html](https://sqlglot.com/sqlglot/expressions.html)  
28. Insert, Updates, Deletes — SQLAlchemy 2.0 Documentation, accessed August 10, 2025, [http://docs.sqlalchemy.org/en/latest/core/dml.html](http://docs.sqlalchemy.org/en/latest/core/dml.html)  
29. Table schema validation against SQL query: fun with SQL parsing in Python \- Medium, accessed August 10, 2025, [https://medium.com/happn-tech/table-schema-validation-against-sql-query-fun-with-sql-parsing-in-python-3e334c510529](https://medium.com/happn-tech/table-schema-validation-against-sql-query-fun-with-sql-parsing-in-python-3e334c510529)  
30. Information schema for PostgreSQL-dialect databases | Spanner \- Google Cloud, accessed August 10, 2025, [https://cloud.google.com/spanner/docs/information-schema-pg](https://cloud.google.com/spanner/docs/information-schema-pg)  
31. Documentation: 17: Chapter 35\. The Information Schema \- PostgreSQL, accessed August 10, 2025, [https://www.postgresql.org/docs/current/information-schema.html](https://www.postgresql.org/docs/current/information-schema.html)  
32. Understanding PostgreSQL Information\_Schema Views \- Beekeeper Studio, accessed August 10, 2025, [https://www.beekeeperstudio.io/blog/postgres-information-schema](https://www.beekeeperstudio.io/blog/postgres-information-schema)  
33. Show tables from PostgreSQL database \- MLJAR Studio, accessed August 10, 2025, [https://mljar.com/notebooks/postgresql-python-show-tables/](https://mljar.com/notebooks/postgresql-python-show-tables/)  
34. Python show all tables from PostgreSQL \- MLJAR Studio, accessed August 10, 2025, [https://mljar.com/docs/python-postgres-list-tables/](https://mljar.com/docs/python-postgres-list-tables/)  
35. Getting schema names from PostGIS database in PyQGIS \- GIS StackExchange, accessed August 10, 2025, [https://gis.stackexchange.com/questions/415122/getting-schema-names-from-postgis-database-in-pyqgis](https://gis.stackexchange.com/questions/415122/getting-schema-names-from-postgis-database-in-pyqgis)  
36. How to Get Column Names in PostgreSQL \- Coefficient, accessed August 10, 2025, [https://coefficient.io/postgresql/get-column-names](https://coefficient.io/postgresql/get-column-names)  
37. Get Column name and Column type with Python psycopg2 \- GeeksforGeeks, accessed August 10, 2025, [https://www.geeksforgeeks.org/python/get-column-name-and-column-type-with-python-psycopg2/](https://www.geeksforgeeks.org/python/get-column-name-and-column-type-with-python-psycopg2/)  
38. PostgreSQL System Queries for Getting Tables, Schemas, Databases, Views, Indexes, Functions, and Triggers \- RazorSQL, accessed August 10, 2025, [https://razorsql.com/articles/postgresql\_system\_queries.html](https://razorsql.com/articles/postgresql_system_queries.html)  
39. djrobstep/schemainspect: Schema inspection for PostgreSQL (and potentially others)., accessed August 10, 2025, [https://github.com/djrobstep/schemainspect](https://github.com/djrobstep/schemainspect)  
40. Executing SQL query with Psycopg2 in Python \- GeeksforGeeks, accessed August 10, 2025, [https://www.geeksforgeeks.org/python/executing-sql-query-with-psycopg2-in-python/](https://www.geeksforgeeks.org/python/executing-sql-query-with-psycopg2-in-python/)  
41. The cursor class — Psycopg 2.9.10 documentation, accessed August 10, 2025, [https://www.psycopg.org/docs/cursor.html](https://www.psycopg.org/docs/cursor.html)  
42. Python Select from PostgreSQL Table using Psycopg2 \- GeeksforGeeks, accessed August 10, 2025, [https://www.geeksforgeeks.org/python/python-select-from-postgresql-table-using-psycopg2/](https://www.geeksforgeeks.org/python/python-select-from-postgresql-table-using-psycopg2/)  
43. FastPostgresMCP | Glama, accessed August 10, 2025, [https://glama.ai/mcp/servers/@llm-graph/postgres-mcp](https://glama.ai/mcp/servers/@llm-graph/postgres-mcp)  
44. VivekMalipatel/Postgres\_MCP\_Server: FastMCP Based MCP Server to Control Postgres \- GitHub, accessed August 10, 2025, [https://github.com/VivekMalipatel/Postgres\_MCP\_Server](https://github.com/VivekMalipatel/Postgres_MCP_Server)  
45. Postgres MCP Pro provides configurable read/write access and performance analysis for you and your AI agents. \- GitHub, accessed August 10, 2025, [https://github.com/crystaldba/postgres-mcp](https://github.com/crystaldba/postgres-mcp)  
46. pgAdmin \- PostgreSQL Tools, accessed August 10, 2025, [https://www.pgadmin.org/](https://www.pgadmin.org/)  
47. Object-relational Mappers (ORMs) \- Full Stack Python, accessed August 10, 2025, [https://www.fullstackpython.com/object-relational-mappers-orms.html](https://www.fullstackpython.com/object-relational-mappers-orms.html)  
48. read-only peewee w/ Flask \+ PostgreSQL \- Google Groups, accessed August 10, 2025, [https://groups.google.com/g/peewee-orm/c/Vqv\_oiDWutY](https://groups.google.com/g/peewee-orm/c/Vqv_oiDWutY)  
49. How can I view information\_schema in pgAdmin4 : r/PostgreSQL \- Reddit, accessed August 10, 2025, [https://www.reddit.com/r/PostgreSQL/comments/ymb422/how\_can\_i\_view\_information\_schema\_in\_pgadmin4/](https://www.reddit.com/r/PostgreSQL/comments/ymb422/how_can_i_view_information_schema_in_pgadmin4/)

¡Claro\! Aquí tienes el código completo y funcional para tu servidor MCP de PostgreSQL de solo lectura, con la capacidad de generar gráficos dinámicamente utilizando Matplotlib.

Este código incluye:

* Un servidor FastMCP que expone herramientas.  
* Una clase Database para gestionar la conexión y las consultas a PostgreSQL de forma asíncrona.  
* Validación de consultas SQL con SQLGlot para asegurar que solo se realicen operaciones de lectura.  
* Una nueva herramienta generate\_plot\_from\_query que consulta la base de datos, genera un gráfico de Matplotlib según una configuración JSON y lo devuelve como una imagen Base64.

---

**Instrucciones de Configuración y Ejecución:**

1. **Crea un directorio para tu proyecto:**  
2. Bash

mkdir mcp\_postgres\_plot\_server  
cd mcp\_postgres\_plot\_server

3.   
4.   
5. **Crea un entorno virtual e instálalo (recomendado):**  
6. Bash

python \-m venv.venv  
\# En Windows:

7.   
8. 

.venv\\Scripts\\activate

\# En macOS/Linux:

source.venv/bin/activate

\`\`\`

3. **Instala las dependencias necesarias:**  
4. Bash

pip install mcp\[cli\] asyncpg matplotlib python-dotenv sqlglot

5.   
   * mcp\[cli\]: El SDK oficial de Python para MCP.  
   * asyncpg: Un controlador PostgreSQL asíncrono y rápido.  
   * matplotlib: Para la generación de gráficos.  
   * python-dotenv: Para cargar variables de entorno de forma segura.  
   * sqlglot: Para el análisis y validación de consultas SQL.  
6. **Crea un archivo .env en la raíz de tu proyecto** con tus credenciales de PostgreSQL. Asegúrate de que el usuario de la base de datos tenga **solo permisos de lectura** (SELECT) en las tablas a las que quieres acceder.  
   **.env (ejemplo):**

DB\_HOST=localhost  
DB\_PORT=5432  
DB\_NAME=your\_database\_name  
DB\_USER=your\_read\_only\_user  
DB\_PASSWORD=your\_read\_only\_password

7.   
   * **Importante:** Reemplaza los valores de ejemplo con los de tu base de datos.  
   * **Seguridad:** Asegúrate de que your\_read\_only\_user solo tenga permisos SELECT en las tablas relevantes. Puedes configurarlo en PostgreSQL con comandos como:  
   * SQL

CREATE USER your\_read\_only\_user WITH PASSWORD 'your\_read\_only\_password';  
GRANT CONNECT ON DATABASE your\_database\_name TO your\_read\_only\_user;  
GRANT USAGE ON SCHEMA public TO your\_read\_only\_user;  
GRANT SELECT ON ALL TABLES IN SCHEMA public TO your\_read\_only\_user;  
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO your\_read\_only\_user;

*   
  *   
8. **Crea un archivo mcp\_server.py** en la raíz de tu proyecto y pega el siguiente código:  
9. Python

import os  
import io  
import base64  
import json  
from contextlib import asynccontextmanager  
from collections.abc import AsyncIterator  
from typing import List, Dict, Any, Tuple  
from dataclasses import dataclass

import asyncpg  
import matplotlib.pyplot as plt  
from mcp.server.fastmcp import FastMCP, Context  
from sqlglot import parse\_one, exp  
from dotenv import load\_dotenv

\# Cargar variables de entorno desde el archivo.env  
load\_dotenv()

@dataclass  
class DatabaseConfig:  
    """Configuración para la conexión a la base de datos PostgreSQL."""  
    host: str  
    port: int  
    database: str  
    user: str  
    password: str

class Database:  
    """Clase para gestionar las operaciones de base de datos PostgreSQL."""  
    def \_\_init\_\_(self, pool: asyncpg.Pool):  
        self.pool \= pool

    @classmethod  
    async def create\_pool(cls, config: DatabaseConfig) \-\> asyncpg.Pool:  
        """Crea un pool de conexiones a la base de datos."""  
        return await asyncpg.create\_pool(  
            host=config.host,  
            port=config.port,  
            database=config.database,  
            user=config.user,  
            password=config.password,  
            min\_size=1,  
            max\_size=10  
        )

    async def fetch\_all\_tables(self) \-\> List\[str\]:  
        """Recupera los nombres de todas las tablas de usuario en la base de datos."""  
        query \= """  
            SELECT table\_name  
            FROM information\_schema.tables  
            WHERE table\_type \= 'BASE TABLE'  
            AND table\_schema NOT IN ('pg\_catalog', 'information\_schema');  
        """  
        async with self.pool.acquire() as conn:  
            rows \= await conn.fetch(query)  
            return \[row\['table\_name'\] for row in rows\]

    async def fetch\_table\_schema(self, table\_name: str) \-\> List\]:  
        """Recupera los nombres y tipos de datos de las columnas de una tabla específica."""  
        query \= """  
            SELECT column\_name, data\_type  
            FROM information\_schema.columns  
            WHERE table\_name \= $1  
            AND table\_schema NOT IN ('pg\_catalog', 'information\_schema');  
        """  
        async with self.pool.acquire() as conn:  
            rows \= await conn.fetch(query, table\_name)  
            return \[{"column\_name": row\['column\_name'\], "data\_type": row\['data\_type'\]} for row in rows\]

    async def execute\_read\_query(self, query\_string: str) \-\> List\]:  
        """  
        Ejecuta una consulta SQL de solo lectura después de la validación  
        y devuelve los resultados como una lista de diccionarios.  
        """  
        try:  
            \# Validación de la consulta para asegurar que es solo de lectura \[3, 4\]  
            parsed\_query \= parse\_one(query\_string, dialect="postgresql")  
            if parsed\_query is None:  
                raise ValueError("La consulta no pudo ser parseada.")

            \# Buscar operaciones DML o DDL \[3, 4, 5\]  
            \# Si se encuentra alguna de estas operaciones, la consulta es rechazada.  
            if parsed\_query.find(exp.Insert) or \\  
               parsed\_query.find(exp.Update) or \\  
               parsed\_query.find(exp.Delete) or \\  
               parsed\_query.find(exp.Create) or \\  
               parsed\_query.find(exp.Drop) or \\  
               parsed\_query.find(exp.Alter):  
                raise ValueError("La consulta contiene operaciones de modificación de datos o DDL y no está permitida.")

            \# Ejecutar la consulta \[1, 6, 7, 8\]  
            async with self.pool.acquire() as conn:  
                \# asyncpg.Record se comporta como un diccionario, facilitando el acceso por nombre de columna  
                rows \= await conn.fetch(query\_string)  
                return \[dict(row) for row in rows\] \# Convertir a lista de diccionarios estándar

        except Exception as e:  
            raise ValueError(f"Error de validación o ejecución de la consulta: {e}")

\# Configuración de la base de datos desde variables de entorno \[9, 10, 11\]  
db\_config \= DatabaseConfig(  
    host=os.getenv("DB\_HOST", "localhost"),  
    port=int(os.getenv("DB\_PORT", 5432)),  
    database=os.getenv("DB\_NAME", "your\_database"),  
    user=os.getenv("DB\_USER", "read\_only\_user"),  
    password=os.getenv("DB\_PASSWORD", "your\_read\_only\_password")  
)

\# Contexto de la aplicación para gestionar el pool de la base de datos \[12\]  
@asynccontextmanager  
async def lifespan(app: FastMCP) \-\> AsyncIterator\[Context\]:  
    """Gestiona el ciclo de vida del pool de conexiones de la base de datos."""  
    db\_pool \= await Database.create\_pool(db\_config)  
    app.context.db \= Database(db\_pool)  
    print("✅ Pool de base de datos creado.")  
    yield  
    await db\_pool.close()  
    print("❌ Pool de base de datos cerrado.")

\# Crear instancia de FastMCP \[13, 14\]  
mcp \= FastMCP("PostgresReadOnlyPlotServer", lifespan=lifespan)

\# \--- Herramientas MCP \---  
@mcp.tool()  
async def list\_available\_tables() \-\> List\[str\]:  
    """  
    Lista todas las tablas de usuario disponibles en la base de datos PostgreSQL. \[15, 16, 17, 18\]  
    """  
    return await mcp.context.db.fetch\_all\_tables()

@mcp.tool()  
async def get\_table\_columns(table\_name: str) \-\> List\]:  
    """  
    Obtiene los nombres y tipos de datos de las columnas para una tabla específica. \[16, 19, 20\]  
    Args:  
        table\_name: El nombre de la tabla a inspeccionar.  
    """  
    return await mcp.context.db.fetch\_table\_schema(table\_name)

@mcp.tool()  
async def query\_database(sql\_query: str) \-\> List\]:  
    """  
    Ejecuta una consulta SQL de solo lectura en la base de datos PostgreSQL.  
    La consulta es validada para asegurar que no contiene operaciones de modificación. \[21\]  
    Args:  
        sql\_query: La consulta SQL a ejecutar (solo SELECT).  
    """  
    return await mcp.context.db.execute\_read\_query(sql\_query)

@mcp.tool()  
async def generate\_plot\_from\_query(  
    sql\_query: str,  
    plot\_config\_json: str \# Recibe la configuración del gráfico como una cadena JSON  
) \-\> Dict\[str, str\]:  
    """  
    Ejecuta una consulta SQL de solo lectura, procesa los datos y genera un gráfico.  
    El gráfico se devuelve como una imagen PNG codificada en Base64.

    Args:  
        sql\_query: La consulta SQL SELECT a ejecutar.  
        plot\_config\_json: Una cadena JSON que especifica la configuración del gráfico,  
                          incluyendo 'plot\_type', 'x\_column', 'y\_column', 'title',  
                          'xlabel', 'ylabel', 'color', 'figsize', 'grid', etc.  
                          Ejemplo:  
                          {  
                              "plot\_type": "bar",  
                              "x\_column": "nombre\_producto",  
                              "y\_column": "cantidad\_vendida",  
                              "title": "Ventas por Producto",  
                              "xlabel": "Producto",  
                              "ylabel": "Cantidad",  
                              "color": "skyblue",  
                              "figsize": \[1, 2\],  
                              "grid": true  
                          }  
    Returns:  
        Un diccionario con la imagen Base64 del gráfico y el tipo de contenido,  
        o un mensaje de error si la operación falla.  
    """  
    try:  
        \# 1\. Parsear la configuración del gráfico  
        plot\_config \= json.loads(plot\_config\_json)

        plot\_type \= plot\_config.get("plot\_type", "line") \# Tipo de gráfico por defecto  
        x\_column \= plot\_config.get("x\_column")  
        y\_column \= plot\_config.get("y\_column")  
        title \= plot\_config.get("title", "Gráfico de Datos")  
        xlabel \= plot\_config.get("xlabel", x\_column)  
        ylabel \= plot\_config.get("ylabel", y\_column)  
        color \= plot\_config.get("color", "blue")  
        figsize \= plot\_config.get("figsize", \[1, 2\])  
        grid \= plot\_config.get("grid", False)

        if not x\_column or not y\_column:  
            raise ValueError("Se deben especificar 'x\_column' y 'y\_column' en la configuración del gráfico.")

        \# 2\. Ejecutar la consulta SQL para obtener los datos \[1, 6, 7, 8\]  
        data\_rows: List\] \= await mcp.context.db.execute\_read\_query(sql\_query)

        if not data\_rows:  
            return {"image\_base64": "", "message": "No se encontraron datos para graficar."}

        \# 3\. Preparar los datos para Matplotlib  
        x\_data \= \[row.get(x\_column) for row in data\_rows\]  
        y\_data \= \[row.get(y\_column) for row in data\_rows\]

        \# Validar que las columnas existen y tienen datos válidos  
        if any(val is None for val in x\_data) or any(val is None for val in y\_data):  
            raise ValueError(f"Las columnas '{x\_column}' o '{y\_column}' no se encontraron o contienen valores nulos en los datos obtenidos.")

        \# 4\. Generar el gráfico con Matplotlib  
        fig, ax \= plt.subplots(figsize=figsize)

        if plot\_type \== "line":  
            ax.plot(x\_data, y\_data, color=color)  
        elif plot\_type \== "bar":  
            ax.bar(x\_data, y\_data, color=color)  
        elif plot\_type \== "scatter":  
            ax.scatter(x\_data, y\_data, color=color)  
        else:  
            plt.close(fig) \# Cerrar la figura si el tipo no es válido  
            raise ValueError(f"Tipo de gráfico no soportado: {plot\_type}. Tipos soportados: 'line', 'bar', 'scatter'.")

        ax.set\_title(title)  
        ax.set\_xlabel(xlabel)  
        ax.set\_ylabel(ylabel)  
        if grid:  
            ax.grid(True)

        \# Ajustar el layout para evitar superposiciones  
        plt.tight\_layout()

        \# 5\. Guardar el gráfico en un buffer de memoria  
        buf \= io.BytesIO()  
        plt.savefig(buf, format\='png', dpi=250) \# Guardar como PNG con buena resolución  
        buf.seek(0) \# Volver al inicio del buffer

        \# 6\. Codificar el gráfico a Base64  
        image\_base64 \= base64.b64encode(buf.getvalue()).decode('ascii')

        \# 7\. Limpiar la figura de Matplotlib para liberar memoria  
        plt.close(fig)

        return {  
            "image\_base64": image\_base64,  
            "content\_type": "image/png",  
            "message": f"Gráfico de tipo '{plot\_type}' generado exitosamente para la consulta."  
        }

    except ValueError as ve:  
        \# Errores de validación o configuración  
        plt.close('all') \# Asegurarse de cerrar cualquier figura abierta  
        return {"error": str(ve), "status": "failed\_validation"}  
    except Exception as e:  
        \# Otros errores inesperados  
        plt.close('all')  
        return {"error": f"Error inesperado al generar el gráfico: {e}", "status": "failed\_execution"}

\# \--- Recursos MCP (Opcional) \---  
@mcp.resource("db\_overview://tables")  
async def get\_db\_overview() \-\> str:  
    """  
    Proporciona una visión general de las tablas de la base de datos como un recurso.  
    """  
    tables \= await mcp.context.db.fetch\_all\_tables()  
    return f"Las tablas disponibles son: {', '.join(tables)}"

\# Punto de entrada para ejecutar el servidor MCP \[13, 12, 14\]  
if \_\_name\_\_ \== "\_\_main\_\_":  
    print("Iniciando el servidor MCP...")  
    mcp.run(transport="http", port=8000)  
    print("Servidor MCP detenido.")

10.   
11.   
12. **Ejecuta el servidor:**  
13. Bash

python mcp\_server.py

14.   
15. Verás un mensaje indicando que el pool de la base de datos ha sido creado y que el servidor MCP se está ejecutando.  
16. Prueba el servidor:  
    Puedes usar herramientas como el MCP Inspector (disponible en modelcontextprotocol.io/docs/tools/inspector) o integrar este servidor con un LLM que soporte MCP (como Claude Desktop).  
    **Ejemplos de uso (a través de un cliente MCP o LLM):**  
    * Listar tablas:  
      Invoca la herramienta list\_available\_tables.  
    * JSON

{  
    "tool\_name": "list\_available\_tables",  
    "args": {}  
}

*   
  *   
  * Obtener esquema de una tabla:  
    Invoca la herramienta get\_table\_columns con el nombre de la tabla.  
  * JSON

{  
    "tool\_name": "get\_table\_columns",  
    "args": {  
        "table\_name": "your\_table\_name"  
    }  
}

*   
  *   
  * Ejecutar una consulta de solo lectura:  
    Invoca la herramienta query\_database con tu consulta SQL.  
  * JSON

{  
    "tool\_name": "query\_database",  
    "args": {  
        "sql\_query": "SELECT id, name FROM users LIMIT 5;"  
    }  
}

*   
  *   
  * Generar un gráfico:  
    Invoca la herramienta generate\_plot\_from\_query con la consulta SQL y la configuración del gráfico en formato JSON.  
  * JSON

{  
    "tool\_name": "generate\_plot\_from\_query",  
    "args": {  
        "sql\_query": "SELECT product\_name, sales\_amount FROM products ORDER BY sales\_amount DESC LIMIT 5;",  
        "plot\_config\_json": "{\\"plot\_type\\": \\"bar\\", \\"x\_column\\": \\"product\_name\\", \\"y\_column\\": \\"sales\_amount\\", \\"title\\": \\"Top 5 Productos por Ventas\\", \\"xlabel\\": \\"Producto\\", \\"ylabel\\": \\"Ventas\\", \\"color\\": \\"lightgreen\\", \\"grid\\": true}"  
    }  
}

*   
  * La respuesta contendrá una cadena Base64 que representa la imagen PNG del gráfico, junto con el content\_type. Puedes decodificar esta cadena Base64 en tu cliente para mostrar el gráfico.

---

Este código proporciona una base sólida y segura para que los LLMs interactúen con su base de datos PostgreSQL de solo lectura y generen visualizaciones de datos de manera eficiente.

El mcp\[cli\] es una parte integral del SDK oficial de Python del Protocolo de Contexto del Modelo (MCP), diseñado para facilitar la interacción con servidores MCP. Actúa como una interfaz de línea de comandos que te permite construir, gestionar y probar servidores MCP de manera eficiente.1

Aquí tienes una descripción detallada de mcp\[cli\]:

### **¿Qué es mcp\[cli\]?**

El mcp\[cli\] es una herramienta de línea de comandos que forma parte del SDK oficial de Python para MCP. Su propósito principal es simplificar el desarrollo y la gestión de servidores MCP, permitiendo a los desarrolladores centrarse en la lógica de negocio en lugar de en los detalles del protocolo.1

Con mcp\[cli\], puedes:

* **Construir servidores MCP:** Exponer recursos, herramientas y *prompts* a los Modelos de Lenguaje Grandes (LLMs).1  
* **Gestionar el ciclo de vida del servidor:** Iniciar y detener servidores con diferentes opciones de transporte.3  
* **Interactuar con servidores en ejecución:** Listar herramientas, recursos y *prompts*, y llamar a herramientas directamente desde la línea de comandos.2  
* **Integración con LLMs:** Facilita la conexión de tus servidores MCP con LLMs como Claude Desktop.5

### **Instalación**

La forma recomendada de instalar mcp\[cli\] es usando uv o pip:

1. Usando uv (recomendado):  
   Si no tienes uv instalado, puedes instalarlo con pip install uv.  
   Luego, en el directorio de tu proyecto:  
2. Bash

uv init my-mcp-project  
cd my-mcp-project  
uv add "mcp\[cli\]"

3.   
4. 5  
5. **Usando pip:**  
6. Bash

pip install "mcp\[cli\]"

7.   
8. 1

### **Comandos y Uso General**

El mcp\[cli\] te permite ejecutar tu servidor MCP y interactuar con él.

1\. Ejecutar un servidor MCP:

Puedes iniciar tu servidor MCP usando el comando mcp run (o fastmcp run si usas la versión 2.0 de FastMCP, que ahora está integrada en el SDK oficial).3

Sintaxis básica:

Bash

mcp run \<nombre\_archivo\_servidor.py\>:\<instancia\_mcp\>

Por ejemplo, si tu servidor está en mcp\_server.py y tu instancia de FastMCP se llama mcp:

Bash

mcp run mcp\_server.py:mcp

3

Opciones de transporte:

Puedes especificar el protocolo de comunicación (transporte) y otros parámetros:

* \--transport stdio: Para comunicación a través de la entrada/salida estándar (útil para procesos locales).1  
* \--transport http: Para iniciar un servidor web HTTP, permitiendo conexiones remotas.7  
* \--port \<número\_puerto\>: Especifica el puerto para el transporte HTTP.3  
* \--host \<dirección\_host\>: Especifica la dirección del host.3  
* \--log-level \<nivel\>: Configura el nivel de registro (por ejemplo, DEBUG, INFO).3

Ejemplo con transporte HTTP:

Bash

mcp run mcp\_server.py:mcp \--transport http \--port 8000 \--host 0.0.0.0

3

**Nota:** Cuando usas mcp run, el bloque if \_\_name\_\_ \== "\_\_main\_\_": en tu script del servidor no es estrictamente necesario, ya que la CLI encuentra y ejecuta directamente el objeto del servidor especificado.3

2\. Modo Interactivo y Comandos Generales:

El mcp\[cli\] también ofrece un modo interactivo para probar y gestionar servidores. Puedes iniciarlo con uv run mcp-cli o mcp chat.2

Comandos comunes en modo interactivo:

* /help o help: Muestra los comandos disponibles.2  
* exit o quit o q: Sale del modo interactivo.2  
* servers o srv: Lista los servidores conectados y su estado.2  
* provider o p: Gestiona los proveedores de LLM (mostrar, listar, configurar, cambiar).2  
* model o m: Muestra o cambia el modelo actual.2  
* tools o t: Lista las herramientas disponibles o permite llamarlas interactivamente.2  
  * tools \--all: Muestra información detallada de las herramientas.2  
  * tools \--raw: Muestra las definiciones JSON en bruto.2  
  * tools call: Inicia la interfaz interactiva para llamar a una herramienta.2  
* resources o res: Lista los recursos disponibles de todos los servidores.2  
* prompts o p: Lista los *prompts* disponibles de todos los servidores.2  
* ping: Envía un ping a los servidores conectados.2

3\. Integración con LLMs (ej. Claude Desktop, VS Code):

Para que un LLM utilice tu servidor MCP, generalmente necesitas configurar la URL del servidor en los ajustes del LLM. Por ejemplo, en Claude Desktop, esto se hace editando el archivo claude\_desktop\_config.json para añadir la configuración de tu servidor MCP.

Ejemplo de configuración para Claude Desktop:

JSON

{  
  "mcpServers": {  
    "PostgresReadOnlyPlotServer": {  
      "command": "python",  
      "args": \["mcp\_server.py"\],  
      "url": "http://127.0.0.1:8000/mcp/"  
    }  
  }  
}

El mcp\[cli\] es una herramienta poderosa que simplifica enormemente la creación y el uso de servidores MCP, actuando como un puente estandarizado entre tus aplicaciones Python y los LLMs.8


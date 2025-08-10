

<!--
Autoría: Luis Agreda
Licencia: GNU General Public License v2.0 (GPL-2.0)

Este documento se distribuye bajo los términos de la GPL-2.0. Puede
redistribuirlo y/o modificarlo bajo los términos de dicha licencia.
Se proporciona “TAL CUAL”, sin garantía alguna. Véase la licencia para detalles.
-->

# **Análisis de Viabilidad y Documentación Integral de un Servidor MCP de PostgreSQL de Solo Lectura para Agentes de IA**

## **Resumen Ejecutivo**

Este informe detalla la construcción de un servidor del Protocolo de Contexto del Modelo (MCP) utilizando el SDK oficial de Python, diseñado para permitir que los Modelos de Lenguaje Grandes (LLMs) accedan de forma segura y dinámica a bases de datos PostgreSQL de solo lectura.1 La solución se fundamenta en un enfoque de seguridad multicapa, que abarca la configuración de usuarios de base de datos con privilegios mínimos, la implementación de consultas parametrizadas para prevenir la inyección SQL, y una validación programática rigurosa de las consultas SQL para garantizar que solo se realicen operaciones de lectura.1 El resultado es un sistema robusto, flexible y escalable, que capacita a los agentes de IA para interactuar con datos de PostgreSQL de manera funcional y segura, obteniendo información dinámica de todas las tablas sin la capacidad de alterarlas.1

Se concluye que la implementación de este servidor MCP es altamente viable. Proporciona un método seguro y estandarizado para que los LLMs superen limitaciones inherentes, como las "alucinaciones" y el conocimiento obsoleto, al facilitar el acceso a datos fácticos y en tiempo real.1 La selección estratégica de tecnologías y bibliotecas clave, incluyendo PostgreSQL como sistema de gestión de bases de datos, el SDK de Python de MCP (con

FastMCP como su componente central), el controlador asíncrono asyncpg para la conectividad de alto rendimiento, y la biblioteca SQLGlot para la validación proactiva de consultas, establece una base sólida para el desarrollo de aplicaciones de IA más inteligentes y confiables.

## **1\. Introducción al Protocolo de Contexto del Modelo (MCP) y su Relevancia en la IA**

### **1.1 El Papel de MCP en la Integración de LLMs con Sistemas Externos**

El Protocolo de Contexto del Modelo (MCP) se perfila como un estándar abierto fundamental, concebido para exponer datos y herramientas a los Modelos de Lenguaje Grandes (LLMs) de una manera estandarizada y eficiente.1 Esta iniciativa representa una transformación significativa en la interacción de los LLMs, elevándolos de simples generadores de texto aislados a agentes interactivos e integrados, capaces de acceder y manipular información del mundo real.1

La capacidad de los LLMs para interactuar dinámicamente con servicios y datos externos es crucial para el desarrollo de sistemas de IA verdaderamente inteligentes y funcionales.1 La descripción de MCP como un "puerto USB-C para aplicaciones de IA" 1 ilustra de manera contundente su propósito: estandarizar la conectividad entre los modelos de IA y una amplia gama de fuentes de datos y herramientas. Esta estandarización es vital para la interoperabilidad, permitiendo una integración fluida entre las aplicaciones LLM y los sistemas externos.1

Al proporcionar acceso a "datos estructurados y funcionalidad" y permitir que los LLMs "obtengan datos en tiempo real" 1, MCP aborda directamente limitaciones comunes de los LLMs, como las "alucinaciones" (al proporcionar datos fácticos y externos) y el conocimiento obsoleto (al permitir el acceso a fuentes de datos en vivo).1 Esta funcionalidad eleva el papel de los LLMs más allá de las interfaces conversacionales, convirtiéndolos en herramientas poderosas impulsadas por datos. Los servidores MCP, al actuar como un puente especializado, pueden empoderar a los LLMs para leer archivos y bases de datos, ejecutar comandos, acceder a APIs e interactuar con herramientas locales, entre otras capacidades.1

El énfasis en un "protocolo abierto" y una "forma estandarizada" 1 subraya un movimiento estratégico hacia un ecosistema de IA interoperable. De manera análoga a cómo el USB-C fomentó una amplia gama de dispositivos compatibles, MCP busca reducir la dependencia de proveedores específicos y acelerar el desarrollo de diversas aplicaciones de IA al garantizar que diferentes LLMs y sistemas externos puedan comunicarse sin problemas.1 Esta flexibilidad y apertura son habilitadores críticos para la adopción generalizada y la innovación en el campo de la inteligencia artificial.

La implementación de MCP no es meramente un protocolo de comunicación; representa una estrategia fundamental para la mitigación de riesgos y la mejora de la calidad en las aplicaciones de LLMs. Los LLMs son conocidos por su propensión a generar información incorrecta, un fenómeno denominado "alucinaciones", y por operar con un conocimiento que rápidamente puede volverse obsoleto debido a la naturaleza estática de sus datos de entrenamiento.1 Al permitir que los LLMs accedan a datos fácticos y en tiempo real directamente desde fuentes externas, como bases de datos, a través de un protocolo estandarizado, el sistema ya no depende únicamente del conocimiento interno pre-entrenado del LLM. Esto significa que cuando un LLM necesita responder a una pregunta específica, puede consultar una fuente de verdad externa, lo que reduce significativamente la probabilidad de inventar una respuesta o de basarse en información incorrecta. De esta manera, las alucinaciones se minimizan porque existe un mecanismo para obtener datos verificables. Además, el acceso a "fuentes de datos en vivo" permite que el LLM obtenga la información más reciente, superando la limitación de su fecha de corte de entrenamiento, lo cual es vital para aplicaciones que requieren información dinámica, como precios de acciones o inventarios. En esencia, el LLM evoluciona de un "generador de texto aislado" a un "agente interactivo e integrado" 1, transformándose en una herramienta más potente y confiable, capaz de tomar decisiones o proporcionar respuestas basadas en el estado actual del mundo, no solo en una instantánea de datos de entrenamiento.

### **1.2 Conceptos Centrales del SDK de Python de MCP: FastMCP, Recursos, Herramientas y Prompts**

El SDK oficial de Python para MCP implementa la especificación completa del protocolo, lo que facilita la construcción tanto de servidores que exponen recursos, prompts y herramientas, como de clientes que los consumen.1 Este SDK abstrae las complejidades del protocolo, permitiendo a los desarrolladores centrarse en la lógica de negocio.1

Los componentes clave del SDK incluyen:

* **types (Modelos de Datos):** Clases Pydantic que definen todos los tipos de mensajes JSON-RPC y datos MCP, como solicitudes de inicialización, listado y llamada de herramientas, así como capacidades de cliente y servidor.1  
* **client (API de Cliente):** Clases de alto nivel, como ClientSession, que permiten conectar a servidores MCP y realizar operaciones asíncronas como initialize(), list\_tools(), call\_tool(), y list\_resources().1  
* **mcp.server.fastmcp:** Esta es la API de servidor ergonómica, central para el SDK. La clase FastMCP permite crear un servidor decorando funciones Python. Por ejemplo, una función Python puede convertirse en una herramienta MCP simplemente añadiendo el decorador @mcp.tool().1  
* **@mcp.tool():** Transforma funciones Python regulares en acciones que un LLM puede ejecutar. Estas herramientas son análogas a las solicitudes POST en una API REST, capaces de realizar cálculos, interactuar con bases de datos o llamar a APIs externas. Para el propósito de este informe, aunque las herramientas pueden realizar modificaciones, se implementarán de manera que solo ejecuten operaciones de lectura y validen estrictamente esta restricción.1  
* **@mcp.resource():** Expone fuentes de datos de solo lectura. Funcionan como solicitudes GET de una API REST, proporcionando datos estructurados sin realizar cómputos. Un recurso podría, por ejemplo, exponer perfiles de usuario, historial de precios de acciones o configuraciones de aplicaciones.1  
* **@mcp.prompt():** Define plantillas de instrucción reutilizables que ayudan al LLM a realizar interacciones estructuradas y a responder de manera consistente a tipos específicos de solicitudes.1

El SDK soporta varios mecanismos de transporte. mcp.run(transport="http") inicia un servidor web, permitiendo que cualquier cliente en la red se conecte a través de una URL. Alternativamente, mcp.server.stdio.stdio\_server() (o su alias mcp.stdio\_server) transporta un servidor MCP a través de la entrada/salida estándar, útil para procesos locales.1 La comunicación entre el cliente y el servidor MCP se inicia con un

InitializeRequest que lleva la versión del protocolo y las capacidades del cliente. El servidor responde con un InitializeResult que contiene la versión negociada del protocolo y sus propias capacidades (ClientCapabilities y ServerCapabilities), describiendo las características soportadas, como herramientas, recursos o prompts. Este proceso de negociación asegura que ambas partes comprendan y puedan utilizar las funcionalidades disponibles.1

La arquitectura basada en decoradores, como @mcp.tool() y @mcp.resource(), y la abstracción del protocolo dentro del SDK de Python son elementos fundamentales para la agilidad en el desarrollo de aplicaciones de IA. Al permitir que los desarrolladores conviertan funciones Python estándar en capacidades accesibles para LLMs con una mínima cantidad de código repetitivo, el SDK reduce significativamente la curva de aprendizaje y acelera tanto la prototipación como el despliegue de agentes de IA. La facilidad con la que una función normal puede convertirse en una "herramienta" para el LLM, sin la necesidad de escribir interfaces complejas o código de protocolo, permite a los desarrolladores concentrarse en la lógica de negocio, como la interacción con PostgreSQL, en lugar de en los detalles de la comunicación con el LLM. Esta menor barrera de entrada fomenta una mayor adopción del protocolo MCP y su SDK, lo que a su vez impulsa la innovación en el ecosistema de aplicaciones de IA. Además, la disponibilidad de múltiples transportes, como HTTP y stdio, influye directamente en las estrategias de despliegue y escalabilidad. El transporte HTTP permite que el servidor MCP funcione como un microservicio independiente, accesible a través de la red, lo que facilita la escalabilidad horizontal y la integración con LLMs remotos o basados en la nube. Por otro lado, el transporte stdio es ideal para escenarios donde el LLM y el servidor MCP se ejecutan en el mismo proceso o máquina, como en el caso de Claude Desktop.1 Esto puede reducir la latencia de comunicación y simplificar la gestión de la red, aunque limita la escalabilidad a nivel de proceso. La capacidad de elegir el transporte más adecuado permite a los arquitectos de sistemas diseñar soluciones que se adapten de manera óptima a sus requisitos específicos de rendimiento, seguridad y topología de red.

### **1.3 Comparativa de Métodos de Conexión LLM-Base de Datos: Agentes, Cadenas y RAG**

La integración de sistemas LLM con bases de datos estructuradas, como SQL, presenta diferencias cualitativas respecto a la interacción con datos de texto no estructurados. Mientras que en este último caso es común generar texto que puede ser buscado en una base de datos vectorial, el enfoque para datos estructurados a menudo implica que el LLM escriba y ejecute consultas en un Lenguaje de Dominio Específico (DSL) como SQL.6

Existen varios métodos principales para lograr esta conexión:

* **Cadenas (Chains):** Estos sistemas siguen una secuencia predefinida de pasos para manejar la pregunta de un usuario. El proceso generalmente implica convertir la pregunta del usuario en una consulta SQL, ejecutar esa consulta y luego utilizar los resultados para formular una respuesta en lenguaje natural. Las cadenas son predecibles y relativamente fáciles de depurar, ya que su comportamiento sigue un flujo fijo. Sin embargo, su principal desventaja es la falta de flexibilidad; no pueden realizar múltiples consultas a la base de datos si es necesario para responder a una pregunta compleja, ni pueden recuperarse de errores en la consulta generada por sí mismas.6  
* **Agentes (Agents):** Los agentes aprovechan las capacidades de razonamiento de los LLMs para tomar decisiones dinámicas durante la ejecución. A diferencia de una secuencia fija, los agentes pueden utilizar un conjunto de herramientas o APIs, como "Listar Tablas", "Obtener Esquema de Tabla" y "Ejecutar Consulta SQL".7 El LLM es impulsado a planificar una serie de pasos para responder a una pregunta y puede decidir cuándo y cuántas veces utilizar estas herramientas. Esto los hace más flexibles y potentes, permitiéndoles consultar la base de datos varias veces si es necesario y auto-corregirse ante errores de consulta, por ejemplo, capturando un error y regenerando una consulta corregida. Además, los agentes pueden responder preguntas sobre el esquema de la base de datos, no solo sobre su contenido.6  
* **Generación Aumentada por Recuperación (RAG) para Esquemas:** Este patrón está diseñado para manejar bases de datos con cientos o miles de tablas y columnas. Implica incrustar descripciones de tablas y columnas en un índice vectorial. Cuando un usuario formula una pregunta, el sistema busca en este índice la información de esquema más relevante, basándose en la similitud semántica con la pregunta. Esto recupera un subconjunto más pequeño del esquema, que luego se proporciona al LLM para generar la consulta SQL. Este enfoque reduce las "alucinaciones" al fundamentar el modelo con información de esquema real y escala eficazmente para esquemas grandes. No obstante, introduce complejidad al requerir el mantenimiento de un índice de incrustaciones y conlleva el riesgo de errores de recuperación, donde la búsqueda podría omitir una tabla crucial, lo que llevaría a una respuesta incompleta o incorrecta.7

Además de estos, existen otros patrones como el **Simple Prompting (One-Shot o Few-Shot)**, que es el método más directo donde el LLM recibe la pregunta y el esquema, y devuelve una consulta SQL, siendo simple de implementar pero sin escalar bien con esquemas grandes ni recuperarse de errores. El **Self-Correcting Iterative Querying** implica que el LLM refina continuamente su consulta SQL, retroalimentándose con mensajes de error para corregirla, lo que mejora la fiabilidad pero puede ser costoso debido a múltiples llamadas al LLM. Finalmente, el **Hybrid NLUs and Heuristics** combina el procesamiento del lenguaje natural (NLU) clásico con LLMs para clasificar la intención del usuario y extraer entidades, mapeándolas a tablas específicas para la generación de SQL, lo que resulta más predecible pero requiere un mapeo de esquemas inicial.7

Un riesgo de seguridad significativo en todos estos métodos es la ejecución de consultas SQL generadas por el modelo. Si no se gestiona adecuadamente, esto puede llevar a la inyección SQL, comprometiendo la confidencialidad, integridad y disponibilidad de los datos.6

El servidor MCP de solo lectura, al exponer funcionalidades de base de datos como "herramientas" para un LLM, se alinea directamente con el patrón de "Agentes LLM con Herramientas".7 Esta elección arquitectónica no es arbitraria; se basa en la comprensión de que los agentes ofrecen una capacidad de razonamiento de múltiples pasos y una adaptabilidad que las "cadenas" no pueden proporcionar.6 La ventaja principal de un agente es su flexibilidad para manejar preguntas complejas que requieren múltiples interacciones con la base de datos o la auto-corrección de errores, lo que lo hace superior a enfoques más simples.

Sin embargo, la generación y ejecución de SQL por un LLM conlleva un riesgo inherente de inyección SQL.6 La solución propuesta aborda este desafío de manera proactiva mediante una seguridad multicapa, que incluye la configuración de un usuario de solo lectura en la base de datos, el uso de consultas parametrizadas, y, de manera crucial, la validación programática con

SQLGlot para prevenir cualquier operación de manipulación o definición de datos (DML/DDL).1 Al implementar estas rigurosas medidas de seguridad, la solución transforma el riesgo de la generación de SQL por LLMs en una funcionalidad controlada. El LLM obtiene la flexibilidad de un agente para generar SQL, pero dentro de un entorno de solo lectura estrictamente definido. Esta combinación de flexibilidad de agente y seguridad estricta es lo que hace que la solución sea altamente viable para aplicaciones empresariales que necesitan aprovechar los LLMs para la inteligencia de datos sin comprometer la seguridad de la información.

## **2\. Arquitectura y Componentes Tecnológicos del Servidor MCP de Solo Lectura**

### **2.1 Visión General de la Arquitectura del Servidor**

La arquitectura propuesta para el servidor MCP de PostgreSQL de solo lectura se concibe como una capa intermedia inteligente y segura entre los Modelos de Lenguaje Grandes (LLMs) y la base de datos relacional. No se trata de una conexión directa LLM-Base de Datos, sino de un patrón de "gateway" o "proxy" que impone políticas de seguridad y abstracciones, lo cual es fundamental para la gobernanza de datos y la auditoría en entornos empresariales. Todas las interacciones de los LLMs con la base de datos pasan por este punto de control centralizado y validado.

El flujo de datos en esta arquitectura se desarrolla de la siguiente manera:

1. El Agente de IA (LLM), actuando como cliente MCP, formula una solicitud de información en lenguaje natural.  
2. El cliente MCP del LLM envía un InitializeRequest para establecer la comunicación y, posteriormente, invoca una "herramienta" o solicita un "recurso" al servidor MCP.  
3. El servidor MCP, construido con Python y FastMCP, recibe la solicitud. Si la solicitud corresponde a una herramienta que implica una consulta SQL, la consulta generada por el LLM es interceptada por una capa de validación.  
4. Esta capa de validación, que utiliza la biblioteca SQLGlot, analiza la consulta SQL para asegurar que es estrictamente de solo lectura y que no contiene operaciones de manipulación de datos (DML) ni de definición de datos (DDL).  
5. Si la validación es exitosa y la consulta cumple con la política de solo lectura, se procede a su ejecución en la base de datos PostgreSQL, utilizando una conexión configurada específicamente para este propósito y con privilegios de solo lectura.  
6. Los resultados se recuperan de PostgreSQL y se devuelven al servidor MCP.  
7. Finalmente, el servidor MCP formatea los resultados de manera adecuada y los envía de vuelta al LLM.

La implementación de un servidor MCP como un punto de control centralizado para las interacciones entre LLMs y bases de datos es crucial para la gobernanza y la auditoría de datos en entornos empresariales. Al no permitir una conexión directa entre el LLM y la base de datos, se establece una capa intermedia que puede aplicar políticas de acceso de manera consistente. Esto facilita enormemente el registro, monitoreo y auditoría de todas las consultas generadas por el LLM, lo cual es vital para el cumplimiento normativo y la seguridad de los datos. Por ejemplo, si un LLM intentara realizar una operación no permitida, el servidor MCP la detectaría, la registraría y la rechazaría, proporcionando un rastro de auditoría claro. Además, este enfoque permite que el LLM interactúe con un conjunto de herramientas y recursos de alto nivel, sin necesidad de conocer los detalles internos de la base de datos subyacente, como los tipos de datos exactos o los nombres de las tablas. El servidor MCP se encarga de manejar la complejidad de la traducción de consultas y de aplicar las medidas de seguridad necesarias, simplificando la interacción para el LLM y garantizando la integridad de los datos.

### **2.2 Tecnologías y Protocolos Fundamentales**

La construcción de este servidor MCP se basa en una combinación de tecnologías y protocolos que garantizan su funcionalidad, seguridad y rendimiento.

#### **2.2.1 Modelos de Lenguaje Grandes (LLMs)**

Los LLMs son los consumidores finales de la información proporcionada por el servidor MCP. Gracias a la integración con el protocolo MCP, estos modelos se transforman en "agentes interactivos e integrados" 1, capaces de ir más allá de la generación de texto para interactuar con sistemas externos. Un ejemplo de LLM que puede integrarse con este tipo de servidor es Claude Desktop.1

#### **2.2.2 PostgreSQL: Sistema de Gestión de Bases de Datos Relacionales**

PostgreSQL es el sistema de gestión de bases de datos relacionales objetivo para la interacción. Es reconocido por su robustez, su cumplimiento de estándares SQL y su extensibilidad.1 El puerto predeterminado para las conexiones a PostgreSQL es 5432\.1 Su capacidad para configurarse con usuarios de solo lectura lo convierte en una opción ideal para este tipo de solución.

#### **2.2.3 Protocolo de Contexto del Modelo (MCP) y JSON-RPC**

El Protocolo de Contexto del Modelo (MCP) es el estándar de comunicación que define cómo las aplicaciones proporcionan contexto a los LLMs de manera estandarizada.1 El SDK de Python de MCP implementa este protocolo utilizando mensajes JSON-RPC para la comunicación subyacente entre el cliente y el servidor.1 JSON-RPC es un protocolo de llamada a procedimiento remoto ligero, que facilita la comunicación estructurada y la invocación de funciones entre los componentes del sistema.

#### **2.2.4 Protocolos de Transporte: HTTP y E/S Estándar (stdio)**

El SDK de MCP ofrece flexibilidad en los mecanismos de transporte para la comunicación entre el cliente y el servidor:

* **HTTP:** Permite que el servidor MCP se ejecute como un servicio web, accesible a través de una URL. Este transporte es ideal para clientes remotos o para integrar el servidor MCP en arquitecturas de microservicios, facilitando el acceso desde diferentes máquinas en una red.1  
* **E/S Estándar (stdio):** Este transporte es útil para escenarios donde el servidor MCP se ejecuta como un proceso secundario de una aplicación cliente local, como un LLM que se ejecuta en el mismo entorno. La comunicación se realiza a través de la entrada y salida estándar del proceso.1

A continuación, se presenta una tabla que resume las tecnologías y protocolos clave empleados en la construcción de este servidor MCP:

**Tabla 2.1: Resumen de Tecnologías y Protocolos Clave**

| Tecnología/Protocolo | Tipo | Descripción Breve | Rol en la Solución | Características Clave/Notas |
| :---- | :---- | :---- | :---- | :---- |
| Modelos de Lenguaje Grandes (LLMs) | Consumidor de Datos/IA | Modelos de inteligencia artificial capaces de comprender y generar texto. | Agentes de IA que interactúan con el servidor MCP para obtener información estructurada. | Superan alucinaciones y conocimiento obsoleto mediante el acceso a datos en tiempo real vía MCP. |
| PostgreSQL | SGBD Relacional | Sistema de gestión de bases de datos relacionales de código abierto. | Almacena los datos a los que el LLM accede de forma segura y dinámica. | Base de datos robusta, configurable para acceso de solo lectura; puerto predeterminado 5432\. |
| Protocolo de Contexto del Modelo (MCP) | Protocolo de IA | Estándar abierto para exponer datos y herramientas a los LLMs. | Define la interfaz estandarizada para que los LLMs accedan a herramientas y recursos del servidor. | Abierto, estandariza la conectividad entre la IA y sistemas externos, como un "USB-C para IA". |
| JSON-RPC | Protocolo de Comunicación | Protocolo de llamada a procedimiento remoto ligero. | Mecanismo de comunicación subyacente utilizado por el SDK de Python de MCP. | Permite la comunicación estructurada y la invocación de funciones entre cliente y servidor MCP. |
| HTTP | Protocolo de Transporte | Protocolo para la transferencia de información en la World Wide Web. | Permite el acceso remoto al servidor MCP, ideal para microservicios y despliegues distribuidos. | Inicia un servidor web para que clientes remotos se conecten a través de una URL. |
| E/S Estándar (stdio) | Protocolo de Transporte | Mecanismo de comunicación a través de la entrada/salida estándar del proceso. | Permite la interacción con procesos LLM locales o cuando el servidor se ejecuta como un proceso secundario. | Útil para entornos de desarrollo o integraciones monolíticas de baja latencia. |

### **2.3 Bibliotecas Python Clave**

La selección de bibliotecas Python es fundamental para la implementación de este servidor MCP, priorizando la funcionalidad, seguridad, rendimiento y mantenibilidad en un entorno asíncrono.

#### **2.3.1 SDK Oficial de Python para MCP: mcp\[cli\] y FastMCP**

El SDK oficial de Python para MCP es el corazón de la implementación del servidor.

* **FastMCP:** Es la API de servidor ergonómica y central del SDK. Permite a los desarrolladores crear un servidor de manera intuitiva decorando funciones Python para convertirlas en herramientas o recursos que los LLMs pueden invocar.1  
* **mcp\[cli\]:** Es una herramienta de línea de comandos que forma parte integral del SDK oficial.1 Su propósito es simplificar el desarrollo y la gestión de servidores MCP, permitiendo a los desarrolladores construirlos, gestionarlos (iniciar y detener con diferentes opciones de transporte) e interactuar con ellos (listar herramientas, recursos y prompts, y llamarlos) de manera eficiente.1 Se instala fácilmente a través de  
  pip install "mcp\[cli\]".1

#### **2.3.2 Controladores de Base de Datos: Psycopg vs. Psycopg2**

La elección del controlador de base de datos es crucial para la interacción con PostgreSQL en Python.

* **Psycopg2:** Ha sido tradicionalmente el adaptador de base de datos PostgreSQL más popular para Python. Se destaca por su implementación completa de la especificación Python DB API 2.0, su seguridad de hilos (permitiendo que múltiples hilos compartan la misma conexión) y su eficiencia, ya que gran parte está implementada en C como un *wrapper* de libpq.1  
* **Psycopg (o psycopg3):** Es la evolución de psycopg2 y es donde se están desarrollando las nuevas características. Se recomienda encarecidamente para proyectos nuevos debido a su desarrollo activo y sus características mejoradas de gestión de recursos, como el uso de *context managers* para la gestión automática, lo que simplifica el código y reduce el riesgo de fugas.1

Aunque psycopg es la recomendación general por su modernidad, la implementación de ejemplo en este informe utiliza asyncpg, una alternativa asíncrona de alto rendimiento.1

asyncpg es una biblioteca de interfaz de base de datos diseñada específicamente para PostgreSQL y Python/asyncio.10 Es una implementación eficiente y limpia del protocolo binario del servidor PostgreSQL, lo que permite operaciones no bloqueantes, crucial para el rendimiento en aplicaciones concurrentes.10 Soporta las últimas características de PostgreSQL, sentencias preparadas y

*connection pooling*, y se integra profundamente con el *event loop* de Python asyncio.11

#### **2.3.3 Gestión Segura de Credenciales: python-dotenv**

Es fundamental evitar codificar las credenciales de la base de datos directamente en el código fuente. La biblioteca python-dotenv facilita la carga segura de variables de entorno desde un archivo .env en el entorno de ejecución.1 Esto es una práctica de seguridad crucial que previene la exposición de información sensible en repositorios de código o registros.1

#### **2.3.4 Validación de Consultas SQL: SQLGlot**

SQLGlot es una herramienta poderosa y fundamental para la validación programática de consultas SQL en un servidor MCP de solo lectura.1 Es un analizador sintáctico, transpilador y optimizador de SQL sin dependencias externas, capaz de analizar una amplia variedad de entradas SQL y detectar errores de sintaxis.1 Su capacidad para parsear consultas SQL en un Árbol de Sintaxis Abstracta (AST) es esencial para identificar sentencias de manipulación de datos (DML) como

INSERT, UPDATE y DELETE, asegurando que solo se realicen operaciones de lectura.1

#### **2.3.5 Generación de Gráficos: Matplotlib**

Matplotlib es una biblioteca de trazado de Python que se utiliza para crear visualizaciones estáticas, animadas e interactivas. En el contexto de este servidor MCP, permite la generación dinámica de gráficos a partir de los datos obtenidos de las consultas a la base de datos, enriqueciendo la capacidad de los LLMs para presentar información de manera visual (implícito en la funcionalidad de generate\_plot\_from\_query en 1).

La cuidadosa selección de estas bibliotecas Python refleja un diseño que prioriza no solo la funcionalidad, sino también la seguridad, el rendimiento y la mantenibilidad en un entorno asíncrono. Por ejemplo, la elección de asyncpg sobre psycopg2 se basa en la necesidad de manejar la concurrencia y la escalabilidad de un servidor que interactúa con LLMs. Un servidor MCP que atiende a LLMs puede enfrentar múltiples solicitudes concurrentes, y las operaciones de E/S de la base de datos son inherentemente lentas. Un controlador síncrono bloquearía el hilo de ejecución, limitando la concurrencia. asyncpg, al ser asíncrono y no bloqueante, permite que el servidor maneje muchas solicitudes simultáneamente con un solo hilo de evento, mejorando drásticamente el rendimiento y la escalabilidad. Además, su característica de *connection pooling* reduce la sobrecarga de establecer nuevas conexiones para cada consulta.11

La combinación de python-dotenv y SQLGlot demuestra una estrategia de seguridad en profundidad que va más allá de las configuraciones básicas de la base de datos. python-dotenv evita la exposición de credenciales sensibles en el código fuente, lo cual es un riesgo de seguridad fundamental. SQLGlot, por su parte, añade una capa de validación a nivel de aplicación que intercepta y analiza las consultas *antes* de que lleguen a la base de datos. Esta validación proactiva y semántica contra inyecciones SQL o intentos maliciosos/erróneos de modificación por parte del LLM es crucial. Estas elecciones de bibliotecas no son meras preferencias, sino decisiones de diseño deliberadas que abordan vulnerabilidades comunes y optimizan el rendimiento para un sistema de interacción LLM-base de datos.

## **3\. Viabilidad y Medidas de Seguridad del Servidor MCP para PostgreSQL**

### **3.1 Configuración Segura de la Conectividad con PostgreSQL**

Para asegurar que el servidor MCP interactúe con PostgreSQL de forma segura y exclusivamente de lectura, es fundamental configurar cuidadosamente la conexión y las credenciales de la base de datos, además de implementar mecanismos de validación de consultas.

#### **3.1.1 Elección del Controlador Python para PostgreSQL**

La elección del controlador de base de datos es un paso crítico. Tradicionalmente, psycopg2 ha sido el adaptador más popular para PostgreSQL en Python.1 Sin embargo,

psycopg3 (conocido simplemente como psycopg) es la evolución de psycopg2 y se recomienda encarecidamente para proyectos nuevos debido a su desarrollo activo y sus características mejoradas de gestión de recursos, como el uso de *context managers* para una gestión automática más limpia y robusta.1 La implementación de ejemplo en este informe utiliza

asyncpg, una biblioteca asíncrona de alto rendimiento diseñada específicamente para PostgreSQL y Python/asyncio, que se alinea perfectamente con las capacidades asíncronas del SDK de MCP.1

#### **3.1.2 Gestión de Credenciales y Cadenas de Conexión (Variables de Entorno)**

Establecer una conexión segura a la base de datos es primordial. La función connect() de los controladores de PostgreSQL en Python toma información de conexión como el nombre de la base de datos, usuario, contraseña, host y puerto como argumentos de palabra clave.1 El puerto predeterminado de PostgreSQL es 5432\.1

Es crucial evitar codificar las credenciales directamente en el código fuente. Se recomienda encarecidamente utilizar variables de entorno o archivos .env para almacenar información sensible como el host, el nombre de la base de datos, el usuario y la contraseña.1 Bibliotecas como

python-dotenv facilitan la carga segura de estas variables desde un archivo .env en el entorno de ejecución.1 Para entornos de nube, como Azure Database for PostgreSQL, se pueden emplear métodos de autenticación sin contraseña, como

DefaultAzureCredential, que se integra con las credenciales del desarrollador (por ejemplo, a través de Azure CLI) para obtener tokens de acceso, mejorando la postura de seguridad al eliminar la necesidad de contraseñas de base de datos directamente gestionadas por la aplicación.1

#### **3.1.3 Implementación de un Usuario de Base de Datos de Solo Lectura (Privilegios Mínimos y Roles)**

Para garantizar el cumplimiento estricto de la política de solo lectura, la creación de un usuario de base de datos con privilegios mínimos es una medida de seguridad fundamental.1 Este usuario solo tendrá permisos para leer datos, sin capacidad para modificarlos o alterar el esquema.1

Los pasos para crear un usuario de solo lectura en PostgreSQL son los siguientes 1:

1. **Crear el usuario:** CREATE USER username WITH PASSWORD 'your\_password';  
2. **Otorgar permiso de conexión a la base de datos:** GRANT CONNECT ON DATABASE database\_name TO username;  
3. **Otorgar permiso de uso en el esquema:** GRANT USAGE ON SCHEMA schema\_name TO username; (El esquema public es el predeterminado en PostgreSQL).  
4. **Otorgar permisos SELECT:**  
   * Para una tabla específica: GRANT SELECT ON table\_name TO username;  
   * Para todas las tablas existentes en un esquema: GRANT SELECT ON ALL TABLES IN SCHEMA schema\_name TO username;  
   * Para que las tablas futuras creadas en el esquema también sean accesibles para lectura automáticamente: ALTER DEFAULT PRIVILEGES IN SCHEMA schema\_name GRANT SELECT ON TABLES TO username;

Una práctica recomendada para gestionar permisos de manera escalable es crear roles de PostgreSQL y asignar permisos a esos roles, y luego otorgar el rol al usuario.1 Por ejemplo:

CREATE ROLE readaccess;, GRANT SELECT ON ALL TABLES IN SCHEMA public TO readaccess;, CREATE USER read\_user WITH PASSWORD 'read\_password';, GRANT readaccess TO read\_user;.1

Para entornos de producción con requisitos de aislamiento de recursos más estrictos, la implementación de réplicas de lectura de PostgreSQL puede ser una opción avanzada.1 Las réplicas de lectura son copias asíncronas de la base de datos principal, diseñadas específicamente para cargas de trabajo de lectura, lo que proporciona una capa adicional de seguridad y rendimiento.1

La implementación de un usuario de base de datos de solo lectura, junto con la gestión segura de credenciales mediante variables de entorno, establece la primera línea de defensa fundamental del sistema. Esta medida no solo previene modificaciones maliciosas o accidentales por parte del LLM, sino que también representa una práctica de seguridad estándar que minimiza el "radio de explosión" en caso de una brecha de seguridad en la aplicación. Al configurar un usuario con privilegios mínimos, es decir, únicamente con permisos SELECT, se aplica directamente el Principio de Menor Privilegio.1 Esto significa que, incluso si un atacante o un LLM que ha sido "jailbroken" lograra evadir otras capas de seguridad y enviar una consulta

INSERT o DELETE, la base de datos misma rechazaría la operación a nivel de permisos. Si la aplicación solo necesita leer datos, no hay justificación para que el usuario de la base de datos posea permisos de escritura, lo que reduce drásticamente el daño potencial de una inyección SQL o de un comportamiento inesperado del LLM. El "radio de explosión" de un incidente de seguridad se limita así a la posible fuga de datos, sin riesgo de corrupción o eliminación. Además, almacenar las credenciales en variables de entorno o archivos .env 1 es una práctica de seguridad estándar que evita que la información sensible quede expuesta en el código fuente, como en repositorios o registros, lo cual constituye una vulnerabilidad común. La sugerencia de utilizar roles de PostgreSQL para la gestión de permisos y réplicas de lectura para entornos de producción 1 va más allá de la seguridad a nivel de aplicación. Demuestra una comprensión de cómo escalar la seguridad y el rendimiento a nivel de infraestructura de base de datos, proporcionando aislamiento y balanceo de carga para operaciones de lectura intensivas, lo que contribuye a la robustez general del sistema.

### **3.2 Prevención de Inyección SQL y Modificación de Datos**

La prevención de la inyección SQL es de suma importancia, especialmente al exponer el acceso a la base de datos a un LLM. Una inyección SQL exitosa podría permitir a un atacante ejecutar comandos maliciosos, comprometiendo la confidencialidad, integridad y disponibilidad de los datos.1

#### **3.2.1 Consultas Parametrizadas como Defensa Principal**

La defensa principal y más efectiva contra la inyección SQL es el uso de sentencias preparadas con consultas parametrizadas.1 En Python con

psycopg o psycopg2 (y de manera similar con asyncpg), esto se logra utilizando marcadores de posición (por ejemplo, %s o ?) en la consulta SQL y pasando los valores como una tupla o diccionario separado a la función execute().1 El controlador de la base de datos se encarga automáticamente de escapar y sanear los valores, asegurando que cualquier entrada maliciosa sea tratada como un valor de datos y no como parte del código SQL.1

#### **3.2.2 Validación de Entrada por Lista Blanca y Principio de Menor Privilegio**

Aunque las consultas parametrizadas son la defensa principal, otras estrategias complementarias incluyen:

* **Validación de entrada por lista blanca (Allow-list Input Validation):** Para partes de las consultas SQL que no pueden usar variables de enlace (como nombres de tablas o columnas), la validación estricta de la entrada es crucial.1 Esto implica permitir solo un conjunto predefinido y seguro de valores.  
* **Principio de Menor Privilegio:** Asegurar que el usuario de la base de datos utilizado por la aplicación tenga solo los permisos mínimos necesarios para realizar sus tareas (en este caso, solo lectura).1 Esto limita el daño potencial incluso si otras defensas fallan.

#### **3.2.3 Validación Programática de Consultas SQL con SQLGlot (Análisis AST y Detección DML)**

Además de las medidas anteriores, la implementación de una capa de validación programática de consultas SQL es una defensa robusta para un servidor MCP de solo lectura.1 La biblioteca Python

SQLGlot es una herramienta poderosa para este propósito.1

SQLGlot es un analizador sintáctico, transpilador y optimizador de SQL sin dependencias externas, capaz de analizar una amplia variedad de entradas SQL y detectar errores de sintaxis.1

Para asegurar que las consultas sean estrictamente de solo lectura, SQLGlot puede utilizarse para:

1. **Parsear la consulta SQL:** SQLGlot puede convertir una cadena SQL en un Árbol de Sintaxis Abstracta (AST).1  
2. **Identificar sentencias DML/DDL:** El AST puede ser inspeccionado para detectar la presencia de nodos que representen operaciones de manipulación de datos (DML) como INSERT, UPDATE, DELETE, o de definición de datos (DDL) como CREATE, DROP, ALTER.1  
3. **Rechazo automático:** Si SQLGlot detecta cualquiera de estas operaciones, la consulta puede ser rechazada automáticamente antes de que llegue a la base de datos, proporcionando una garantía programática de que no se realizarán modificaciones.1  
4. **Extraer metadatos de la consulta:** SQLGlot también puede extraer nombres de tablas y columnas de una consulta 1, lo cual es útil para validar que la consulta se refiere a tablas y columnas existentes y permitidas.

Esta validación en el lado de la aplicación, antes de la ejecución en la base de datos, añade una capa de seguridad crítica que complementa los permisos de usuario de la base de datos, asegurando que el LLM no pueda generar ni ejecutar consultas que alteren los datos.1

La validación programática con SQLGlot es la piedra angular de la seguridad de este servidor MCP, elevando la defensa contra la inyección SQL y la manipulación de datos a un nivel proactivo y semántico. Mientras que las consultas parametrizadas protegen contra la inyección de *valores* (por ejemplo, un usuario que intenta insertar ' OR '1'='1 en un campo de texto para alterar la lógica de una consulta), SQLGlot protege contra la inyección de *operaciones* (por ejemplo, un LLM que genera una consulta con DROP TABLE users; o UPDATE products SET price \= 0;). Esta distinción es vital, especialmente cuando la fuente de la consulta es un LLM, que puede generar sintaxis SQL inesperada o incluso maliciosa. Al construir un Árbol de Sintaxis Abstracta (AST) de la consulta 1,

SQLGlot no solo verifica la sintaxis, sino que permite inspeccionar los *tipos de operaciones* que la consulta intenta realizar.1 Al recorrer el AST y buscar nodos que correspondan a

INSERT, UPDATE, DELETE, CREATE, DROP o ALTER 1, el servidor MCP puede rechazar la consulta

*antes de que sea enviada a la base de datos*. Esto representa una defensa proactiva y semántica, ya que el sistema comprende el significado de la operación SQL y la bloquea si no cumple con la política de solo lectura. Esta capa de SQLGlot es lo que permite al LLM tener la libertad de generar una amplia gama de consultas SELECT complejas sin la preocupación de que accidentalmente (o intencionalmente, si fuera un LLM malicioso) genere una operación de escritura. La "libertad" del LLM para generar SQL se enmarca así dentro de una "seguridad estricta", proporcionando la garantía más sólida de que la base de datos permanecerá inalterada por el LLM, incluso si fallaran otras capas de seguridad, como la configuración del usuario de la base de datos.

A continuación, se presenta una matriz que resume las medidas de seguridad implementadas en el servidor MCP:

**Tabla 3.1: Matriz de Medidas de Seguridad Implementadas**

| Medida de Seguridad | Descripción | Mecanismo | Beneficio Clave | Tecnología/Componente Relacionado |
| :---- | :---- | :---- | :---- | :---- |
| Usuario de DB de Solo Lectura | Restringe los permisos de la conexión de la aplicación a solo lectura. | Comandos CREATE USER y GRANT SELECT en PostgreSQL; uso de roles de DB. | Minimiza el "radio de explosión" en caso de compromiso; previene DML a nivel de base de datos. | PostgreSQL |
| Variables de Entorno para Credenciales | Almacena información sensible (ej., credenciales de DB) fuera del código fuente. | Archivos .env y biblioteca python-dotenv. | Evita la exposición de credenciales en repositorios de código y logs; mejora la postura de seguridad. | python-dotenv |
| Consultas Parametrizadas | Separa el código SQL de los valores de entrada proporcionados por el usuario. | Uso de marcadores de posición (%s o ?) y paso de valores separados a la función execute(). | Previene la inyección SQL de *valores*, asegurando que los datos maliciosos sean tratados como literales. | asyncpg (o psycopg/psycopg2) |
| Validación Programática con SQLGlot | Analiza el Árbol de Sintaxis Abstracta (AST) de la consulta SQL y rechaza aquellas que contengan operaciones DML/DDL. | Parseo de la consulta a AST (parse\_one), búsqueda de nodos exp.Insert, exp.Update, exp.Delete, exp.Create, exp.Drop, exp.Alter. | Prevención *proactiva* de la modificación de datos por el LLM; garantía de solo lectura a nivel de aplicación. | SQLGlot |

### **3.3 Ventajas Clave del Enfoque Propuesto**

El enfoque de construir un servidor MCP de PostgreSQL de solo lectura con Python ofrece múltiples ventajas significativas:

* **Seguridad Multicapa:** El sistema incorpora un diseño robusto que combina permisos de base de datos de solo lectura, el uso de consultas parametrizadas y una validación programática de consultas, creando una defensa en profundidad contra posibles amenazas.1  
* **Acceso de Solo Lectura Garantizado:** La arquitectura asegura que los agentes de IA puedan interactuar con los datos de forma segura, obteniendo información de todas las tablas sin la capacidad de alterarlas, manteniendo así la integridad de la base de datos.1  
* **Prevención Efectiva de Inyección SQL:** La implementación de consultas parametrizadas como defensa principal, junto con la validación de entrada por lista blanca, minimiza drásticamente la superficie de ataque de inyección SQL.1  
* **Validación de Consultas Robusta:** La integración de la biblioteca SQLGlot para el análisis estático de consultas SQL es una defensa fundamental. Permite la inspección programática de cada consulta generada por el LLM, asegurando que solo se procesen sentencias SELECT y rechazando cualquier intento de manipulación de datos (INSERT, UPDATE, DELETE).1  
* **Descubrimiento Dinámico de Esquemas:** Las herramientas MCP expuestas permiten a los LLMs interactuar dinámicamente con el esquema de la base de datos, descubriendo nombres de tablas y detalles de columnas en tiempo real a través de las vistas information\_schema de PostgreSQL.1 Esto capacita al LLM para formular consultas precisas y adaptables a la estructura actual de la base de datos.  
* **Interoperabilidad y Estandarización:** El uso del Protocolo de Contexto del Modelo (MCP) como un estándar abierto fomenta un ecosistema de IA interoperable, reduciendo la dependencia de proveedores específicos y facilitando la integración con diversas plataformas de LLMs.1  
* **Flexibilidad y Escalabilidad:** La solución es descrita como robusta, flexible y escalable, lo que permite una interacción dinámica y segura con los datos de PostgreSQL, adaptándose a las crecientes necesidades de las aplicaciones de IA.1  
* **Capacidades Avanzadas para Agentes de IA:** Más allá de la simple recuperación de datos, el servidor puede generar visualizaciones dinámicas (gráficos) a partir de los datos de consulta, enriqueciendo la capacidad de análisis y presentación de resultados de los agentes de IA.

### **3.4 Desafíos y Posibles Limitaciones**

Aunque el documento principal no menciona explícitamente desventajas o limitaciones del enfoque propuesto 1, un análisis experto requiere considerar los posibles desafíos inherentes a la implementación de un sistema de esta complejidad.

* **Complejidad de Configuración Inicial:** La implementación de la solución requiere una configuración cuidadosa y detallada. Esto incluye la creación de un usuario de solo lectura en PostgreSQL con privilegios mínimos, la configuración segura de la conexión (utilizando variables de entorno) y la integración de la biblioteca SQLGlot para la validación de consultas.1 Cada uno de estos pasos, aunque bien documentado, añade una capa de complejidad al proceso de puesta en marcha.  
* **Riesgo de Configuración Incorrecta:** A pesar de las robustas medidas de seguridad, un error en la configuración de los permisos del usuario de PostgreSQL o en la lógica de validación de SQLGlot podría potencialmente comprometer la seguridad del sistema.1 La efectividad de la seguridad multicapa depende de la correcta implementación de cada una de sus capas.  
* **Dependencia de Herramientas Externas:** La solución propuesta se basa en el SDK oficial de Python para MCP, un controlador de base de datos como asyncpg y una biblioteca de validación de SQL como SQLGlot. La funcionalidad y seguridad del sistema dependen de la fiabilidad, el mantenimiento continuo y la compatibilidad entre estas herramientas externas.1  
* **Limitación Inherente del Enfoque de Solo Lectura:** Si bien el acceso de solo lectura es una ventaja primordial para la seguridad, también es una limitación funcional inherente. El sistema no está diseñado para permitir a los LLMs realizar operaciones de escritura (INSERT, UPDATE, DELETE), lo que podría ser necesario para ciertas aplicaciones de IA que requieran modificar datos.1 El documento establece claramente que el enfoque es para obtener información sin capacidad de alteración.  
* **Rendimiento bajo Alta Carga:** Aunque asyncpg es un controlador de alto rendimiento diseñado para operaciones asíncronas 11, la capa adicional de validación de consultas que introduce  
  SQLGlot implica una sobrecarga computacional. SQLGlot es un analizador sintáctico "bastante performante" y "el parser SQL más rápido puramente en Python" 13, pero cualquier paso adicional en la ruta de ejecución de una consulta añade latencia. En entornos de muy alta concurrencia, esta sobrecarga, aunque mínima por operación, podría acumularse y requerir una optimización o escalabilidad adicional.  
* **Manejo de Esquemas Muy Grandes y Complejos:** Aunque el descubrimiento dinámico de esquemas es posible a través de information\_schema, para bases de datos con miles de tablas o esquemas extremadamente complejos, el LLM podría tener dificultades para formular consultas óptimas o relevantes sin un contexto semántico adicional, una curación del esquema o técnicas de RAG más avanzadas que limiten el alcance de la introspección.

## **4\. Documentación Detallada de la Implementación de la Librería y Código**

Esta sección proporciona una documentación exhaustiva de la implementación del servidor MCP de PostgreSQL de solo lectura, incluyendo la configuración del entorno, las dependencias y la estructura del código.

### **4.1 Configuración del Entorno de Desarrollo y Dependencias**

Para configurar el entorno de desarrollo y las dependencias necesarias para el servidor MCP, se deben seguir los siguientes pasos:

#### **4.1.1 Creación de Entorno Virtual y Activación**

Se recomienda encarecidamente el uso de entornos virtuales para aislar las dependencias del proyecto y evitar conflictos con otras instalaciones de Python en el sistema.

1. **Crear el entorno virtual:**  
   Bash  
   python \-m venv.venv

2. **Activar el entorno virtual:**  
   * En Windows:

   .venv\\Scripts\\activate\`\`\`

   * En macOS/Linux:  
     Bash  
     source.venv/bin/activate

Una vez activado, el prefijo (.venv) aparecerá en la línea de comandos, indicando que se está trabajando dentro del entorno virtual.1

#### **4.1.2 Instalación de Dependencias (pip install)**

Con el entorno virtual activado, se deben instalar las bibliotecas Python necesarias. Estas incluyen el SDK de MCP, el controlador asíncrono de PostgreSQL, una biblioteca para gráficos, una para la gestión segura de variables de entorno y otra para la validación de SQL.

Bash

pip install mcp\[cli\] asyncpg matplotlib python-dotenv sqlglot

* **mcp\[cli\]:** Es el SDK oficial de Python para MCP, que incluye la interfaz de línea de comandos para facilitar la construcción y gestión de servidores MCP.1  
* **asyncpg:** Un controlador PostgreSQL asíncrono y rápido, crucial para el rendimiento en entornos concurrentes.1  
* **matplotlib:** Una biblioteca fundamental para la generación de gráficos y visualizaciones de datos.1  
* **python-dotenv:** Facilita la carga segura de variables de entorno desde un archivo .env, evitando la codificación de credenciales en el código fuente.1  
* **sqlglot:** Una potente biblioteca para el análisis y validación de consultas SQL, esencial para asegurar que solo se ejecuten operaciones de lectura.1

#### **4.1.3 Configuración del Archivo .env para Credenciales Seguras**

Para almacenar las credenciales de la base de datos de forma segura, se debe crear un archivo .env en la raíz del proyecto.

1. **Crear el archivo .env:**  
   DB\_HOST=localhost  
   DB\_PORT=5432  
   DB\_NAME=your\_database\_name  
   DB\_USER=your\_read\_only\_user  
   DB\_PASSWORD=your\_read\_only\_password

2. **Importante:** Reemplazar los valores de ejemplo con las credenciales reales de la base de datos PostgreSQL.1  
3. **Seguridad:** Asegurarse de que el usuario de la base de datos (DB\_USER) configurado en este archivo tenga **solo permisos de lectura (SELECT)** en las tablas a las que se desea acceder.1

#### **4.1.4 Creación y Configuración del Usuario de Solo Lectura en PostgreSQL (Comandos SQL)**

Para garantizar la política de solo lectura a nivel de base de datos, se deben ejecutar los siguientes comandos SQL en la instancia de PostgreSQL. Estos comandos crean un usuario con privilegios mínimos, permitiéndole únicamente leer datos.

SQL

CREATE USER your\_read\_only\_user WITH PASSWORD 'your\_read\_only\_password';  
GRANT CONNECT ON DATABASE your\_database\_name TO your\_read\_only\_user;  
GRANT USAGE ON SCHEMA public TO your\_read\_only\_user;  
GRANT SELECT ON ALL TABLES IN SCHEMA public TO your\_read\_only\_user;  
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO your\_read\_only\_user;

Estos comandos aseguran que el usuario your\_read\_only\_user solo pueda leer datos de las tablas existentes y futuras en el esquema public de la base de datos your\_database\_name.1

La provisión de instrucciones detalladas para la configuración del entorno y la base de datos refleja una práctica de ingeniería de software madura. No solo se describe la solución, sino que se facilita su implementación y se refuerzan las mejores prácticas de seguridad desde el primer paso. El uso de entornos virtuales asegura que las dependencias del proyecto sean aisladas y reproducibles, lo cual es fundamental en cualquier proyecto de software, especialmente en entornos de equipo o producción. La gestión de credenciales mediante archivos .env y la biblioteca python-dotenv es una solución práctica y segura que evita la exposición de información sensible en el código fuente, un riesgo de seguridad común. Además, la creación explícita del usuario de solo lectura con los comandos GRANT es la implementación directa del Principio de Menor Privilegio a nivel de base de datos. Al proporcionar estas instrucciones claras y seguras, el informe no solo documenta la solución de manera exhaustiva, sino que también la hace más accesible y confiable para los desarrolladores y equipos de operaciones, lo que reduce la fricción en la adopción y aumenta la confianza en la robustez del sistema.

### **4.2 Estructura del Código del Servidor MCP (mcp\_server.py)**

El archivo mcp\_server.py contiene la lógica principal del servidor MCP, incluyendo la gestión de la conexión a la base de datos y la definición de las herramientas que serán expuestas a los LLMs.

#### **4.2.1 Definición de DatabaseConfig y la Clase Database (Gestión del Pool de Conexiones asyncpg)**

La configuración de la base de datos y la lógica de interacción se encapsulan en clases dedicadas:

* **DatabaseConfig:** Una clase dataclass que define la estructura para almacenar los parámetros de conexión de la base de datos (host, port, database, user, password).1 Esto promueve un código limpio y una configuración centralizada.  
* **Clase Database:** Encapsula toda la lógica de interacción con PostgreSQL.  
  * \_\_init\_\_(self, pool: asyncpg.Pool): El constructor inicializa la instancia de Database con un pool de conexiones asyncpg existente.1  
  * @classmethod async def create\_pool(cls, config: DatabaseConfig) \-\> asyncpg.Pool: Un método de clase asíncrono encargado de crear y configurar un pool de conexiones asyncpg. Este método establece parámetros como min\_size y max\_size para gestionar eficientemente las conexiones a la base de datos.1 El  
    *connection pooling* es una característica crucial para el rendimiento en aplicaciones concurrentes, ya que reutiliza conexiones existentes en lugar de crear nuevas para cada solicitud.11  
  * async def fetch\_all\_tables(self) \-\> List\[str\]: Un método asíncrono que recupera los nombres de todas las tablas definidas por el usuario en la base de datos, utilizando la vista information\_schema.tables de PostgreSQL.1  
  * async def fetch\_table\_schema(self, table\_name: str) \-\> List\]: Este método asíncrono obtiene los nombres y tipos de datos de las columnas para una tabla específica, consultando la vista information\_schema.columns.1  
  * async def execute\_read\_query(self, query\_string: str) \-\> List\]: Este método ejecuta una consulta SQL de solo lectura. Su característica más crítica es que **contiene la lógica de validación con SQLGlot** para asegurar que no se realicen operaciones DML (INSERT, UPDATE, DELETE) ni DDL (CREATE, DROP, ALTER) antes de ejecutar la consulta en la base de datos.1

#### **4.2.2 Implementación del Context Manager lifespan para el Ciclo de Vida del Pool de Conexiones**

El servidor MCP utiliza un asynccontextmanager para gestionar el ciclo de vida del pool de conexiones a la base de datos.

* @asynccontextmanager async def lifespan(app: FastMCP) \-\> AsyncIterator\[Context\]: Este gestor de contexto asíncrono se encarga de inicializar el pool de conexiones de la base de datos al arrancar el servidor y de cerrarlo limpiamente al apagarlo.1 Esto garantiza una gestión eficiente y segura de los recursos de la base de datos, previniendo fugas de conexiones y asegurando la estabilidad del servidor a largo plazo. El pool de conexiones (  
  db\_pool) se crea al inicio del servidor y se adjunta al contexto de la aplicación (app.context.db), y se cierra de forma segura cuando el servidor finaliza su ejecución.1

#### **4.2.3 Inicialización de la Instancia FastMCP**

La instancia principal de FastMCP se crea para actuar como el contenedor de todas las herramientas y recursos que el servidor expondrá a los LLMs.

* mcp \= FastMCP("PostgresReadOnlyServer", lifespan=lifespan): Esta línea inicializa la instancia de FastMCP, pasándole el nombre del servidor y el *context manager* lifespan para que se encargue de la gestión del ciclo de vida de la base de datos.1

La estructura del código, especialmente el uso de un pool de conexiones asyncpg gestionado por un asynccontextmanager y la encapsulación de la lógica de base de datos en una clase Database, demuestra una arquitectura robusta y orientada al rendimiento en entornos asíncronos. Esta elección no es solo una cuestión de "buenas prácticas" de programación, sino una necesidad imperante para un servidor que debe manejar múltiples solicitudes concurrentes de LLMs de manera eficiente y sin bloqueos. Los servidores que atienden a LLMs pueden recibir un gran volumen de solicitudes simultáneamente. Si cada solicitud abriera y cerrara una nueva conexión a la base de datos, o si las conexiones fueran síncronas, el rendimiento se degradaría drásticamente debido a la sobrecarga de establecimiento de conexiones y al bloqueo de hilos de ejecución. El asyncpg.Pool mantiene un conjunto de conexiones de base de datos listas para usar.11 Cuando una solicitud necesita una conexión, la toma del pool y la devuelve una vez que ha terminado, eliminando así la sobrecarga de creación y cierre de conexiones. Al ser asíncrono,

asyncpg permite que las operaciones de base de datos no bloqueen el *event loop* principal, maximizando la concurrencia. Además, el lifespan *context manager* garantiza que el pool de conexiones se inicialice una única vez al inicio del servidor y se cierre de manera limpia al finalizar, lo que previene fugas de recursos y asegura la estabilidad del servidor a largo plazo. Esta combinación de asyncpg.Pool y asynccontextmanager es fundamental para la viabilidad del servidor en un entorno de producción, ya que asegura que pueda manejar un alto volumen de solicitudes de LLMs de manera eficiente, manteniendo la capacidad de respuesta y evitando problemas de estabilidad relacionados con la gestión de recursos de la base de datos.

### **4.3 Herramientas MCP Implementadas (@mcp.tool())**

El servidor MCP expone un conjunto de herramientas clave a través del decorador @mcp.tool(), permitiendo a los LLMs interactuar con la base de datos de manera controlada y segura.

#### **4.3.1 list\_available\_tables**

* **Descripción:** Esta herramienta MCP lista todas las tablas de usuario disponibles en la base de datos PostgreSQL.1  
* **Propósito:** Su objetivo es permitir al LLM descubrir la estructura general de la base de datos y los nombres de las tablas con las que puede interactuar, facilitando la formulación de consultas posteriores.  
* **Parámetros de Entrada:** Ninguno.  
* **Formato de Salida:** Una lista de cadenas de texto (List\[str\]), donde cada cadena es el nombre de una tabla.  
* **Funcionalidad Clave/Notas de Seguridad:** Invoca internamente mcp.context.db.fetch\_all\_tables(), que ejecuta una consulta SELECT table\_name FROM information\_schema.tables WHERE table\_type \= 'BASE TABLE' AND table\_schema NOT IN ('pg\_catalog', 'information\_schema');.1 El uso de  
  information\_schema garantiza una introspección segura de la base de datos, ya que estas vistas son de solo lectura y no permiten modificaciones.1

#### **4.3.2 get\_table\_columns**

* **Descripción:** Esta herramienta MCP obtiene los nombres y tipos de datos de las columnas para una tabla específica.1  
* **Propósito:** Permite al LLM comprender la estructura detallada de una tabla antes de formular una consulta sintácticamente correcta y semánticamente significativa.  
* **Parámetros de Entrada:** table\_name: str (el nombre de la tabla a inspeccionar).  
* **Formato de Salida:** Una lista de diccionarios (List\]), donde cada diccionario contiene las claves column\_name y data\_type.  
* **Funcionalidad Clave/Notas de Seguridad:** Invoca mcp.context.db.fetch\_table\_schema(table\_name), que ejecuta una consulta SELECT column\_name, data\_type FROM information\_schema.columns WHERE table\_name \= $1 AND table\_schema NOT IN ('pg\_catalog', 'information\_schema');.1 Al igual que  
  list\_available\_tables, utiliza information\_schema para una introspección segura.

#### **4.3.3 query\_database**

* **Descripción:** Esta es la herramienta más crítica, encargada de ejecutar una consulta SQL de solo lectura en la base de datos PostgreSQL.1  
* **Propósito:** Permite al LLM obtener datos específicos de la base de datos mediante la ejecución de consultas SELECT.  
* **Parámetros de Entrada:** sql\_query: str (la consulta SQL a ejecutar, que debe ser exclusivamente de tipo SELECT).  
* **Formato de Salida:** Una lista de diccionarios (List\]), donde cada diccionario representa una fila de resultados de la consulta.  
* **Funcionalidad Clave (Énfasis en la Validación con SQLGlot):**  
  1. **Validación de Seguridad:** Antes de ejecutar la consulta, esta herramienta invoca la lógica de SQLGlot.1  
  2. **Parseo:** La consulta SQL entrante se pasa a parse\_one(query\_string, dialect="postgresql") para obtener su Árbol de Sintaxis Abstracta (AST).1  
  3. **Detección de DML/DDL:** Se recorre el AST para buscar nodos que correspondan a operaciones de manipulación de datos (DML) como exp.Insert, exp.Update, exp.Delete, o de definición de datos (DDL) como exp.Create, exp.Drop, exp.Alter.1  
  4. **Rechazo:** Si se detecta cualquier nodo DML/DDL, se lanza una ValueError (o se devuelve un mensaje de error claro), impidiendo la ejecución de la consulta y garantizando la política de solo lectura.1  
  5. **Ejecución Segura:** Si la validación es exitosa, la herramienta ejecuta la consulta utilizando la conexión de base de datos de solo lectura (await conn.fetch(query\_string)).1  
  6. **Manejo de Resultados:** Los resultados, que son objetos asyncpg.Record, se convierten a una lista de diccionarios para facilitar su procesamiento y consumo por el LLM.1

#### **4.3.4 generate\_plot\_from\_query**

* **Descripción:** Esta herramienta MCP ejecuta una consulta SQL de solo lectura, procesa los resultados y genera un gráfico dinámicamente utilizando Matplotlib.1  
* **Propósito:** Extiende las capacidades del LLM más allá de la recuperación de datos tabulares, permitiéndole solicitar y recibir visualizaciones de datos directamente, lo que enriquece la capacidad de análisis y presentación de resultados.  
* **Parámetros de Entrada:**  
  * sql\_query: str: La consulta SQL para obtener los datos a graficar.  
  * plot\_config\_json: str: Una cadena JSON que contiene la configuración detallada del gráfico (por ejemplo, plot\_type, x\_column, y\_column, title, xlabel, ylabel, color, figsize, grid).1  
* **Formato de Salida:** Un diccionario (Dict\[str, str\]) que contiene la imagen PNG del gráfico codificada en Base64 (image\_base64) y el tipo de contenido (content\_type: 'image/png').1  
* **Funcionalidad Clave:**  
  1. **Parseo de Configuración:** Decodifica la cadena plot\_config\_json a un diccionario Python para acceder a los parámetros del gráfico.1  
  2. **Ejecución de Consulta:** Invoca mcp.context.db.execute\_read\_query(sql\_query) para obtener los datos. Esta llamada asegura que la consulta sea validada como solo lectura por SQLGlot antes de su ejecución.1  
  3. **Generación del Gráfico:** Utiliza Matplotlib para crear el gráfico según el plot\_type especificado (línea, barra, dispersión, etc.) y las columnas designadas para los ejes X e Y.1  
  4. **Guardado y Codificación:** El gráfico generado se guarda en un *buffer* de memoria (io.BytesIO), se codifica a Base64 y se devuelve como parte del resultado.1  
  5. **Limpieza:** Se cierra la figura de Matplotlib (plt.close(fig)) para liberar la memoria utilizada por el gráfico una vez que la imagen ha sido procesada.1  
* **Manejo de Errores:** Captura excepciones ValueError para errores de validación o configuración del gráfico, devolviendo un mensaje de error descriptivo.1

A continuación, se presenta una tabla que describe en detalle cada una de las herramientas MCP implementadas:

**Tabla 4.1: Descripción de Herramientas MCP Implementadas**

| Nombre de la Herramienta | Descripción | Parámetros de Entrada | Formato de Salida | Funcionalidad Clave/Notas de Seguridad |
| :---- | :---- | :---- | :---- | :---- |
| list\_available\_tables | Lista todas las tablas de usuario disponibles en la base de datos PostgreSQL. | Ninguno | List\[str\] (ej., \['users', 'products', 'orders'\]) | Utiliza information\_schema.tables para una introspección segura y dinámica del esquema de la base de datos. |
| get\_table\_columns | Obtiene los nombres y tipos de datos de las columnas para una tabla específica. | table\_name: str (Nombre de la tabla a inspeccionar) | List\] (ej., \[{'column\_name': 'id', 'data\_type': 'integer'}, {'column\_name': 'name', 'data\_type': 'text'}\]) | Utiliza information\_schema.columns para una introspección detallada y segura del esquema de la tabla. |
| query\_database | Ejecuta una consulta SQL de solo lectura en la base de datos PostgreSQL. | sql\_query: str (La consulta SQL a ejecutar, debe ser exclusivamente de tipo SELECT) | List\] (Lista de diccionarios, donde cada diccionario representa una fila de resultados de la consulta) | **Validación estricta con SQLGlot para asegurar que la consulta es solo SELECT.** Rechaza cualquier consulta que contenga operaciones DML (INSERT, UPDATE, DELETE) o DDL (CREATE, DROP, ALTER). |
| generate\_plot\_from\_query | Ejecuta una consulta SQL de solo lectura y genera un gráfico dinámicamente a partir de los resultados. | sql\_query: str (La consulta SQL para obtener los datos a graficar); plot\_config\_json: str (Cadena JSON con configuración del gráfico: plot\_type, x\_column, y\_column, title, xlabel, ylabel, color, figsize, grid) | Dict\[str, str\] (ej., {'image\_base64': '...', 'content\_type': 'image/png', 'message': '...'}) | Ejecuta una consulta previamente validada como solo lectura. Utiliza Matplotlib para generar una imagen PNG codificada en Base64. Requiere una configuración JSON válida para el gráfico. |

### **4.4 Recursos MCP (Opcional): get\_db\_overview**

Además de las herramientas, el Protocolo de Contexto del Modelo permite la exposición de "recursos", que son fuentes de datos de solo lectura que funcionan de manera similar a las solicitudes GET de una API REST.1

* **Descripción:** Un recurso MCP opcional que proporciona una visión general estática o semi-estática de las tablas de la base de datos.1  
* **Propósito:** Ofrece al LLM una visión rápida del contexto de la base de datos sin la necesidad de invocar una herramienta que realice una consulta en vivo, lo que optimiza el uso de tokens y la latencia.1  
* **Parámetros de Entrada:** Ninguno.  
* **Formato de Salida:** Una cadena de texto (str) con la lista de tablas disponibles.  
* **Funcionalidad Clave:** Invoca mcp.context.db.fetch\_all\_tables() para obtener la lista de tablas y las formatea en una cadena legible.1

La distinción entre "Herramientas" y "Recursos" en MCP representa una optimización estratégica para la gestión del contexto del LLM y el costo de las operaciones. Los recursos están diseñados para exponer "datos estructurados sin realizar cómputos" 1, lo que los hace ideales para datos estáticos o semi-estáticos que el LLM puede cargar bajo demanda para obtener contexto. Esto es particularmente relevante para LLMs con ventanas de contexto limitadas o modelos de precios basados en tokens, ya que permite al LLM obtener rápidamente una visión general de la base de datos sin tener que ejecutar una consulta de "listar tablas" cada vez que necesite recordar qué tablas existen. Acceder a un recurso puede ser más ligero y menos costoso que ejecutar una herramienta que realiza una consulta a la base de datos en tiempo real. Este enfoque fomenta un diseño donde el LLM primero carga el contexto general a través de recursos y luego utiliza herramientas para acciones más específicas o para obtener datos en tiempo real, lo que mejora la eficiencia de la interacción y la calidad de las respuestas del LLM al proporcionarle el contexto adecuado de manera óptima.

### **4.5 Despliegue del Servidor MCP**

El servidor MCP de Python ofrece flexibilidad en las opciones de despliegue, adaptándose a diversas arquitecturas y entornos operativos.

#### **4.5.1 Opciones de Transporte: Servidor HTTP y E/S Estándar (stdio)**

El servidor MCP puede configurarse para usar diferentes mecanismos de transporte:

* **Servidor HTTP:** Para permitir que clientes remotos o agentes LLM en la red se conecten, el servidor se puede ejecutar como un servicio HTTP. Esto se logra con mcp.run(transport="http", port=8000), que inicia un servidor web en el puerto especificado.1 Esta opción es ideal para integrar el servidor MCP en una arquitectura de microservicios o para que sea accesible desde diferentes máquinas en una red.  
* **Transporte de E/S Estándar (stdio):** Para escenarios donde el servidor MCP se ejecuta como un proceso secundario de una aplicación cliente (por ejemplo, un LLM local), se puede utilizar mcp.stdio\_server().1 Esto permite la comunicación a través de la entrada y salida estándar del proceso, siendo útil para interacciones locales y entornos de desarrollo.

#### **4.5.2 Estrategias de Despliegue: Contenerización con Docker**

Para un despliegue robusto y portátil, se recomienda empaquetar el servidor MCP en un contenedor Docker.1 Esto simplifica la gestión de dependencias y asegura que el entorno de ejecución sea consistente en diferentes infraestructuras, desde entornos de desarrollo hasta producción.1 La contenerización facilita la orquestación y el escalado de la aplicación.

#### **4.5.3 Uso de la Utilidad mcp\[cli\] para Ejecución y Gestión**

La utilidad mcp\[cli\] es la herramienta de línea de comandos principal para ejecutar y gestionar el servidor MCP.1

* **Ejecución:** Se puede iniciar el servidor MCP utilizando el comando mcp run \<nombre\_archivo\_servidor.py\>:\<instancia\_mcp\>. Por ejemplo, si el servidor está en mcp\_server.py y la instancia de FastMCP se llama mcp, el comando sería mcp run mcp\_server.py:mcp.1 Se pueden especificar opciones adicionales como  
  \--transport http \--port 8000 \--host 0.0.0.0 para configurar el servidor HTTP.1  
* **Modo Interactivo y Comandos Generales:** mcp\[cli\] también ofrece un modo interactivo (mcp chat o uv run mcp-cli) para probar y gestionar servidores.1 En este modo, se pueden usar comandos como  
  /help para ver las opciones, servers para listar servidores conectados, tools para ver las herramientas disponibles, resources para los recursos y ping para verificar la conectividad.1  
* **Integración con LLMs:** Para que un LLM específico, como Claude Desktop, utilice el servidor MCP, generalmente se requiere configurar la URL del servidor en los ajustes del LLM. Por ejemplo, en Claude Desktop, esto se hace editando el archivo claude\_desktop\_config.json para añadir la configuración del servidor MCP.1

Las opciones de despliegue y las herramientas de gestión, como mcp\[cli\], resaltan la flexibilidad operativa y la preparación para producción de la solución. La capacidad de elegir entre HTTP y stdio permite adaptar el despliegue a diferentes topologías de infraestructura, ya sea distribuida o local. El transporte HTTP es esencial para LLMs en la nube o distribuidos, permitiendo que el servidor MCP funcione como un servicio de red desacoplado del cliente LLM. Por otro lado, el transporte stdio permite una comunicación de baja latencia cuando el servidor MCP y el LLM están co-ubicados, por ejemplo, como un proceso hijo en la misma máquina. Esta dualidad permite a las organizaciones elegir la estrategia de despliegue que mejor se adapte a sus necesidades específicas. Además, la recomendación de Docker para la contenerización subraya la importancia de la portabilidad y la consistencia del entorno. Docker empaqueta la aplicación y todas sus dependencias en un contenedor aislado, lo que resuelve el problema de "funciona en mi máquina" y asegura que el entorno de ejecución sea idéntico en desarrollo, pruebas y producción. Esto es un elemento crítico para la fiabilidad y la gestión de la infraestructura en entornos de producción.

## **Conclusiones**

El análisis exhaustivo de la viabilidad y la documentación integral del servidor MCP de PostgreSQL de solo lectura para agentes de IA demuestra que la solución propuesta es no solo factible, sino altamente recomendable para integrar LLMs con bases de datos relacionales de manera segura y eficiente.

La viabilidad de este enfoque se sustenta en una arquitectura bien definida y en la selección estratégica de tecnologías maduras y de alto rendimiento. El Protocolo de Contexto del Modelo (MCP) emerge como un estándar crucial que transforma la interacción de los LLMs, permitiéndoles acceder a datos en tiempo real y superar limitaciones inherentes como las alucinaciones y el conocimiento obsoleto. La implementación de un servidor MCP con el SDK de Python, utilizando FastMCP, asyncpg para la conectividad asíncrona a PostgreSQL, y SQLGlot para la validación de consultas, establece un marco robusto y adaptable.

Las medidas de seguridad implementadas son la piedra angular de esta solución. La configuración de un usuario de base de datos de solo lectura, la gestión segura de credenciales mediante variables de entorno, y el uso de consultas parametrizadas, son defensas fundamentales que minimizan la superficie de ataque. Sin embargo, la integración de SQLGlot para la validación programática de consultas SQL es la característica más destacada en términos de seguridad. Al analizar el Árbol de Sintaxis Abstracta (AST) de cada consulta generada por el LLM y rechazar cualquier operación de manipulación o definición de datos (DML/DDL) antes de que llegue a la base de datos, se garantiza una política de solo lectura a nivel de aplicación, proporcionando una capa de protección proactiva y semántica. Esta capacidad permite que el LLM tenga la flexibilidad de generar consultas SQL complejas sin comprometer la integridad de la base de datos.

Además de la seguridad, el servidor ofrece ventajas significativas como el descubrimiento dinámico de esquemas, que permite a los LLMs adaptarse a la estructura de la base de datos en tiempo real, y la capacidad de generar visualizaciones dinámicas (gráficos) a partir de los datos, enriqueciendo la capacidad analítica de los agentes de IA. Las opciones de despliegue flexibles, incluyendo servidores HTTP y soporte para contenerización con Docker, aseguran que la solución sea adaptable a diversas arquitecturas de infraestructura, desde entornos locales hasta despliegues en la nube a gran escala.

En resumen, el despliegue de un servidor MCP de solo lectura para PostgreSQL con Python es una estrategia eficaz para empoderar a los LLMs con acceso a datos relacionales de manera segura y controlada. Este enfoque no solo aborda los desafíos críticos de seguridad y confiabilidad en la interacción entre la IA y los datos estructurados, sino que también sienta las bases para el desarrollo de aplicaciones de IA más inteligentes, fiables y capaces de interactuar dinámicamente con el mundo real.

#### **Works cited**

1. MCP Python\_ Lectura PostgreSQL Dinámica\_ (1).pdf  
2. Model Context Protocol (MCP) \- Anthropic API, accessed August 10, 2025, [https://docs.anthropic.com/en/docs/mcp](https://docs.anthropic.com/en/docs/mcp)  
3. Welcome to FastMCP 2.0\! \- FastMCP, accessed August 10, 2025, [https://gofastmcp.com/](https://gofastmcp.com/)  
4. modelcontextprotocol/python-sdk: The official Python SDK ... \- GitHub, accessed August 10, 2025, [https://github.com/modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk)  
5. mcp-cli/README.md at main \- GitHub, accessed August 10, 2025, [https://github.com/chrishayuk/mcp-cli/blob/main/README.md?accessToken=eyJhbGciOiJIUzI1NiIsImtpZCI6ImRlZmF1bHQiLCJ0eXAiOiJKV1QifQ.eyJleHAiOjE3Mzg4MDg2NjMsImZpbGVHVUlEIjoiZXJBZE1SOHg3aklNV04zRyIsImlhdCI6MTczODgwODM2MywiaXNzIjoidXBsb2FkZXJfYWNjZXNzX3Jlc291cmNlIiwidXNlcklkIjo1MDA3OTA2fQ.RzCAuPe5fNLy7C87OJasYEUztn--\_hxTf2i19U0V3dM](https://github.com/chrishayuk/mcp-cli/blob/main/README.md?accessToken=eyJhbGciOiJIUzI1NiIsImtpZCI6ImRlZmF1bHQiLCJ0eXAiOiJKV1QifQ.eyJleHAiOjE3Mzg4MDg2NjMsImZpbGVHVUlEIjoiZXJBZE1SOHg3aklNV04zRyIsImlhdCI6MTczODgwODM2MywiaXNzIjoidXBsb2FkZXJfYWNjZXNzX3Jlc291cmNlIiwidXNlcklkIjo1MDA3OTA2fQ.RzCAuPe5fNLy7C87OJasYEUztn--_hxTf2i19U0V3dM)  
6. Build a Question/Answering system over SQL data | 🦜️ LangChain, accessed August 10, 2025, [https://python.langchain.com/docs/tutorials/sql\_qa/](https://python.langchain.com/docs/tutorials/sql_qa/)  
7. Bridging Natural Language and Databases: Best Practices for LLM ..., accessed August 10, 2025, [https://medium.com/@vi.ha.engr/bridging-natural-language-and-databases-best-practices-for-llm-generated-sql-fcba0449d4e5](https://medium.com/@vi.ha.engr/bridging-natural-language-and-databases-best-practices-for-llm-generated-sql-fcba0449d4e5)  
8. Using Vector Databases to Extend LLM Capabilities \- .NET ..., accessed August 10, 2025, [https://learn.microsoft.com/en-us/dotnet/ai/conceptual/vector-databases](https://learn.microsoft.com/en-us/dotnet/ai/conceptual/vector-databases)  
9. Secure Text-to-SQL Generation with Private LLMs: A Complete Guide to Data-Driven Insights \- C4Scale, accessed August 10, 2025, [https://c4scale.com/blog/secure-text-to-sql-generation-with-private-llms-a-complete-guide-to-data-driven-insights/](https://c4scale.com/blog/secure-text-to-sql-generation-with-private-llms-a-complete-guide-to-data-driven-insights/)  
10. asyncpg — asyncpg Documentation, accessed August 10, 2025, [https://magicstack.github.io/asyncpg/](https://magicstack.github.io/asyncpg/)  
11. Boost Your Application Performance With Asyncpg and PostgreSQL \- TigerData, accessed August 10, 2025, [https://www.tigerdata.com/blog/how-to-build-applications-with-asyncpg-and-postgresql](https://www.tigerdata.com/blog/how-to-build-applications-with-asyncpg-and-postgresql)  
12. How to Chat with SQL Database Using LLM \- Codoid, accessed August 10, 2025, [https://codoid.com/ai/mastering-llm-and-sql-expert-tips-for-database-chat/](https://codoid.com/ai/mastering-llm-and-sql-expert-tips-for-database-chat/)  
13. sqlglot API documentation, accessed August 10, 2025, [https://sqlglot.com/](https://sqlglot.com/)  
14. cz-sqlglot \- PyPI, accessed August 10, 2025, [https://pypi.org/project/cz-sqlglot/](https://pypi.org/project/cz-sqlglot/)  
15. SQLGlot • Leading SQL parser, transpiler & optimizer \- Tobiko Data, accessed August 10, 2025, [https://www.tobikodata.com/sqlglot](https://www.tobikodata.com/sqlglot)  
16. ddkang/sqlglot \- GitHub, accessed August 10, 2025, [https://github.com/ddkang/sqlglot](https://github.com/ddkang/sqlglot)
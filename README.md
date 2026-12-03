# Proyecto_BDNR_ApuestasDeportivas
## Integrantes: 
    José Israel León Sermeño--758192    
    Yeshua Miranda Morales-- 758258
    Carlos Omar Barajas Barragan-- 757151

## Breve descripción del proyecto (qué hará, para qué).
La aplicación que vamos a replicar a partir de la base de datos es una casa de apuestas deportivas enfocada en fútbol, en la que existe un usuario apostador. El scope general del proyecto es que la aplicación funcione de forma correcta y consistente en las tres bases de datos del sistema (Cassandra, MongoDB y Dgraph).  Cassandra se enfoca en consultas de datos más recientes usando como pk la temporada actual, basadas en valores máximos y mínimos, como los jugadores con más goles. MongoDB se enfoca en el historial completo de la información de jugadores, usuarios, equipos y ligas, como los goles anotados por un jugador, las apuestas y transacciones de un usuario o los partidos de un equipo. Dgraph se enfoca en las relaciones entre los datos, como las conexiones entre usuarios, jugadores, equipos, ligas y apuestas, para obtener recomendaciones y consultas basadas en dichas conexiones. Quedan fuera del alcance el registro e inicio de sesión de usuarios, otros deportes distintos al fútbol, la integración con pasarelas de pago reales, la aplicación móvil nativa, la transmisión de partidos en vivo y las validaciones legales o regulatorias

## Flujo de trabajo (que se corre para insertar datos, cómo se van a correr las consultas etc) Nota: Este lo pueden mejorar conforme avancen en el proyecto, ahorita es un draft inicial.
La carga inicial de datos se realizará mediante archivos CSV, los cuales servirán como fuente principal para poblar las bases de datos MongoDB y Dgraph. Posteriormente, esta información se exportará y organizará en archivos de Excel para facilitar su revisión, validación y adaptación al formato requerido por Cassandra.
Una vez cargada la información, las consultas se ejecutarán desde una interfaz gráfica que funcionará como punto de interacción para el usuario. Las funcionalidades estarán organizadas de acuerdo con las necesidades de la aplicación y no dependerán directamente de una base de datos en particular. Es decir, el usuario podrá acceder a las distintas funcionalidades sin necesidad de conocer qué base de datos se utiliza para obtener la información.
A nivel interno, cada funcionalidad se comunicará con la base de datos correspondiente según el tipo de información que necesite consultar o modificar. De esta manera, se busca aprovechar las fortalezas de Cassandra, MongoDB y Dgraph, manteniendo una experiencia de usuario consistente y centralizada.


# Entorno de Bases de Datos - Casa de Apuestas

Este proyecto utiliza MongoDB, Apache Cassandra y Dgraph. Todo el ecosistema está orquestado mediante Docker Compose para facilitar el desarrollo local.

## 1. Levantar los contenedores de Docker

Antes de ejecutar el código en Python, necesitas levantar las bases de datos. Abre tu terminal en la raíz de este proyecto y ejecuta:

```bash
docker-compose up -d
```

## 2. Crear y activar el Entorno Virtual de Python

```bash
py -3.10 -m venv ./venv
```
## 3. Activar el entorno virtual

Si usas Git Bash o WSL (Ubuntu):

```bash
source venv/bin/activate
```

Si usas PowerShell (Windows):

```bash
.\venv\Scripts\Activate.ps1
```

## 4. Instalar dependencias

```bash
pip install -r requirements.txt
```

## 5. Levantar el servidor
```bash
uvicorn main:app --host 127.0.0.1 --port 8001
```

## 6. Ejecutar el proyecto

```bash
python main.py
```

## Casos de prueba para consultas Cassandra

Usa estos valores en el menú para probar las consultas con los datos actuales del CSV:

| Requerimiento | Datos de entrada | Resultado esperado |
|---|---|---|
| 1. Historial de apuestas | Usuario: `Sofia Ramirez`; temporada: `2025-2026` | 6 apuestas |
| 2. Apuestas más rentables | Usuario: `Sofia Ramirez`; temporada: `2025-2026` | 5 apuestas; la apuesta `APO-022` queda fuera por su ganancia neta de `5.0` |
| 3. Goleadores del torneo | Torneo: `LaLiga EA Sports`; temporada: `2025-2026` | Top 5 de 6; Pedri Gonzalez queda fuera |
| 4. Porteros más goleados | Torneo: `Premier League`; temporada: `2025-2026` | Top 5 de 6; Neto queda fuera |
| 5. Partidos del torneo | Torneo: `LaLiga EA Sports`; temporada: `2025-2026`; responder `n` al filtro por jornada | 3 partidos |
| 6. Tarjetas del equipo | Equipo: `FC Barcelona`; temporada: `2025-2026` | 7 incidencias de tarjeta |
| 7. Partidos recientes del equipo | Equipo: `Arsenal FC`; torneo: `Premier League`; temporada: `2025-2026` | 3 partidos |
| 8. Transacciones del usuario | Usuario: `Sofia Ramirez`; año: `2025` | 3 transacciones |

Para el requerimiento 5 también puedes responder `s` e ingresar la jornada `10` para consultar únicamente los partidos de esa jornada de `LaLiga EA Sports`.

# Casos de prueba de consultas de mongodb 


| Requerimiento | Datos de entrada | Resultado esperado |
|---|---|---|
| 1. Historial de goles del jugador | Jugador: `Vinicius Junior`; competición: `LaLiga EA Sports` | 1 registro con 2 goles contra FC Barcelona |
| 2. Historial de apuestas del usuario | Usuario: `Sofia Ramirez` | 6 apuestas en el historial y resumen por torneo |
| 3. Rendimiento del jugador por temporada | Jugador: `Vinicius Junior`; temporada: `2025-2026` | 2 registros de rendimiento |
| 4. Jugadores más jóvenes por torneo | Torneo: `Premier League` | 5 jugadores |
| 5. Enfrentamientos entre dos equipos | Equipo A: `Arsenal FC`; equipo B: `Liverpool FC` | 2 partidos y su balance |
| 6. Trayectoria del jugador | Jugador: `Vinicius Junior` | Trayectoria en Real Madrid CF |
| 7. Resultados del equipo por temporada | Equipo: `Arsenal FC`; temporada: `2025-2026` | 4 partidos |
| 8. Tabla de posiciones | Torneo: `LaLiga EA Sports`; temporada: `2025-2026` | 3 equipos: Real Madrid CF, FC Barcelona y Atletico de Madrid |



# Casos de prueba de consultas de DGraph 


| Requerimiento | Datos de entrada | Resultado esperado |
|---|---|---|
| 1. Recomendacion jugadores por posicion | Jugador: `Vinicius Junior` | Posicion: `Delantero` | Conjunto de jugadores con su misma posición |
| 2. Recomendacion apuestas por cuota | Cuota: `1.5` | Multiples apuestas con mayor o igual cuota mostrando su informacion general |
| 3. Amigos del usuario | User: `Carlos Mendoza`| 3 amigos |
| 4. Ranking usuarios continente | Continente: `America` | Los mejores usuarios con mayor porcentaje de victorias de America |
| 5. Equpos en racha | Numero Partidos: `4` | 2 equipos junto con los datos de sus partidos |
| 6. Competencia semanal vs amigo | User: `Carlos Mendoza`| Amigo: `Sofia Ramirez` | Semana: `43` | Los resultados de las apuestas de ambos en la semana 43 |
| 7. Mejores jugadores por liga | Liga: `Premier League`| Los 5 jugadores con mas (G+A)
| 8. Apuestas populares amigo | User: `Carlos Mendoza`; Amigo: `Sofia Ramirez` | Entidad: `Equipo`| Arsenal FC |

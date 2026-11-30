import csv
import json
import pydgraph
from collections import Counter

# ------------------------
# SCHEMA
# ------------------------
def create_schema(client):
    schema = """
    user_nombre: string @index(hash) .
    email: string @index(hash) .
    fecha_registro: datetime .
    saldo: float .
    porcentaje_victorias: float @index(float) .
    es_amigo_de: [uid] .
    registra_una: [uid] .

    pais: string @index(hash) .
    continente: string @index(hash) .
    capital: string .
    region: string @index(hash) .

    id_apuesta: string @index(hash) .
    usuario: uid .
    partido: uid @reverse .
    torneo: uid @reverse .
    tipo_apuesta: string .
    categoria: string .
    informacion_apuesta: string .
    entidad_apuesta: string @index(hash) .
    seleccion: string @index(hash) .
    cuota: float @index(float) .
    monto: float .
    ganancia: float .
    porcentaje_ganancia: float @index(float) .
    apuesta_fecha: datetime .
    semana: int @index(int) .
    estado: string @index(hash) .
    utiliza_una: uid .

    jugador_nombre: string @index(hash) .
    posicion: string @index(fulltext) .
    edad: int .
    pertenece_a: uid @reverse .
    jugador_genera: uid .

    equipo_nombre: string @index(hash) .
    juega_en_un: [uid] @reverse .
    equipo_genera: uid .
    se_enfrentan_en_un: [uid] @reverse .

    torneo_nombre: string @index(hash) .
    torneo_genera: uid .

    id_partido: string @index(hash) .
    partido_fecha: datetime .
    evento: string .
    se_disputa_en_un: uid @reverse .
    partido_genera: uid .

    goles: int @index(int) .
    asistencias: int @index(int) .
    atajadas: int @index(int) .
    victorias: int @index(int) .
    derrotas: int @index(int) .
    goles_anotados: int .
    goles_recibidos: int .
    partidos_racha_positiva: int @index(int) .

    proviene_de: uid @reverse .

    type User {
        user_nombre
        email
        fecha_registro
        saldo
        porcentaje_victorias
        es_amigo_de
        proviene_de
        registra_una
    }

    type Lugar {
        pais
        continente
        capital
        region
    }

    type Apuesta {
        id_apuesta
        usuario
        partido
        torneo
        tipo_apuesta
        categoria
        informacion_apuesta
        entidad_apuesta
        seleccion
        cuota
        monto
        ganancia
        porcentaje_ganancia
        apuesta_fecha
        semana
        estado
        utiliza_una
    }

    type Jugador {
        jugador_nombre
        posicion
        edad
        pertenece_a
        proviene_de
        jugador_genera
    }

    type Equipo {
        equipo_nombre
        proviene_de
        juega_en_un
        equipo_genera
        se_enfrentan_en_un
    }

    type Torneo {
        torneo_nombre
        proviene_de
        torneo_genera
    }

    type Partido {
        id_partido
        partido_fecha
        evento
        se_disputa_en_un
        partido_genera
    }

    type Estadisticas {
        goles
        asistencias
        atajadas
        victorias
        derrotas
        goles_anotados
        goles_recibidos
        partidos_racha_positiva
    }
    """

    client.alter(pydgraph.Operation(schema=schema))
    print("Schema creado exitosamente.")

# ------------------------
# DROP ALL
# ------------------------
def drop_all(client):
    confirm = input("Esto eliminará TODO el grafo. ¿Continuar? (s/n): ")

    if confirm.lower() == "s":
        client.alter(pydgraph.Operation(drop_all=True))
        print("Schema y datos eliminados completamente")
    else:
        print("Operación cancelada")


def query_jugador_y_similares(client, nombre_jugador: str, posicion: str):
    query = """
    query q($nombre_jugador: string, $posicion: string) {
        var(func: eq(jugador_nombre, $nombre_jugador)) @filter(has(posicion)) {
            JUGADOR_BASE as uid
        }

        jugador_seleccionado(func: uid(JUGADOR_BASE)) {
            nombre: jugador_nombre
            posicion
            edad
            pertenece_a {
                equipo: equipo_nombre
                juega_en_un {
                    liga: torneo_nombre
                }
            }
            jugador_genera {
                goles
                asistencias
                atajadas
            }
        }

        apuestas_disponibles(func: eq(seleccion, $nombre_jugador)) {
            id_apuesta
            tipo_apuesta
            informacion_apuesta
            entidad_apuesta
            seleccion
            cuota
            estado
            partido {
                id_partido
                fecha: partido_fecha
            }
            torneo {
                liga: torneo_nombre
            }
        }

        jugadores_similares(func: alloftext(posicion, $posicion), first: 5) @filter(NOT uid(JUGADOR_BASE)) {
            nombre: jugador_nombre
            posicion
            jugador_genera {
                goles
                asistencias
                atajadas
            }
            pertenece_a {
                equipo: equipo_nombre
                juega_en_un {
                    liga: torneo_nombre
                }
            }
        }
    }
    """

    variables = {
        '$nombre_jugador': nombre_jugador,
        '$posicion': posicion
    }

    res = client.txn(read_only=True).query(query, variables=variables)
    return json.loads(res.json)


def query_apuestas_por_cuota(client, min_cuota: float):
    query = """
    query q($min_cuota: float) {
        apuestas_recomendadas(
            func: ge(cuota, $min_cuota),
            orderdesc: cuota,
            first: 5
        ) {
            id_apuesta
            tipo_apuesta
            informacion_apuesta
            entidad_apuesta
            seleccion
            cuota
            porcentaje_ganancia
            estado
            
            partido {
                id_partido
                fecha: partido_fecha
                evento
            }
            
            torneo {
                liga: torneo_nombre
            }
        }
    }
    """

    variables = {
        '$min_cuota': str(min_cuota)
    }

    res = client.txn(read_only=True).query(query, variables=variables)
    return json.loads(res.json)


def query_amigos_usuario(client, nombre_usuario: str):
    query = """
    query q($nombre_usuario: string) {
        usuario_y_amigos(func: eq(user_nombre, $nombre_usuario)) {
            uid
            user_nombre
            email
            fecha_registro
            saldo
            porcentaje_victorias
            proviene_de {
                pais
                continente
                capital
                region
            }
            es_amigo_de {
                uid
                user_nombre
                email
                fecha_registro
                saldo
                porcentaje_victorias
                proviene_de {
                    pais
                    continente
                    capital
                    region
                }
            }
        }
    }
    """

    variables = {
        '$nombre_usuario': nombre_usuario
    }

    res = client.txn(read_only=True).query(query, variables=variables)
    return json.loads(res.json)


def query_ranking_usuarios_continente(client, continente: str):
    query = """
    query q($continente: string) {
        var(func: eq(continente, $continente)) {
            ~proviene_de @filter(has(porcentaje_victorias)) {
                USUARIOS_CONTINENTE as uid
            }
        }

        ranking_usuarios(func: uid(USUARIOS_CONTINENTE),orderdesc: porcentaje_victorias,first: 10) {
            username: user_nombre
            porcentaje_victorias
            proviene_de {
                pais
                continente
            }
        }
    }
    """

    variables = {
        '$continente': continente
    }

    res = client.txn(read_only=True).query(query, variables=variables)
    return json.loads(res.json)
    

def query_equipos_en_racha(client, min_partidos_racha: int):

    query = """
    query q($min_racha: int) {
        var(func: has(equipo_genera)) {
            equipo_genera @filter(ge(partidos_racha_positiva, $min_racha)) {
                RACHA as partidos_racha_positiva
            }
            RACHA_EQUIPO as max(val(RACHA))
            EQUIPOS_FILTRADOS as uid
        }

        equipos_en_racha(
            func: uid(EQUIPOS_FILTRADOS),
            orderdesc: val(RACHA_EQUIPO),
            first: 5
        ) @filter(ge(val(RACHA_EQUIPO), $min_racha)) {
            nombre: equipo_nombre
            juega_en_un {
                liga: torneo_nombre
            }
            equipo_genera {
                partidos_racha_positiva
                victorias
                derrotas
                goles_anotados
                goles_recibidos
            }
        }
    }
    """

    variables = {
        '$min_racha': str(min_partidos_racha)
    }

    res = client.txn(read_only=True).query(query, variables=variables)
    return json.loads(res.json)


def query_competencia_semanal_amigo(client, nombre_usuario: str, nombre_amigo: str, semana: int):
    query = """
    query q($usuario: string, $amigo: string, $semana: int) {
        var(func: eq(user_nombre, $usuario)) {
            USER_UID as uid
            es_amigo_de @filter(eq(user_nombre, $amigo)) {
                AMIGO_UID as uid
            }
        }

        usuario(func: uid(USER_UID)) {
            nombre: user_nombre
            apuestas_semana: registra_una @filter(eq(semana, $semana)) {
                id_apuesta
                tipo_apuesta
                informacion_apuesta
                entidad_apuesta
                seleccion
                cuota
                monto
                ganancia
                semana
                estado
            }
        }

        amigo(func: uid(AMIGO_UID)) {
            nombre: user_nombre
            apuestas_semana: registra_una @filter(eq(semana, $semana)) {
                id_apuesta
                tipo_apuesta
                informacion_apuesta
                entidad_apuesta
                seleccion
                cuota
                monto
                ganancia
                semana
                estado
            }
        }
    }
    """

    variables = {
        '$usuario': nombre_usuario,
        '$amigo': nombre_amigo,
        '$semana': str(semana)
    }

    res = client.txn(read_only=True).query(query, variables=variables)
    data = json.loads(res.json)

    for rol in ("usuario", "amigo"):
        if data.get(rol):
            perfil = data[rol][0]
            apuestas = perfil.get("apuestas_semana", [])
            total = len(apuestas)
            ganadas = sum(1 for a in apuestas if a.get("estado", "").lower() == "ganada")
            perdidas = sum(1 for a in apuestas if a.get("estado", "").lower() == "perdida")

            perfil["total_apuestas"] = total
            perfil["apuestas_ganadas"] = ganadas
            perfil["apuestas_perdidas"] = perdidas
            perfil["porcentaje_ganado"] = round((ganadas * 100.0) / total, 2) if total > 0 else 0.0
            perfil["porcentaje_perdido"] = round((perdidas * 100.0) / total, 2) if total > 0 else 0.0

    return data


def query_mejores_jugadores_liga(client, nombre_liga: str):
    query = """
    query q($liga: string) {
        var(func: eq(torneo_nombre, $liga)) {
            ~juega_en_un {
                ~pertenece_a {
                    JUGADORES_LIGA as uid
                }
            }
        }

        mejores_jugadores(func: uid(JUGADORES_LIGA)) {
            nombre: jugador_nombre
            posicion
            edad
            equipo: pertenece_a {
                nombre: equipo_nombre
            }
            estadisticas: jugador_genera {
                goles
                asistencias
            }
        }
    }
    """

    variables = {
        '$liga': nombre_liga
    }

    res = client.txn(read_only=True).query(query, variables=variables)
    data = json.loads(res.json)

    jugadores = data.get("mejores_jugadores", [])
    for jugador in jugadores:
        stats = jugador.get("estadisticas")
        # Maneja tanto dict único (uid) como lista por compatibilidad
        if isinstance(stats, list):
            stats_obj = stats[0] if stats else {}
        elif isinstance(stats, dict):
            stats_obj = stats
        else:
            stats_obj = {}

        goles = stats_obj.get("goles", 0) or 0
        asistencias = stats_obj.get("asistencias", 0) or 0
        stats_obj["total_contribuciones"] = goles + asistencias
        jugador["estadisticas"] = stats_obj

    jugadores.sort(
        key=lambda j: (
            j["estadisticas"].get("total_contribuciones", 0),
            j["estadisticas"].get("goles", 0)
        ),
        reverse=True
    )

    data["mejores_jugadores"] = jugadores[:10]
    return data


def query_apuestas_populares_amigo(client, nombre_usuario: str, nombre_amigo: str):
    query = """
    query q($usuario: string, $amigo: string) {
        usuario(func: eq(user_nombre, $usuario)) {
            nombre: user_nombre
            amigos: es_amigo_de {
                nombre: user_nombre
                porcentaje_victorias
            }
            amigo_seleccionado: es_amigo_de @filter(eq(user_nombre, $amigo)) {
                nombre: user_nombre
                apuestas: registra_una {
                    entidad_apuesta
                    seleccion
                }
            }
        }
    }
    """

    variables = {
        '$usuario': nombre_usuario,
        '$amigo': nombre_amigo
    }

    res = client.txn(read_only=True).query(query, variables=variables)
    data = json.loads(res.json)

    conteos = {
        "jugador": Counter(),
        "equipo": Counter(),
        "torneo": Counter()
    }

    usuarios = data.get("usuario", [])
    if usuarios:
        amigos_sel = usuarios[0].get("amigo_seleccionado", [])
        if amigos_sel:
            for apuesta in amigos_sel[0].get("apuestas", []):
                entidad = (apuesta.get("entidad_apuesta") or "").strip().lower()
                seleccion = apuesta.get("seleccion")
                if entidad in conteos and seleccion:
                    conteos[entidad][seleccion] += 1

    resumen = {}
    for cat in ("jugador", "equipo", "torneo"):
        top = conteos[cat].most_common(1)
        resumen[cat] = {"seleccion": top[0][0], "total_apuestas": top[0][1]} if top else None

    return {
        "amigo": nombre_amigo,
        "mas_usadas": resumen
    }
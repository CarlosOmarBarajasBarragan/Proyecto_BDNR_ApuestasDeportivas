def consultar_historial_apuestas(session, usuario, temporada):
    rows = session.execute(
        """
        SELECT nombre_apuesta, temporada, fecha_apuesta, monto_apostado,
               resultado_apuesta, ganancia_neta
        FROM apuestas_ks.Apuestas_Usuario
        WHERE name_usuario = %s AND temporada = %s
        """,
        (usuario, temporada),
    )
    return [
        {
            "nombre_apuesta": row.nombre_apuesta,
            "temporada": row.temporada,
            "fecha_apuesta": str(row.fecha_apuesta),
            "monto_apostado": row.monto_apostado,
            "resultado_apuesta": row.resultado_apuesta,
            "ganancia_neta": row.ganancia_neta,
        }
        for row in rows
    ]


def consultar_apuestas_rentables(session, usuario, temporada):
    rows = session.execute(
        """
        SELECT ganancia_neta, id_apuesta, fecha_apuesta, tipo_apuesta,
               monto_apostado, resultado_apostado, cuota
        FROM apuestas_ks.Apuestas_Rentables
        WHERE name_usuario = %s AND temporada = %s
        LIMIT 5
        """,
        (usuario, temporada),
    )
    return [
        {
            "ganancia_neta": row.ganancia_neta,
            "id_apuesta": str(row.id_apuesta),
            "fecha_apuesta": str(row.fecha_apuesta),
            "tipo_apuesta": row.tipo_apuesta,
            "monto_apostado": row.monto_apostado,
            "resultado_apostado": row.resultado_apostado,
            "cuota": row.cuota,
        }
        for row in rows
    ]


def consultar_goleadores_torneo(session, torneo, temporada):
    rows = session.execute(
        """
        SELECT goles_anotados, nombre_jugador, equipo, partidos_jugados
        FROM apuestas_ks.Goleadores_Torneo
        WHERE name_torneo = %s AND temporada = %s
        LIMIT 5
        """,
        (torneo, temporada),
    )
    return [
        {
            "goles_anotados": row.goles_anotados,
            "nombre_jugador": row.nombre_jugador,
            "equipo": row.equipo,
            "partidos_jugados": row.partidos_jugados,
        }
        for row in rows
    ]


def consultar_porteros_goleados_torneo(session, torneo, temporada):
    rows = session.execute(
        """
        SELECT goles_recibidos, nombre_jugador, equipo, partidos_jugados,
               porterias_cero
        FROM apuestas_ks.Porteros_Goleados_Torneo
        WHERE name_torneo = %s AND temporada = %s
        LIMIT 5
        """,
        (torneo, temporada),
    )
    return [
        {
            "goles_recibidos": row.goles_recibidos,
            "nombre_jugador": row.nombre_jugador,
            "equipo": row.equipo,
            "partidos_jugados": row.partidos_jugados,
            "porterias_cero": row.porterias_cero,
        }
        for row in rows
    ]


def consultar_partidos_torneo(session, torneo, temporada, jornada=None):
    if jornada is None:
        rows = session.execute(
            """
            SELECT jornada, fecha, equipo_local, equipo_visitante, marcador, estado
            FROM apuestas_ks.Partidos_Torneo
            WHERE name_torneo = %s AND temporada = %s
            """,
            (torneo, temporada),
        )
    else:
        rows = session.execute(
            """
            SELECT jornada, fecha, equipo_local, equipo_visitante, marcador, estado
            FROM apuestas_ks.Partidos_Torneo
            WHERE name_torneo = %s AND temporada = %s AND jornada = %s
            """,
            (torneo, temporada, jornada),
        )
    return [
        {
            "jornada": row.jornada,
            "fecha": str(row.fecha),
            "equipo_local": row.equipo_local,
            "equipo_visitante": row.equipo_visitante,
            "marcador": row.marcador,
            "estado": row.estado,
        }
        for row in rows
    ]


def consultar_tarjetas_equipo(session, equipo, temporada):
    rows = session.execute(
        """
        SELECT fecha, minuto, name_jugador, partido, tipo_tarjeta,
               total_amarillas, total_rojas
        FROM apuestas_ks.Tarjetas_Equipo
        WHERE name_equipo = %s AND temporada = %s
        """,
        (equipo, temporada),
    )
    return [
        {
            "fecha": str(row.fecha),
            "minuto": row.minuto,
            "name_jugador": row.name_jugador,
            "partido": row.partido,
            "tipo_tarjeta": row.tipo_tarjeta,
            "total_amarillas": row.total_amarillas,
            "total_rojas": row.total_rojas,
        }
        for row in rows
    ]


def consultar_partidos_equipo(session, equipo, torneo, temporada):
    rows = session.execute(
        """
        SELECT fecha, rival, condicion, marcador, resultado,
               victorias, empates, derrotas
        FROM apuestas_ks.Partidos_Equipo
        WHERE name_equipo = %s AND name_torneo = %s AND temporada = %s
        """,
        (equipo, torneo, temporada),
    )
    return [
        {
            "fecha": str(row.fecha),
            "rival": row.rival,
            "condicion": row.condicion,
            "marcador": row.marcador,
            "resultado": row.resultado,
            "victorias": row.victorias,
            "empates": row.empates,
            "derrotas": row.derrotas,
        }
        for row in rows
    ]


def consultar_transacciones_usuario(session, usuario, anio_actual):
    rows = session.execute(
        """
        SELECT fecha, id_transaccion, tipo, monto, metodo_pago, estado,
               saldo_resultante
        FROM apuestas_ks.Transacciones_Usuario
        WHERE name_usuario = %s AND anio_actual = %s
        """,
        (usuario, anio_actual),
    )
    return [
        {
            "fecha": str(row.fecha),
            "id_transaccion": str(row.id_transaccion),
            "tipo": row.tipo,
            "monto": row.monto,
            "metodo_pago": row.metodo_pago,
            "estado": row.estado,
            "saldo_resultante": row.saldo_resultante,
        }
        for row in rows
    ]

from datetime import date
import hashlib
import uuid


KEYSPACE = "apuestas_ks"

# Req 1
def ensure_apuestas_usuario_schema(session, keyspace=KEYSPACE):
    session.execute(
        f"""
        CREATE KEYSPACE IF NOT EXISTS {keyspace}
        WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 1}}
        """
    )
    session.set_keyspace(keyspace)
    session.execute(
        """
        CREATE TABLE IF NOT EXISTS Apuestas_Usuario (
            name_usuario text,
            temporada text,
            fecha_apuesta date,
            apuesta_id text,
            nombre_apuesta text,
            monto_apostado float,
            resultado_apuesta text,
            ganancia_neta float,
            cuota float,
            PRIMARY KEY ((name_usuario, temporada), fecha_apuesta, apuesta_id)
        ) WITH CLUSTERING ORDER BY (fecha_apuesta DESC, apuesta_id ASC)
        """
    )


def populate_apuestas_usuario(session, data_frame, keyspace=KEYSPACE):
    ensure_apuestas_usuario_schema(session, keyspace)
    statement = session.prepare(
        """
        INSERT INTO Apuestas_Usuario (
            name_usuario, temporada, fecha_apuesta, apuesta_id,
            nombre_apuesta, monto_apostado, resultado_apuesta,
            ganancia_neta, cuota
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
    )

    apuestas = data_frame[data_frame["tipo_entidad"] == "Apuesta"]
    for _, row in apuestas.iterrows():
        fecha = date.fromisoformat(str(row["fecha"]).strip())
        nombre_apuesta = (
            f"{str(row['evento']).strip()} - {str(row['pronostico']).strip()}"
        )
        session.execute(
            statement,
            (
                str(row["nombre_usuario"]).strip(),
                str(row["temporada"]).strip(),
                fecha,
                str(row["apuesta_id"]).strip(),
                nombre_apuesta,
                float(row["monto_apostado"]),
                str(row["estado_apuesta"]).strip(),
                float(row["ganancia_neta"]),
                float(row["cuota"]),
            ),
        )


# Req 2

def _crear_id_apuesta_timeuuid(apuesta_id, fecha):
    # Derive a stable timeuuid so reloading the same CSV upserts instead of duplicating rows.
    digest = hashlib.sha256(apuesta_id.encode("utf-8")).digest()
    timestamp = (
        (fecha.toordinal() - 1) * 24 * 60 * 60 * 10_000_000
        + 0x01B21DD213814000
    )
    clock_seq = int.from_bytes(digest[:2], "big") & 0x3FFF
    node = int.from_bytes(digest[2:8], "big") & 0xFFFFFFFFFFFF

    fields = (
        timestamp & 0xFFFFFFFF,
        (timestamp >> 32) & 0xFFFF,
        (timestamp >> 48) & 0x0FFF,
        (clock_seq >> 8) & 0x3F,
        clock_seq & 0xFF,
        node,
    )
    return uuid.UUID(fields=fields, version=1)


def populate_apuestas_rentables(session, data_frame, keyspace=KEYSPACE):
    session.set_keyspace(keyspace)
    session.execute(
        """
        CREATE TABLE IF NOT EXISTS Apuestas_Rentables (
            name_usuario text,
            temporada text,
            ganancia_neta float,
            id_apuesta timeuuid,
            fecha_apuesta date,
            tipo_apuesta text,
            monto_apostado float,
            resultado_apostado text,
            cuota float,
            PRIMARY KEY ((name_usuario, temporada), ganancia_neta, id_apuesta)
        ) WITH CLUSTERING ORDER BY (ganancia_neta DESC, id_apuesta ASC)
        """
    )
    statement = session.prepare(
        """
        INSERT INTO Apuestas_Rentables (
            name_usuario, temporada, ganancia_neta, id_apuesta,
            fecha_apuesta, tipo_apuesta, monto_apostado,
            resultado_apostado, cuota
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
    )

    apuestas = data_frame[data_frame["tipo_entidad"] == "Apuesta"]
    for _, row in apuestas.iterrows():
        fecha = date.fromisoformat(str(row["fecha"]).strip())
        session.execute(
            statement,
            (
                str(row["nombre_usuario"]).strip(),
                str(row["temporada"]).strip(),
                float(row["ganancia_neta"]),
                _crear_id_apuesta_timeuuid(str(row["apuesta_id"]).strip(), fecha),
                fecha,
                str(row["tipo_apuesta"]).strip(),
                float(row["monto_apostado"]),
                str(row["estado_apuesta"]).strip(),
                float(row["cuota"]),
            ),
        )






## -------------------------------------------------
# Consultas
## -------------------------------------------------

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

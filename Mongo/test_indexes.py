"""Check MongoDB compound indexes and report whether query plans use them."""

import os
import sys

from pymongo import MongoClient
from pymongo.errors import PyMongoError


INDEXES = [
    ("Estadisticas_jugador_partido", [("jugador_id", 1), ("competicion", 1)]),
    (
        "Estadisticas_jugador_partido",
        [("jugador_id", 1), ("temporada", 1), ("fecha_partido", 1)],
    ),
    ("Apuestas", [("usuario_id", 1), ("estado", 1), ("torneo", 1)]),
    ("Apuestas", [("usuario_id", 1), ("fecha", -1)]),
    (
        "Plantillas",
        [("torneo_id", 1), ("temporada", 1), ("fecha_nacimiento", -1)],
    ),
    ("Partidos", [("local.equipo_id", 1), ("visitante.equipo_id", 1)]),
    (
        "Partidos",
        [("local.equipo_id", 1), ("temporada", 1), ("fecha_partido", -1)],
    ),
    (
        "Partidos",
        [("visitante.equipo_id", 1), ("temporada", 1), ("fecha_partido", -1)],
    ),
    (
        "Tabla_posiciones",
        [
            ("torneo_id", 1),
            ("temporada", 1),
            ("puntos", -1),
            ("diferencia_goles", -1),
        ],
    ),
]


def index_name(keys):
    return "_".join(f"{field}_{direction}" for field, direction in keys)


def sample(collection, query, projection):
    document = collection.find_one(query, projection)
    if document is None:
        raise RuntimeError(
            f"No se encontraron datos de prueba en la colección {collection.name}."
        )
    return document


def stages_in(value):
    if isinstance(value, dict):
        stage = value.get("stage")
        if stage:
            yield value
        for child in value.values():
            yield from stages_in(child)
    elif isinstance(value, list):
        for child in value:
            yield from stages_in(child)


def plan_summary(explain):
    plan = explain.get("queryPlanner", {}).get("winningPlan", {})
    stages = list(stages_in(plan))
    index_names = sorted(
        {stage["indexName"] for stage in stages if stage.get("stage") == "IXSCAN"}
    )
    if index_names:
        return "IXSCAN: " + ", ".join(index_names)
    if any(stage.get("stage") == "COLLSCAN" for stage in stages):
        return "COLLSCAN (el planificador no eligió un índice)"
    return "No se identificó IXSCAN ni COLLSCAN en el plan"


def explain_find(database, collection_name, query, sort=None, hint=None):
    command = {"find": collection_name, "filter": query}
    if sort:
        command["sort"] = sort
    if hint:
        command["hint"] = hint
    return database.command(
        "explain", command, verbosity="executionStats"
    )


def main():
    uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    database_name = os.environ.get("MONGO_DB", "apuestas_db")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)

    try:
        client.admin.command("ping")
        database = client[database_name]

        print(f"MongoDB conectado: {database_name}")
        print("\nÍndices compuestos:")
        missing = []
        for collection_name, keys in INDEXES:
            key_pattern = dict(keys)
            present = any(
                dict(index["key"]) == key_pattern
                and list(index["key"].items()) == keys
                for index in database[collection_name].list_indexes()
            )
            name = index_name(keys)
            print(f"  {'OK' if present else 'FALTA'} {collection_name}: {name}")
            if not present:
                missing.append((collection_name, name))

        stats = sample(
            database.Estadisticas_jugador_partido,
            {"jugador_id": {"$exists": True}, "competicion": {"$exists": True}},
            {"jugador_id": 1, "competicion": 1, "temporada": 1},
        )
        bet = sample(
            database.Apuestas,
            {
                "usuario_id": {"$exists": True},
                "estado": {"$exists": True},
                "torneo": {"$exists": True},
            },
            {"usuario_id": 1, "estado": 1, "torneo": 1},
        )
        template = sample(
            database.Plantillas,
            {
                "torneo_id": {"$exists": True},
                "temporada": {"$exists": True},
                "fecha_nacimiento": {"$exists": True},
            },
            {"torneo_id": 1, "temporada": 1},
        )
        match = sample(
            database.Partidos,
            {
                "estado_partido": "Finalizado",
                "temporada": {"$exists": True},
                "local.equipo_id": {"$exists": True},
                "visitante.equipo_id": {"$exists": True},
            },
            {
                "local.equipo_id": 1,
                "visitante.equipo_id": 1,
                "temporada": 1,
            },
        )
        standings = sample(
            database.Tabla_posiciones,
            {"torneo_id": {"$exists": True}, "temporada": {"$exists": True}},
            {"torneo_id": 1, "temporada": 1},
        )

        probes = [
            (
                "Req. 1: goles por jugador y competición",
                "Estadisticas_jugador_partido",
                {
                    "jugador_id": stats["jugador_id"],
                    "competicion": stats["competicion"],
                },
                None,
                INDEXES[0][1],
            ),
            (
                "Req. 3: rendimiento por jugador y temporada",
                "Estadisticas_jugador_partido",
                {
                    "jugador_id": stats["jugador_id"],
                    "temporada": stats["temporada"],
                },
                {"fecha_partido": 1},
                INDEXES[1][1],
            ),
            (
                "Req. 2: apuestas del usuario por estado y torneo",
                "Apuestas",
                {
                    "usuario_id": bet["usuario_id"],
                    "estado": bet["estado"],
                    "torneo": bet["torneo"],
                },
                None,
                INDEXES[2][1],
            ),
            (
                "Req. 2: historial de apuestas ordenado por fecha",
                "Apuestas",
                {"usuario_id": bet["usuario_id"]},
                {"fecha": -1},
                INDEXES[3][1],
            ),
            (
                "Req. 4: plantilla por torneo y temporada",
                "Plantillas",
                {
                    "torneo_id": template["torneo_id"],
                    "temporada": template["temporada"],
                },
                {"fecha_nacimiento": -1},
                INDEXES[4][1],
            ),
            (
                "Req. 5: enfrentamiento entre equipos",
                "Partidos",
                {
                    "estado_partido": "Finalizado",
                    "$or": [
                        {
                            "local.equipo_id": match["local"]["equipo_id"],
                            "visitante.equipo_id": match["visitante"]["equipo_id"],
                        },
                        {
                            "local.equipo_id": match["visitante"]["equipo_id"],
                            "visitante.equipo_id": match["local"]["equipo_id"],
                        },
                    ],
                },
                {"fecha_partido": -1},
                INDEXES[5][1],
            ),
            (
                "Req. 7: partidos del equipo local por temporada",
                "Partidos",
                {
                    "local.equipo_id": match["local"]["equipo_id"],
                    "temporada": match["temporada"],
                },
                {"fecha_partido": -1},
                INDEXES[6][1],
            ),
            (
                "Req. 7: partidos del equipo visitante por temporada",
                "Partidos",
                {
                    "visitante.equipo_id": match["visitante"]["equipo_id"],
                    "temporada": match["temporada"],
                },
                {"fecha_partido": -1},
                INDEXES[7][1],
            ),
            (
                "Req. 8: posiciones por torneo y temporada",
                "Tabla_posiciones",
                {
                    "torneo_id": standings["torneo_id"],
                    "temporada": standings["temporada"],
                },
                {"puntos": -1, "diferencia_goles": -1},
                INDEXES[8][1],
            ),
        ]

        print("\nPlan natural (sin hint):")
        for label, collection_name, query, sort, _ in probes:
            result = explain_find(database, collection_name, query, sort)
            print(f"  {label}: {plan_summary(result)}")

        print("\nPrueba forzada con hint (confirma que cada índice es utilizable):")
        forced_failures = []
        for label, collection_name, query, sort, keys in probes:
            name = index_name(keys)
            result = explain_find(database, collection_name, query, sort, name)
            summary = plan_summary(result)
            passed = name in summary
            print(f"  {'OK' if passed else 'FALLO'} {label}: {summary}")
            if not passed:
                forced_failures.append((label, name, summary))

        if missing or forced_failures:
            return 1
        return 0
    except (PyMongoError, RuntimeError) as error:
        print(f"Error al comprobar índices: {error}", file=sys.stderr)
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())

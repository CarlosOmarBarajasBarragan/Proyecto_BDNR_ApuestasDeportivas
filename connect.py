from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from cassandra.cluster import Cluster
from cassandra.policies import DCAwareRoundRobinPolicy
import pydgraph


## CONEXION A MONGODB
def get_mongo_db(uri="mongodb://localhost:27017/", db_name="apuestas_db"):
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        client.server_info()
        db = client[db_name]
        print("Conectado exitosamente a MongoDB")
        return client, db
    except ConnectionFailure as e:
        print(f"Error conectando a MongoDB: {e}")
        raise e


## CONEXIÓN A CASSANDRA
def get_cassandra_session(hosts=('127.0.0.1',), port=9042):
    try:
        cluster = Cluster(
            contact_points=hosts,
            port=port,
            protocol_version=5,
            load_balancing_policy=DCAwareRoundRobinPolicy(local_dc="datacenter1"),
        )
        session = cluster.connect()
        print("Conectado exitosamente a Apache Cassandra")
        return cluster, session
    except Exception as e:
        print(f"Error conectando a Cassandra: {e}")
        raise e


def setup_mongo_indexes(db):
    # Crear índices en MongoDB para optimizar consultas según los requisitos
    db.Jugador.create_index("nombre")                 # Req 1, 3, 6
    db.Equipos.create_index("nombre")                 # Req 5, 7
    db.Torneo.create_index("nombre")                  # Req 4, 8
    db.Usuarios.create_index("email")                 # Req 2 ($or)
    db.Usuarios.create_index("nombre")                # Req 2 ($or)

    # Req 1 y 3
    db.Estadisticas_jugador_partido.create_index([("jugador_id", 1), ("competicion", 1)])
    db.Estadisticas_jugador_partido.create_index([("jugador_id", 1), ("temporada", 1), ("fecha_partido", 1)])

    # Req 2 (resumen por estado/torneo e historial ordenado por fecha)
    db.Apuestas.create_index([("usuario_id", 1), ("estado", 1), ("torneo", 1)])
    db.Apuestas.create_index([("usuario_id", 1), ("fecha", -1)])

    # Req 4
    db.Plantillas.create_index([("torneo_id", 1), ("temporada", 1), ("fecha_nacimiento", -1)])

    # Req 5
    db.Partidos.create_index([("local.equipo_id", 1), ("visitante.equipo_id", 1)])

    # Req 7 (una rama del $or por índice)
    db.Partidos.create_index([("local.equipo_id", 1), ("temporada", 1), ("fecha_partido", -1)])
    db.Partidos.create_index([("visitante.equipo_id", 1), ("temporada", 1), ("fecha_partido", -1)])

    # Req 8 (filtro + sort completo)
    db.Tabla_posiciones.create_index([("torneo_id", 1), ("temporada", 1), ("puntos", -1), ("diferencia_goles", -1)])


## CONEXIÓN A DGRAPH
def get_dgraph_client(host='localhost:9080'):
    try:
        stub = pydgraph.DgraphClientStub(host)
        client = pydgraph.DgraphClient(stub)
        print("Conectado exitosamente a Dgraph")
        return stub, client
    except Exception as e:
        print(f"Error conectando a Dgraph: {e}")
        raise e
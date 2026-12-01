import falcon

from Cassandra.client import (
    consultar_apuestas_rentables,
    consultar_goleadores_torneo,
    consultar_historial_apuestas,
    consultar_partidos_equipo,
    consultar_partidos_torneo,
    consultar_porteros_goleados_torneo,
    consultar_tarjetas_equipo,
    consultar_transacciones_usuario,
)


class CassandraApuestasResource:
    def __init__(self, session):
        self.session = session

    async def on_get(self, req, resp, req_num):
        if req_num not in ("1", "2", "3", "4", "5", "6", "7", "8"):
            raise falcon.HTTPNotFound(description="Requerimiento de Cassandra no encontrado.")

        if req_num in ("3", "4", "5"):
            torneo = req.get_param("torneo")
            temporada = req.get_param("temporada")
            if not torneo or not temporada:
                raise falcon.HTTPBadRequest(
                    description="Se requieren los parámetros torneo y temporada."
                )
            if req_num == "3":
                resp.media = consultar_goleadores_torneo(
                    self.session, torneo, temporada
                )
            elif req_num == "4":
                resp.media = consultar_porteros_goleados_torneo(
                    self.session, torneo, temporada
                )
            else:
                jornada = req.get_param("jornada")
                if jornada not in (None, ""):
                    try:
                        jornada = int(jornada)
                    except (TypeError, ValueError):
                        raise falcon.HTTPBadRequest(
                            description="El parámetro jornada debe ser un número entero."
                        )
                else:
                    jornada = None
                resp.media = consultar_partidos_torneo(
                    self.session, torneo, temporada, jornada
                )
            return

        if req_num in ("6", "7"):
            equipo = req.get_param("equipo")
            temporada = req.get_param("temporada")
            if not equipo or not temporada:
                raise falcon.HTTPBadRequest(
                    description="Se requieren los parámetros equipo y temporada."
                )
            if req_num == "6":
                resp.media = consultar_tarjetas_equipo(
                    self.session, equipo, temporada
                )
            else:
                torneo = req.get_param("torneo")
                if not torneo:
                    raise falcon.HTTPBadRequest(
                        description="Se requiere el parámetro torneo."
                    )
                resp.media = consultar_partidos_equipo(
                    self.session, equipo, torneo, temporada
                )
            return

        usuario = req.get_param("usuario")
        if not usuario:
            raise falcon.HTTPBadRequest(
                description="Se requiere el parámetro usuario."
            )
        if req_num == "8":
            anio_actual = req.get_param("anio_actual")
            if not anio_actual:
                raise falcon.HTTPBadRequest(
                    description="Se requieren los parámetros usuario y anio_actual."
                )
            resp.media = consultar_transacciones_usuario(
                self.session, usuario, anio_actual
            )
            return

        temporada = req.get_param("temporada")
        if not temporada:
            raise falcon.HTTPBadRequest(
                description="Se requieren los parámetros usuario y temporada."
            )
        if req_num == "1":
            resp.media = consultar_historial_apuestas(self.session, usuario, temporada)
        else:
            resp.media = consultar_apuestas_rentables(self.session, usuario, temporada)
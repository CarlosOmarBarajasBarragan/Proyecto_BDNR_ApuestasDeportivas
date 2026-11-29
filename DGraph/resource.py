import falcon

from DGraph.model import (
    query_apuestas_populares_amigo,
    query_apuestas_por_ganancia,
    query_competencia_semanal_amigo,
    query_equipos_en_racha,
    query_equipos_victorias_similares_region,
    query_jugador_y_similares,
    query_mejores_jugadores_liga,
    query_ranking_usuarios_continente,
)


class DgraphApuestasResource:
    ENTIDADES_APUESTAS_POPULARES = {
        "Jugador": "entidad_jugador",
        "Equipo": "entidad_equipo",
        "Torneo": "entidad_torneo",
    }

    def __init__(self, client):
        self.client = client

    @staticmethod
    def _as_list(value):
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            return [value]
        return []

    @staticmethod
    def _required(req, name):
        value = req.get_param(name)
        if value is None or not value.strip():
            raise falcon.HTTPBadRequest(
                description=f"Falta el parámetro obligatorio: {name}"
            )
        return value.strip()

    async def on_get(self, req, resp, req_num):
        if req_num == "1":
            result = query_jugador_y_similares(
                self.client,
                self._required(req, "jugador"),
                self._required(req, "posicion"),
            )

        elif req_num == "2":
            porcentaje = req.get_param("porcentaje_ganancia")
            try:
                min_porcentaje = float(porcentaje) if porcentaje else 0.0
            except ValueError as exc:
                raise falcon.HTTPBadRequest(
                    description="porcentaje_ganancia debe ser numérico."
                ) from exc

            result = query_apuestas_por_ganancia(self.client, min_porcentaje)
            apuestas = result.get("data", {}).get("apuestas_recomendadas", [])
            liga = req.get_param("liga")
            equipo = req.get_param("equipo")
            if liga:
                apuestas = [
                    apuesta for apuesta in apuestas
                    if any(
                        torneo.get("liga") == liga
                        for torneo in self._as_list(apuesta.get("torneo"))
                    )
                ]
            if equipo:
                apuestas = [
                    apuesta for apuesta in apuestas
                    if equipo in (apuesta.get("seleccion") or "")
                    or any(
                        equipo == equipo_data.get("equipo")
                        for torneo in self._as_list(apuesta.get("torneo"))
                        for equipo_data in self._as_list(torneo.get("equipos"))
                    )
                ]
            result.setdefault("data", {})["apuestas_recomendadas"] = apuestas

        elif req_num == "3":
            result = query_equipos_victorias_similares_region(
                self.client, self._required(req, "equipo")
            )

        elif req_num == "4":
            result = query_ranking_usuarios_continente(
                self.client, self._required(req, "region")
            )

        elif req_num == "5":
            min_racha = req.get_param("min_partidos_racha") or "1"
            try:
                min_racha = int(min_racha)
            except ValueError as exc:
                raise falcon.HTTPBadRequest(
                    description="min_partidos_racha debe ser un número entero."
                ) from exc
            result = query_equipos_en_racha(self.client, min_racha)

        elif req_num == "6":
            usuario = self._required(req, "usuario")
            amigo = self._required(req, "amigo")
            semana = self._required(req, "semana")
            try:
                semana = int(semana)
            except ValueError as exc:
                raise falcon.HTTPBadRequest(
                    description="semana debe ser un número entero."
                ) from exc
            if not 1 <= semana <= 52:
                raise falcon.HTTPBadRequest(
                    description="semana debe estar entre 1 y 52."
                )
            result = query_competencia_semanal_amigo(
                self.client, usuario, amigo, semana
            )

        elif req_num == "7":
            result = query_mejores_jugadores_liga(
                self.client, self._required(req, "liga")
            )

        elif req_num == "8":
            usuario = self._required(req, "usuario")
            amigo = self._required(req, "amigo")
            entidad = self._required(req, "entidad").strip().lower()
            entidad_key = self.ENTIDADES_APUESTAS_POPULARES.get(entidad.title())
            if entidad_key is None:
                raise falcon.HTTPBadRequest(
                    description="entidad debe ser Jugador, Equipo o Torneo."
                )

            result = query_apuestas_populares_amigo(self.client, usuario, amigo)
            data = result.get("data", {})
            for key in self.ENTIDADES_APUESTAS_POPULARES.values():
                if key != entidad_key:
                    data.pop(key, None)

        else:
            raise falcon.HTTPNotFound(
                description=f"Requerimiento de DGraph no encontrado: {req_num}"
            )

        resp.media = result
        resp.status = falcon.HTTP_200

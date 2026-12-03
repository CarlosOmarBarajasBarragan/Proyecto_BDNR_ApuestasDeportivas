import falcon

from DGraph.model import (
    query_apuestas_populares_amigo,
    query_apuestas_por_cuota,
    query_competencia_semanal_amigo,
    query_amigos_usuario,
    query_equipos_en_racha,
    query_jugador_y_similares,
    query_mejores_jugadores_liga,
    query_ranking_usuarios_continente,
)


class DgraphApuestasResource:
    ENTIDADES_APUESTAS_POPULARES = {
        "Jugador": "entidad_jugador",
        "Equipo": "entidad_equipo",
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

    @staticmethod
    def _formatear_lugar(lugar):
        lugares = DgraphApuestasResource._as_list(lugar)
        if not lugares:
            return None
        dato = lugares[0]
        return {
            "pais": dato.get("pais"),
            "region": dato.get("region"),
            "continente": dato.get("continente"),
            "capital": dato.get("capital"),
        }

    @classmethod
    def _formatear_amigos_usuario(cls, result):
        usuarios = cls._as_list(result.get("usuario_y_amigos"))
        if not usuarios:
            return {"usuario": None, "amigos": []}

        usuario = usuarios[0]
        amigos = []
        for amigo in cls._as_list(usuario.get("es_amigo_de")):
            amigos.append({
                "username": amigo.get("user_nombre"),
                "correo": amigo.get("email"),
                "fecha_registro": amigo.get("fecha_registro"),
                "porcentaje_victorias": amigo.get("porcentaje_victorias"),
                "ubicacion": cls._formatear_lugar(amigo.get("proviene_de")),
            })

        return {
            "usuario": {
                "username": usuario.get("user_nombre"),
                "correo": usuario.get("email"),
                "fecha_registro": usuario.get("fecha_registro"),
                "saldo": usuario.get("saldo"),
                "porcentaje_victorias": usuario.get("porcentaje_victorias"),
                "ubicacion": cls._formatear_lugar(usuario.get("proviene_de")),
            },
            "amigos": amigos,
        }

    @classmethod
    def _formatear_competencia_semanal(cls, result):
        for clave in ("usuario", "amigo"):
            perfiles = cls._as_list(result.get(clave))
            if not perfiles:
                continue

            perfil = perfiles[0]
            apuestas_legibles = []

            for indice, apuesta in enumerate(
                cls._as_list(perfil.get("apuestas_semana")),
                start=1,
            ):
                apuestas_legibles.append(
                    f"Apuesta {indice}: "
                    f"ID={apuesta.get('id_apuesta', 'N/D')} | "
                    f"Tipo={apuesta.get('tipo_apuesta', 'N/D')} | "
                    f"Informacion={apuesta.get('informacion_apuesta', 'N/D')} | "
                    f"Entidad={apuesta.get('entidad_apuesta', 'N/D')} | "
                    f"Seleccion={apuesta.get('seleccion', 'N/D')} | "
                    f"Cuota={apuesta.get('cuota', 'N/D')} | "
                    f"Monto={apuesta.get('monto', 'N/D')} | "
                    f"Ganancia={apuesta.get('ganancia', 'N/D')} | "
                    f"Semana={apuesta.get('semana', 'N/D')} | "
                    f"Estado={apuesta.get('estado', 'N/D')}"
                )

            perfil["apuestas_semana"] = "\n".join(apuestas_legibles)

        return result

    async def on_get(self, req, resp, req_num):
        if req_num == "1":
            result = query_jugador_y_similares(
                self.client,
                self._required(req, "jugador"),
                self._required(req, "posicion"),
            )

        elif req_num == "2":
            cuota = req.get_param("cuota")
            try:
                min_cuota = float(cuota) if cuota else 0.0
            except ValueError as exc:
                raise falcon.HTTPBadRequest(
                    description="cuota debe ser numérica."
                ) from exc

            result = query_apuestas_por_cuota(self.client, min_cuota)
            apuestas = result.get("data", {}).get("apuestas_recomendadas", [])
            liga = req.get_param("liga")
            equipo = (req.get_param("equipo") or "").strip()
            if liga:
                apuestas = [
                    apuesta for apuesta in apuestas
                    if any(
                        torneo.get("liga") == liga
                        for torneo in self._as_list(apuesta.get("torneo"))
                    )
                ]
            if equipo:
                equipo_normalizado = equipo.casefold()
                apuestas = [
                    apuesta for apuesta in apuestas
                    if equipo_normalizado in (
                        apuesta.get("seleccion") or ""
                    ).casefold()
                    or any(
                        equipo_normalizado == nombre_equipo.strip().casefold()
                        for partido in self._as_list(apuesta.get("partido"))
                        for nombre_equipo in (
                            partido.get("evento") or ""
                        ).split(" vs ")
                    )
                ]
            result.setdefault("data", {})["apuestas_recomendadas"] = apuestas

        elif req_num == "3":
            result = query_amigos_usuario(
                self.client, self._required(req, "usuario")
            )
            result = self._formatear_amigos_usuario(result)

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
            result = self._formatear_competencia_semanal(result)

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
                    description="entidad debe ser Jugador o Equipo."
                )

            result = query_apuestas_populares_amigo(
                self.client, usuario, amigo, entidad
            )

        else:
            raise falcon.HTTPNotFound(
                description=f"Requerimiento de DGraph no encontrado: {req_num}"
            )

        resp.media = result
        resp.status = falcon.HTTP_200

"""PENDIENTES POR ÁREA · entidad Pending de AXION."""
from __future__ import annotations

import re
import unicodedata

import pandas as pd

from . import ingest


_CAMPOS = {
    "area": ("area", "area_name", "responsible_area", "area_responsable",
             "department"),
    "tipo": ("type", "tipo", "pending_type", "tipo_pendiente"),
    "pendiente": ("pending", "pendiente", "pendiente_del_dia", "pending_day",
                  "pending_of_the_day", "pending_description", "pending_text",
                  "task", "task_name", "task_description", "title",
                  "description", "pendientes", "pending_items"),
    "proyecto": ("project", "proyecto", "project_name", "proyecto_nombre"),
    "responsable": ("responsible", "responsable", "assigned_to", "owner",
                    "assigned_user", "responsable_nombre"),
    "fecha_registro": ("registration_date", "fecha_registro", "created_date",
                       "created_at", "date_created"),
    "fecha_limite": ("deadline", "deadline_date", "due_date", "limit_date",
                     "fecha_limite", "fecha_vencimiento", "end_date"),
    "estado": ("status", "estado"),
}
_CERRADOS = {
    "aprobado", "aprobada", "archivado", "archivada", "cancelado",
    "cancelada", "completado", "completada", "cerrado", "cerrada",
    "descartado", "descartada", "done", "completed", "closed",
    "cancelled", "canceled", "finalizado", "finalizada", "realizado",
    "realizada", "resuelto", "resuelta", "resolved",
}


def _clave(valor: object) -> str:
    texto = unicodedata.normalize("NFKD", str(valor or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")


def _texto(valor: object) -> str:
    if isinstance(valor, dict):
        valor = (valor.get("name") or valor.get("label") or
                 valor.get("title") or valor.get("value") or "")
    if isinstance(valor, (list, tuple)):
        return " · ".join(filter(None, (_texto(x) for x in valor)))
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    texto = re.sub(r"<[^>]+>", " ", str(valor))
    return re.sub(r"\s+", " ", texto).strip()


def _fecha(valor: object) -> str:
    texto = _texto(valor)
    if not texto:
        return ""
    fecha = pd.to_datetime(texto, dayfirst=True, errors="coerce")
    return "" if pd.isna(fecha) else fecha.strftime("%Y-%m-%d")


def _obtener(registro: dict, campo: str) -> str:
    claves = {_clave(k): v for k, v in registro.items()}
    for alias in _CAMPOS[campo]:
        valor = _texto(claves.get(_clave(alias)))
        if valor:
            return valor
    return ""


def _abierto(fila: dict) -> bool:
    estado = _clave(fila["estado"])
    return estado not in _CERRADOS


def resumen() -> dict:
    """Pendientes abiertos de AXION, agrupados por área y ordenados por plazo."""
    df = ingest.fetch_axion_opcional("Pending", list(_CAMPOS))
    if df.empty:
        return {
            "hay": False,
            "total": 0,
            "areas": [],
            "motivo": ingest.DEGRADADAS.get(
                "Pending", "AXION no devolvió registros de Pending"),
        }

    filas = []
    for registro in df.to_dict("records"):
        fila = {campo: _obtener(registro, campo) for campo in _CAMPOS}
        fila["fecha_registro"] = _fecha(
            next((registro[k] for k in registro
                  if _clave(k) in {_clave(x) for x in _CAMPOS["fecha_registro"]}
                  and _texto(registro[k])), ""))
        fila["fecha_limite"] = _fecha(
            next((registro[k] for k in registro
                  if _clave(k) in {_clave(x) for x in _CAMPOS["fecha_limite"]}
                  and _texto(registro[k])), ""))
        fila["area"] = fila["area"] or "Sin área"
        fila["tipo"] = fila["tipo"] or "Sin tipo"
        fila["responsable"] = fila["responsable"] or "Sin responsable"
        fila["proyecto"] = fila["proyecto"] or "Sin proyecto"
        fila["estado"] = fila["estado"] or "Sin estado"
        if fila["pendiente"] and _abierto(fila):
            filas.append(fila)

    por_area: dict[str, list[dict]] = {}
    for fila in filas:
        por_area.setdefault(fila["area"], []).append(fila)
    areas = []
    for area in sorted(por_area, key=str.casefold):
        items = sorted(
            por_area[area],
            key=lambda f: (not bool(f["fecha_limite"]),
                           f["fecha_limite"] or "9999-12-31",
                           f["pendiente"].casefold()))
        areas.append({"area": area, "total": len(items), "pendientes": items})
    return {
        "hay": True,
        "total": len(filas),
        "areas": areas,
        "motivo": "",
    }

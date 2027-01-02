"""PENDIENTES POR ÁREA · entidad Pending de AXION."""
from __future__ import annotations

import json
import re
import unicodedata

import pandas as pd

from . import ingest


_CHECKLIST = ("checklist", "check_list", "checklist_items",
              "check_list_items", "checklist_tasks", "pending_checklist")
_CAMPOS = {
    "area": ("area", "area_name", "area_label", "responsible_area",
             "area_responsable", "department"),
    "tipo": ("type", "tipo", "pending_type", "tipo_pendiente"),
    "pendiente": ("pending", "pendiente", "pendiente_del_dia",
                  "pending_day", "daily_pending", "daily_task",
                  "pending_of_the_day", "pending_description",
                  "description_pending", "pending_text", "pending_item",
                  "pending_task", "task", "task_name", "task_title",
                  "task_detail", "task_description", "title", "description",
                  "details", "pendientes", "pending_items"),
    "detalle": ("detail", "details", "task_detail", "task_description",
                "description_detail", "pending_details", "observations"),
    "subpendientes": ("subpendientes", "sub_pendientes", "subpending",
                      "sub_pending", "subtasks", "sub_tasks", "subtasks_list",
                      "sub_items", "pending_subtasks", "pending_children",
                      "child_tasks", "children", *_CHECKLIST),
    "proyecto": ("project", "proyecto", "project_name", "proyecto_nombre"),
    "responsable": ("responsible", "responsable", "responsible_name",
                    "assigned_to", "owner", "assigned_user",
                    "responsable_nombre"),
    "fecha_registro": ("registration_date", "fecha_registro", "created_date",
                       "created_at", "date_created"),
    "fecha_limite": ("deadline", "deadline_date", "due_date", "limit_date",
                     "fecha_limite", "fecha_vencimiento", "end_date"),
    "estado": ("status", "estado", "pending_status", "task_status",
               "estado_pendiente"),
}
_ESTADOS_PENDIENTES = {
    "pendiente", "pendientes", "pendiente_del_dia", "pending", "abierto",
    "abierta", "open", "en_proceso", "en_curso", "en_seguimiento",
    "en_espera", "por_hacer", "no_iniciado", "asignado", "asignada",
    "in_progress", "in_process", "in_review", "to_do",
}


def _clave(valor: object) -> str:
    texto = unicodedata.normalize("NFKD", str(valor or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")


def _texto(valor: object) -> str:
    if isinstance(valor, dict):
        valor = (valor.get("name") or valor.get("label") or
                 valor.get("title") or valor.get("value") or
                 valor.get("pending") or valor.get("task") or
                 valor.get("description") or valor.get("text") or "")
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
    if re.match(r"^\d{4}-\d{2}-\d{2}", texto):
        fecha = pd.to_datetime(texto[:10], format="%Y-%m-%d", errors="coerce")
    else:
        fecha = pd.to_datetime(texto, dayfirst=True, errors="coerce")
    return "" if pd.isna(fecha) else fecha.strftime("%Y-%m-%d")


def _obtener(registro: dict, campo: str) -> str:
    claves = {_clave(k): v for k, v in registro.items()}
    for alias in _CAMPOS[campo]:
        valor = _texto(claves.get(_clave(alias)))
        if valor:
            return valor
    return ""


def _valores_anidados(registro: dict, aliases: tuple[str, ...]) -> list:
    buscadas = {_clave(alias) for alias in aliases}

    def buscar(valor: object) -> list:
        if isinstance(valor, dict):
            for clave, contenido in valor.items():
                if _clave(clave) in buscadas and contenido is not None:
                    if isinstance(contenido, float) and pd.isna(contenido):
                        continue
                    if isinstance(contenido, str) and not contenido.strip():
                        continue
                    return _lista(contenido)
            for contenido in valor.values():
                encontrados = buscar(contenido)
                if encontrados:
                    return encontrados
        elif isinstance(valor, (list, tuple)):
            for contenido in valor:
                encontrados = buscar(contenido)
                if encontrados:
                    return encontrados
        return []

    return buscar(registro)


def _lista(valor: object) -> list:
    if isinstance(valor, str):
        texto = valor.strip()
        if texto.startswith(("[", "{")):
            try:
                valor = json.loads(texto)
            except json.JSONDecodeError:
                return [valor] if texto else []
        else:
            return [valor] if texto else []
    if isinstance(valor, dict):
        for clave in ("items", "data", "results", "records", "values",
                      "subpendientes", "sub_pendientes", "subtasks",
                      "sub_tasks", "checklist", "check_list",
                      "checklist_items", "tasks", "children"):
            if clave in valor and isinstance(valor[clave], (dict, list, tuple)):
                return _lista(valor[clave])
        return [valor]
    if isinstance(valor, (list, tuple)):
        return list(valor)
    return []


def _normalizar_subpendientes(registro: dict) -> list[dict]:
    salida = []
    campos = {
        "pendiente": ("pending", "pendiente", "task", "title", "name",
                      "description", "text", "detail", "item", "content",
                      "label"),
        "estado": ("status", "estado", "state"),
        "responsable": ("responsible", "responsable", "assigned_to", "owner"),
        "fecha_limite": ("deadline", "due_date", "fecha_limite", "end_date"),
    }
    for bruto in _valores_anidados(registro, _CAMPOS["subpendientes"]):
        if not isinstance(bruto, dict):
            nombre = _texto(bruto)
            sub = {"pendiente": nombre}
        else:
            sub = {campo: _obtener_alias(bruto, aliases)
                   for campo, aliases in campos.items()}
            if not sub["estado"]:
                completado = next((bruto[k] for k in bruto
                                   if _clave(k) in {
                                       "checked", "is_checked", "completed",
                                       "is_completed", "done", "is_done",
                                       "complete", "is_complete",
                                   }), None)
                if isinstance(completado, bool):
                    sub["estado"] = (
                        "Completado" if completado else "Pendiente")
                elif isinstance(completado, str):
                    valor_marcado = _clave(completado)
                    if valor_marcado in {
                            "true", "1", "yes", "si", "checked",
                            "complete", "completed", "done"}:
                        sub["estado"] = "Completado"
                    elif valor_marcado in {
                            "false", "0", "no", "unchecked", "pending",
                            "incomplete", "todo"}:
                        sub["estado"] = "Pendiente"
            sub["fecha_limite"] = _fecha(
                _obtener_alias(bruto, campos["fecha_limite"]))
        if sub.get("pendiente"):
            salida.append({k: v for k, v in sub.items() if v})
    return salida


def _id_registro(registro: dict, aliases: tuple[str, ...]) -> str:
    claves = {_clave(k): v for k, v in registro.items()}
    for alias in aliases:
        valor = claves.get(_clave(alias))
        if valor is None:
            continue
        if not isinstance(valor, (dict, list, tuple)) and pd.isna(valor):
            continue
        if isinstance(valor, dict):
            valor = next((valor[k] for k in valor
                          if _clave(k) in {"id", "_id", "value"}), "")
        elif isinstance(valor, (list, tuple)):
            valor = valor[0] if valor else ""
            if isinstance(valor, dict):
                valor = next((valor[k] for k in valor
                              if _clave(k) in {"id", "_id", "value"}), "")
        texto = _texto(valor)
        if texto:
            return texto
    return ""


def _obtener_alias(registro: dict, aliases: tuple[str, ...]) -> str:
    claves = {_clave(k): v for k, v in registro.items()}
    for alias in aliases:
        valor = _texto(claves.get(_clave(alias)))
        if valor:
            return valor
    return ""


def _abierto(fila: dict) -> bool:
    estado = _clave(fila["estado"])
    return estado in _ESTADOS_PENDIENTES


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

    registros = df.to_dict("records")
    filas = []
    abiertos = []
    identificadores = []
    padres = []
    for registro in registros:
        fila = {campo: _obtener(registro, campo) for campo in _CAMPOS}
        fila["es_checklist"] = bool(_valores_anidados(
            registro, _CHECKLIST))
        fila["subpendientes"] = _normalizar_subpendientes(registro)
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
        identificadores.append(
            _id_registro(registro, ("id", "_id", "pending_id", "task_id")))
        padres.append(_id_registro(
            registro, ("parent_id", "parent_pending_id", "parent_task_id",
                       "pending_parent_id", "parent_pending", "parent_task",
                       "parent")))
        abierto = _abierto(fila)
        abiertos.append(abierto)
        if abierto:
            fila["pendiente"] = fila["pendiente"] or "Pendiente sin descripción"
        filas.append(fila)

    por_id = {ident: index for index, ident in enumerate(identificadores) if ident}
    hijos = set()
    for index, parent_id in enumerate(padres):
        padre = por_id.get(parent_id)
        if padre is None or padre == index:
            continue
        if not abiertos[padre]:
            continue
        hijo = filas[index]
        hijo_detalle = {
            k: v for k, v in {
                "pendiente": hijo["pendiente"] or "Subpendiente sin descripción",
                "detalle": hijo["detalle"],
                "estado": hijo["estado"],
                "responsable": hijo["responsable"],
                "fecha_limite": hijo["fecha_limite"],
            }.items() if v
        }
        filas[padre]["subpendientes"].append(hijo_detalle)
        hijos.add(index)
    filas = [fila for index, fila in enumerate(filas)
             if abiertos[index] and index not in hijos]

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

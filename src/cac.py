from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime


def _normalizar_nombre(texto: object) -> str:
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", texto.upper()).split())


def _variantes_alias_nombre(nombre: str) -> set[str]:
    tokens = _normalizar_nombre(nombre).split()
    particulas = {"DE", "DEL", "LA", "LAS", "LOS", "Y"}
    tokens = [token for token in tokens if token not in particulas]
    variantes = {nombre}
    for indice, token in enumerate(tokens):
        for otro in tokens[indice + 1:]:
            variantes.add(f"{token} {otro}")
            variantes.add(f"{otro} {token}")
    return variantes


def _mes_devengado(fecha: str, concepto: str) -> str:
    texto = _normalizar_nombre(concepto)
    def anio_valido(token: str) -> str | None:
        if re.fullmatch(r"20\d{2}", token):
            return token
        if re.fullmatch(r"\d{2}", token):
            return f"20{token}"
        return None

    meses = {
        "ENERO": 1, "ENE": 1, "FEBRERO": 2, "FEB": 2,
        "MARZO": 3, "MAR": 3, "ABRIL": 4, "ABR": 4,
        "MAYO": 5, "MAY": 5, "JUNIO": 6, "JUN": 6,
        "JULIO": 7, "JUL": 7, "AGOSTO": 8, "AGO": 8,
        "SEPTIEMBRE": 9, "SETIEMBRE": 9, "SEP": 9, "SET": 9,
        "OCTUBRE": 10, "OCT": 10, "NOVIEMBRE": 11, "NOV": 11,
        "DICIEMBRE": 12, "DIC": 12,
    }
    periodos: set[str] = set()
    tokens = texto.split()
    for indice, token in enumerate(tokens):
        if token in meses and indice + 1 < len(tokens):
            anio = anio_valido(tokens[indice + 1])
            if anio:
                periodos.add(f"{anio}-{meses[token]:02d}")
        anio = anio_valido(token)
        if anio and indice + 1 < len(tokens):
            siguiente = tokens[indice + 1]
            if siguiente.isdigit() and 1 <= int(siguiente) <= 12:
                periodos.add(f"{anio}-{int(siguiente):02d}")
        if token.isdigit() and 1 <= int(token) <= 12 and indice + 1 < len(tokens):
            anio = anio_valido(tokens[indice + 1])
            if anio:
                periodos.add(f"{anio}-{int(token):02d}")
    return next(iter(periodos)) if len(periodos) == 1 else fecha[:7]


def resumen_y_detalle_remuneraciones(
    libro: dict,
    allowlist_json: str,
) -> tuple[dict[str, float], dict[str, list[dict[str, str | float]]]]:
    if not allowlist_json.strip():
        return {}, {}
    try:
        nombres_json = json.loads(allowlist_json)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "CAC_REMUNERACIONES_ALLOWLIST debe ser un array JSON de nombres"
        ) from exc
    if not isinstance(nombres_json, list):
        raise ValueError(
            "CAC_REMUNERACIONES_ALLOWLIST debe ser un array JSON de nombres"
        )
    nombres: set[str] = set()
    for nombre in nombres_json:
        if not isinstance(nombre, str):
            raise ValueError(
                "CAC_REMUNERACIONES_ALLOWLIST solo admite nombres de texto"
            )
        normalizado = _normalizar_nombre(nombre)
        if normalizado:
            nombres.add(normalizado)
    if not nombres:
        raise ValueError("CAC_REMUNERACIONES_ALLOWLIST no contiene nombres")
    alias_personas: dict[str, set[str]] = {}
    for nombre in nombres:
        for alias in _variantes_alias_nombre(nombre):
            alias_personas.setdefault(alias, set()).add(nombre)
    aliases = {
        alias
        for alias, personas in alias_personas.items()
        if len(personas) == 1
    }
    if "error" in libro:
        return {}, {}

    filas_libro = libro.get("filas")
    if not isinstance(filas_libro, dict):
        raise ValueError("El libro de gastos no tiene el formato esperado")
    categorias = filas_libro.get("cat")
    filas = filas_libro.get("f")
    if not isinstance(categorias, list) or not isinstance(filas, list):
        raise ValueError("El detalle del libro de gastos no tiene el formato esperado")

    totales: dict[str, float] = {}
    detalles: dict[str, list[dict[str, str | float]]] = {}
    patron_remuneracion = re.compile(
        r"\b(REMUNERACION\w*|SUELDO\w*|PLANILLA|HABER\w*|HONORARIO\w*)\b"
    )
    for fila in filas:
        if not isinstance(fila, (list, tuple)) or len(fila) < 8:
            raise ValueError("Una fila del libro de gastos tiene formato inválido")
        if fila[7] != "gasto":
            continue
        indice_categoria = fila[2]
        if (not isinstance(indice_categoria, int) or indice_categoria < 0 or
                indice_categoria >= len(categorias)):
            raise ValueError("Una fila del libro tiene una categoría inválida")
        concepto = str(fila[3] or "")
        texto = _normalizar_nombre(
            str(categorias[indice_categoria] or "") + " " + concepto
        )
        if not patron_remuneracion.search(texto):
            continue
        concepto_normalizado = _normalizar_nombre(concepto)
        tokens_concepto = set(concepto_normalizado.split())
        if not any(set(alias.split()).issubset(tokens_concepto)
                   for alias in aliases):
            continue
        fecha = str(fila[0] or "")
        try:
            datetime.strptime(fecha, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError("Una remuneración autorizada no tiene fecha válida") from exc
        try:
            monto = float(fila[4] or 0)
        except (TypeError, ValueError) as exc:
            raise ValueError("Una remuneración autorizada no tiene monto válido") from exc
        mes = _mes_devengado(fecha, concepto)
        totales[mes] = totales.get(mes, 0.0) + monto
        detalles.setdefault(mes, []).append({
            "fecha": fecha,
            "concepto": concepto,
            "monto": monto,
        })
    resumen = {mes: round(monto, 2) for mes, monto in totales.items()}
    return resumen, detalles


def resumen_remuneraciones(libro: dict, allowlist_json: str) -> dict[str, float]:
    return resumen_y_detalle_remuneraciones(libro, allowlist_json)[0]

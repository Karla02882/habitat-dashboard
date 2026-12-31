import json
import math
import tempfile
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen

import pandas as pd

from src import areas
from scripts import servidor
from scripts.servidor import _validar_cambios_objetivos


class ProveedoresDetalleTests(unittest.TestCase):
    def test_returns_provider_names_without_identifiers_or_bank_fields(self) -> None:
        proveedores = pd.DataFrame([
            {"Nombre Comercial": "Constructora Sol", "ruc": "20123456789",
             "cuenta": "001-234"},
            {"Nombre Comercial": "constructora sol", "ruc": "20987654321"},
            {"Nombre Comercial": None, "ruc": "20444555666"},
            {"Nombre Comercial": "Ferretería Norte"},
        ])
        with patch.object(areas, "_log", return_value=proveedores):
            detalle = areas.detalle_proveedores()

        self.assertEqual(detalle["total"], 4)
        self.assertEqual(detalle["nombres"], ["Constructora Sol", "Ferretería Norte"])
        self.assertEqual(detalle["sin_nombre"], 1)
        self.assertNotIn("ruc", detalle)
        self.assertNotIn("cuenta", detalle)


class ObjetivosGuardadosTests(unittest.TestCase):
    def test_accepts_numeric_values_and_blank_cells(self) -> None:
        cambios = {
            "mkt1:0:0:0": 80,
            "vventas:1:0:1": 1250.25,
            "gp1:0:0:1": None,
            "gp2:0:0:1": 0,
        }

        self.assertEqual(_validar_cambios_objetivos(cambios), cambios)

    def test_rejects_invalid_cell_ids(self) -> None:
        with self.assertRaises(ValueError):
            _validar_cambios_objetivos({"<script>:0:0:0": 1})

    def test_rejects_non_numeric_and_non_finite_values(self) -> None:
        for value in (True, "100", math.inf, math.nan, 1_000_000_000_001):
            with self.subTest(value=value), self.assertRaises(ValueError):
                _validar_cambios_objetivos({"mkt1:0:0:0": value})

    def test_rejects_too_many_cells(self) -> None:
        cambios = {f"mkt{n}:0:0:0": 1 for n in range(5001)}

        with self.assertRaises(ValueError):
            _validar_cambios_objetivos(cambios)

    def test_http_endpoint_shares_and_persists_edits(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            ruta = Path(temp) / "objetivos.json"
            with patch.object(servidor, "RUTA_OBJETIVOS", return_value=ruta), \
                    patch.object(servidor, "ESCUCHA_SOLO_LOCAL", True), \
                    patch.object(servidor.ConClave, "cuentas", []):
                httpd = ThreadingHTTPServer(
                    ("127.0.0.1", 0),
                    partial(servidor.ConClave, directory=str(servidor.RAIZ)),
                )
                hilo = threading.Thread(target=httpd.serve_forever, daemon=True)
                hilo.start()
                base = f"http://127.0.0.1:{httpd.server_port}"
                try:
                    peticion = Request(
                        base + "/objetivos/guardar",
                        data=json.dumps({
                            "cambios": {
                                "vventas:1:0:1": 1250.25,
                                "gp1:0:0:1": 0,
                            }
                        }).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urlopen(peticion, timeout=3) as respuesta:
                        self.assertEqual(json.load(respuesta)["ok"], True)
                    with urlopen(base + "/objetivos", timeout=3) as respuesta:
                        datos = json.load(respuesta)
                    self.assertEqual(
                        datos["cambios"],
                        {"vventas:1:0:1": 1250.25, "gp1:0:0:1": 0},
                    )
                    self.assertTrue(ruta.exists())
                finally:
                    httpd.shutdown()
                    hilo.join(timeout=3)
                    httpd.server_close()


if __name__ == "__main__":
    unittest.main()

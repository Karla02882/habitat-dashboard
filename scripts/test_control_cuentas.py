import unittest
from datetime import datetime
from io import StringIO
from contextlib import redirect_stdout
from importlib import reload
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

from src import control_cuentas, libro_gastos, movimientos, periodo, reloj
from scripts import verificar


class ControlCuentasTests(unittest.TestCase):
    def setUp(self):
        for nombre in ("_excel_administracion", "_libro_cmac", "_banco_externo",
                       "_congelados", "_banco_al_dia"):
            p = patch.object(control_cuentas, nombre, return_value={})
            p.start()
            self.addCleanup(p.stop)

    def test_traspasos_con_signo_y_arrastre_anual(self):
        cuenta = "BCP - CORPORACION HABITAT SAC"
        datos = [
            ("2026-10-01", "Venta al detalle", "Ingreso", "venta", 158201),
            ("2026-11-19", "Movimiento entre cuentas", "Egreso", "otro", 158950),
            ("2026-11-24", "Movimiento entre cuentas", "Egreso", "otro", 12500),
            ("2026-12-30", "Movimiento entre cuentas", "Egreso", "otro", 256.49),
            ("2026-12-31", "Venta al detalle", "Ingreso", "venta", 21050),
            ("2026-12-31", "Gasto Operativo", "Egreso", "gasto", 21847.44),
            ("2027-01-01", "Movimiento entre cuentas", "Ingreso", "otro", 100),
        ]
        df = pd.DataFrame(datos, columns=[
            "fecha", "movimiento", "tipo_movimiento", "clase", "monto_n",
        ])
        df["fecha_n"] = pd.to_datetime(df["fecha"])
        df["cuenta"] = cuenta
        df["concepto"] = ""
        apertura = {cuenta: {"2026-01": 15158.33}}
        with patch.object(movimientos, "aperturas", return_value=apertura), \
                patch.object(reloj, "ahora", return_value=datetime(2027, 1, 1, 12)):
            anterior = control_cuentas.control(df, 2026)
            actual = control_cuentas.control(df, 2027, anterior)

        diciembre = anterior["cuentas"][0]["meses"][-1]
        enero = actual["cuentas"][0]["meses"][0]
        self.assertEqual(diciembre["v"], 21050)
        self.assertEqual(diciembre["s"], 21847.44)
        self.assertEqual(diciembre["tr_salida"], 256.49)
        self.assertEqual(diciembre["ax"], 855.40)
        self.assertEqual(actual["cuentas"][0]["ap"], 855.40)
        self.assertEqual(enero["tr_entrada"], 100)
        self.assertEqual(enero["ax"], 955.40)

    def test_sin_sentido_no_se_arrastra_y_no_cuenta_movimientos_futuros(self):
        df = pd.DataFrame([
            ("2026-12-30", "Movimiento entre cuentas", "", "otro", 30),
            ("2027-01-02", "Venta al detalle", "Ingreso", "venta", 20),
        ], columns=["fecha", "movimiento", "tipo_movimiento", "clase", "monto_n"])
        df["fecha_n"] = pd.to_datetime(df["fecha"])
        df["cuenta"] = "BCP"
        df["concepto"] = ""
        with patch.object(movimientos, "aperturas", return_value={"BCP": {"2026-01": 100}}), \
                patch.object(reloj, "ahora", return_value=datetime(2027, 1, 1, 12)), \
                redirect_stdout(StringIO()) as salida:
            anterior = control_cuentas.control(df, 2026)
            actual = control_cuentas.control(df, 2027, anterior)

        self.assertIn("traspasos sin tipo", salida.getvalue())
        self.assertEqual(anterior["cuentas"][0]["meses"][-1]["traspasos_sin_tipo"], 1)
        self.assertIsNone(actual["cuentas"][0]["ap"])
        self.assertEqual(actual["cuentas"][0]["meses"][0]["v"], 0)

    def test_apertura_posterior_no_se_aplica_a_enero(self):
        df = pd.DataFrame(columns=["cuenta", "concepto", "clase", "movimiento",
                                   "tipo_movimiento", "monto_n"])
        df["fecha_n"] = pd.to_datetime(pd.Series([], dtype="object"))
        with patch.object(movimientos, "aperturas", return_value={"BCP": {"2027-03": 500}}), \
                patch.object(reloj, "ahora", return_value=datetime(2027, 1, 1, 12)):
            cuenta = control_cuentas.control(df, 2027)["cuentas"][0]

        self.assertIsNone(cuenta["ap"])
        self.assertEqual(cuenta["meses"][0]["ax"], 0)

    def test_publica_2025_sin_cambiar_el_arrastre_de_2026(self):
        df = pd.DataFrame([
            ("2025-01-03", "Venta al detalle", "Ingreso", "venta", 40, "BCP"),
            ("2025-01-04", "Movimiento entre cuentas", "Egreso", "otro", 25, "BCP"),
            ("2025-01-05", "Venta al detalle", "Ingreso", "venta", 10, "BBVA"),
            ("2026-01-06", "Gasto Operativo", "Egreso", "gasto", 20, "BCP"),
        ], columns=["fecha", "movimiento", "tipo_movimiento", "clase", "monto_n", "cuenta"])
        df["fecha_n"] = pd.to_datetime(df["fecha"])
        df["concepto"] = ""
        aperturas = {"BCP": {"2025-01": 100, "2026-01": 500},
                     "BBVA": {"2025-01": 50}}
        with patch.object(movimientos, "aperturas", return_value=aperturas) as leer, \
                patch.object(reloj, "ahora", return_value=datetime(2027, 1, 1, 12)):
            publicado = control_cuentas.controles_publicables(df, 2027)

        leer.assert_called_once()
        self.assertEqual(set(publicado["anteriores"]), {"2025", "2026"})
        historia = {c["cu"]: c for c in publicado["anteriores"]["2025"]["cuentas"]}
        self.assertEqual(historia["BCP"]["meses"][0]["tr_salida"], 25)
        self.assertEqual(historia["BCP"]["meses"][0]["ax"], 115)
        self.assertEqual(historia["BCP"]["meses"][-1]["ax"], 115)
        anterior = {c["cu"]: c for c in publicado["anteriores"]["2026"]["cuentas"]}
        actual = {c["cu"]: c for c in publicado["cuentas"]}
        self.assertEqual(anterior["BCP"]["meses"][-1]["ax"], 480)
        self.assertEqual(actual["BCP"]["ap"], 480)
        self.assertIsNone(anterior["BBVA"]["ap"])
        self.assertIsNone(actual["BBVA"]["ap"])

    def test_libro_conserva_tipo_del_movimiento(self):
        df = pd.DataFrame([{
            "fecha_n": pd.Timestamp("2026-12-30"), "movimiento": "Movimiento entre cuentas",
            "tipo_movimiento": "Egreso", "cuenta": "BCP", "monto_n": 256.49,
            "concepto": "", "clase": "otro", "proyecto": "", "categoria": "",
        }])
        mapa = pd.DataFrame(columns=["proyecto", "obra_axion"])
        with patch.object(libro_gastos, "_marco", return_value=df), \
                patch.object(movimientos, "mapa_proyectos", return_value=mapa):
            libro = libro_gastos.filas()
        self.assertEqual(libro["f"][0][8], "Egreso")

    def test_verificador_separa_traspasos_y_omite_fecha_futura(self):
        cuenta = {"cu": "BCP", "ap": 100, "meses": [
            {"m": 1, "ax": 80, "e": 0, "s": 0, "n": 1,
             "tr_entrada": 0, "tr_salida": 20},
        ]}
        datos = {"publicado": "2027-01-01", "control_cuentas": {
            "anio": 2027, "cuentas": [cuenta]},
            "libro": {"filas": {"cuenta": ["BCP"], "mov": ["Movimiento entre cuentas"],
                "recortado": 0, "f": [
                    ["2027-01-01", 0, 0, "", 20, 0, 0, "otro", "Egreso"],
                    ["2027-01-02", 0, 0, "", 30, 0, 0, "otro", "Ingreso"],
                ]}}}
        with TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            (raiz / "tablero_datos.json").write_text(json.dumps(datos), encoding="utf-8")
            with patch.object(verificar, "RAIZ", raiz):
                self.assertEqual(verificar.saldo_por_cuenta_cuadra(), [])
                datos["libro"]["filas"]["recortado"] = 1
                (raiz / "tablero_datos.json").write_text(json.dumps(datos), encoding="utf-8")
                self.assertIn("recortado", verificar.saldo_por_cuenta_cuadra()[0])

    def test_anio_del_tablero_usa_hora_de_lima(self):
        anterior = periodo.ANIO
        try:
            with patch.object(reloj, "ahora", return_value=datetime(2026, 12, 31, 23, 59)):
                self.assertEqual(reload(periodo).ANIO, 2026)
        finally:
            periodo.ANIO = anterior


if __name__ == "__main__":
    unittest.main()

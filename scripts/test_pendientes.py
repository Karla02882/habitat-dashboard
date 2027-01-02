import unittest
from unittest.mock import patch

import pandas as pd

from src import pendientes


class PendientesTests(unittest.TestCase):
    def test_incluye_detalle_y_subpendientes_anidados(self):
        registros = pd.DataFrame([{
            "area": "Administración",
            "type": "Tarea",
            "pending": {
                "title": "Revisar contrato",
                "sub_tasks": [
                    {"title": "Confirmar identidad", "status": "Pendiente",
                     "responsible": "Ana", "due_date": "2027-01-05"},
                    {"title": "Solicitar firma"},
                ],
            },
            "detail": "Validar los datos del contrato",
            "status": "Pending",
        }])
        with patch.object(pendientes.ingest, "fetch_axion_opcional",
                          return_value=registros):
            resultado = pendientes.resumen()

        fila = resultado["areas"][0]["pendientes"][0]
        self.assertEqual(fila["detalle"], "Validar los datos del contrato")
        self.assertEqual(fila["subpendientes"], [
            {"pendiente": "Confirmar identidad", "estado": "Pendiente",
             "responsable": "Ana", "fecha_limite": "2027-01-05"},
            {"pendiente": "Solicitar firma"},
        ])

    def test_acepta_subpendientes_json_o_lista_de_texto(self):
        self.assertEqual(pendientes._normalizar_subpendientes(
            {"subpendientes": '["Preparar archivo", "Enviar correo"]'}),
            [{"pendiente": "Preparar archivo"}, {"pendiente": "Enviar correo"}])
        self.assertEqual(pendientes._normalizar_subpendientes(
            {"subpendientes": {"items": [{"name": "Validar pago"}]}}),
            [{"pendiente": "Validar pago"}])


if __name__ == "__main__":
    unittest.main()

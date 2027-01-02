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

    def test_incluye_items_de_checklist_anidado_y_estado_de_marcado(self):
        registros = pd.DataFrame([{
            "area": "Gerencia",
            "pending": "Pendientes del CEO",
            "checklist": {
                "active": True,
                "items": [
                    {"text": "Revisar informe", "checked": False},
                    {"title": "Aprobar presupuesto", "is_completed": True},
                ],
            },
            "status": "En seguimiento",
        }])
        with patch.object(pendientes.ingest, "fetch_axion_opcional",
                          return_value=registros):
            resultado = pendientes.resumen()

        fila = resultado["areas"][0]["pendientes"][0]
        self.assertTrue(fila["es_checklist"])
        self.assertEqual(fila["subpendientes"], [
            {"pendiente": "Revisar informe", "estado": "Pendiente"},
            {"pendiente": "Aprobar presupuesto", "estado": "Completado"},
        ])

    def test_asocia_registros_hijo_al_pendiente_padre(self):
        registros = pd.DataFrame([
            {"id": "p-1", "area": "Marketing", "pending": "Campaña",
             "status": "Pending"},
            {"id": "p-2", "parent_id": "p-1", "area": "Marketing",
             "pending": "Diseñar volante", "status": "Done"},
        ])
        with patch.object(pendientes.ingest, "fetch_axion_opcional",
                          return_value=registros):
            resultado = pendientes.resumen()

        self.assertEqual(resultado["total"], 1)
        principal = resultado["areas"][0]["pendientes"][0]
        self.assertEqual(principal["pendiente"], "Campaña")
        self.assertEqual(principal["subpendientes"], [
            {"pendiente": "Diseñar volante", "estado": "Done",
             "responsable": "Sin responsable"}
        ])


if __name__ == "__main__":
    unittest.main()

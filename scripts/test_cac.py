import json
import unittest

from src.cac import resumen_remuneraciones, resumen_y_detalle_remuneraciones


class ResumenRemuneracionesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.libro = {
            "filas": {
                "cat": ["Remuneracion", "Gasto Operativo"],
                "f": [
                    ["2026-11-02", 0, 0, "Sueldo Casey Example", 1200.25, 0, 0, "gasto"],
                    ["2026-11-03", 0, 0, "Remuneracion Casey Example", 300.75, 0, 0, "gasto"],
                    ["2026-11-04", 0, 0, "Sueldo Other Person", 900, 0, 0, "gasto"],
                    ["2026-11-05", 0, 1, "Casey Example", 100, 0, 0, "gasto"],
                    ["2026-12-01", 0, 0, "Sueldo Casey Example", 200, 0, 0, "gasto"],
                    ["2026-11-06", 0, 0, "Sueldo Casey Example", 100, 0, 0, "venta"],
                    ["2026-11-07", 0, 0, "Sueldo Jose Caso", 50, 0, 0, "gasto"],
                ],
            },
        }

    def test_sums_only_authorized_payroll_without_returning_names(self) -> None:
        resultado = resumen_remuneraciones(
            self.libro, '["Casey Example", "José Caso"]'
        )

        self.assertEqual(resultado, {"2026-11": 1551.0, "2026-12": 200.0})
        self.assertNotIn("Casey Example", str(resultado))
        self.assertNotIn("Jose Caso", str(resultado))

    def test_details_include_authorized_name_date_and_amount(self) -> None:
        resumen, detalle = resumen_y_detalle_remuneraciones(
            self.libro, '["Casey Example", "José Caso"]'
        )

        self.assertEqual(resumen, {"2026-11": 1551.0, "2026-12": 200.0})
        self.assertEqual(
            detalle["2026-11"],
            [
                {
                    "fecha": "2026-11-02",
                    "concepto": "Sueldo Casey Example",
                    "monto": 1200.25,
                },
                {
                    "fecha": "2026-11-03",
                    "concepto": "Remuneracion Casey Example",
                    "monto": 300.75,
                },
                {
                    "fecha": "2026-11-07",
                    "concepto": "Sueldo Jose Caso",
                    "monto": 50.0,
                },
            ],
        )
        self.assertNotIn("Other Person", str(detalle))

    def test_matches_abbreviated_name_and_surname_in_either_order(self) -> None:
        libro = {
            "filas": {
                "cat": ["Remuneracion"],
                "f": [
                    ["2026-11-08", 0, 0, "Sueldo Example Casey", 75, 0, 0, "gasto"],
                    ["2026-11-09", 0, 0, "Sueldo Casey", 200, 0, 0, "gasto"],
                ],
            },
        }

        resumen, detalle = resumen_y_detalle_remuneraciones(
            libro, '["Casey Elizabeth Example"]'
        )

        self.assertEqual(resumen, {"2026-11": 75.0})
        self.assertEqual(
            detalle["2026-11"][0]["concepto"],
            "Sueldo Example Casey",
        )

    def test_assigns_payroll_to_service_month_in_concept(self) -> None:
        libro = {
            "filas": {
                "cat": ["Remuneracion"],
                "f": [
                    ["2026-12-03", 0, 0, "Remuneracion Casey Example - 11/2026", 347.76, 0, 0, "gasto"],
                    ["2026-12-04", 0, 0, "Sueldo Casey Example - noviembre 2026", 500, 0, 0, "gasto"],
                    ["2026-12-05", 0, 0, "Sueldo Casey Example", 50, 0, 0, "gasto"],
                ],
            },
        }

        resumen, detalle = resumen_y_detalle_remuneraciones(
            libro, '["Casey Example"]'
        )

        self.assertEqual(resumen, {"2026-11": 847.76, "2026-12": 50.0})
        self.assertEqual(len(detalle["2026-11"]), 2)

    def test_assigns_two_digit_numeric_period_to_payroll(self) -> None:
        libro = {
            "filas": {
                "cat": ["Remuneracion"],
                "f": [
                    ["2026-12-03", 0, 0, "Sueldo Casey Example (01/26)", 100, 0, 0, "gasto"],
                ],
            },
        }

        self.assertEqual(
            resumen_remuneraciones(libro, '["Casey Example"]'),
            {"2026-01": 100.0},
        )

    def test_assigns_commercial_payroll_names_to_concept_months(self) -> None:
        nombres_autorizados = [
            "JANETH KATTY CUCIPACUSA DE LA CRUZ",
            "JOSEPH JUNIOR MOZOMBITE MENDOZA",
            "KHAREN JHUNUIT JHOSI ACOSTA BALBIN",
            "MARIA FERNANDA RAYMUNDO ALEGRE",
            "MOIXA IVANNA CRISOLOGO AGUIRRE",
            "PONCE ROBLADILLO ALISON FIORELLA",
            "ALIAGA ROSALES JORCH JAVIER",
            "CARLOS SEBASTIAN MERGE DIAZ",
            "DEYSI MARIA CHUQUILLANAQUI BEDRIÑANA",
            "KELY BEATRIZ GUERRA MALDONADO",
            "KEVIN ESTIB VELASCO LEON",
            "NATALY STEPHANIE IBARRA BAUTISTA",
            "ROSEMARY ANN SARAVIA ROMERO",
            "VALERIA ANDREA CASTRO CHILIN",
            "VICTOR PAUL CARHUAMACA POMA",
            "Manuel Angulo",
            "Liz Ramos",
            "Frank Julcarima",
            "Rodney Artica",
            "Paola Rojas",
            "Xioamara Marticorena",
            "Jhoseph Mozombite",
            "Katty Cuicapusa",
            "Joshep Mozombite",
            "Maikol Pumacahua",
            "Patrick Atao",
            "Deysi Chuquillanqui",
            "Yerson Benites",
            "Wilder Bendezu",
            "Kelly Guerra",
            "John Cordova Bendezu",
        ]
        conceptos = [
            "Remuneración 01/2026 - Manuel Angulo",
            "Remuneración 01/2026 - Liz Ramos",
            "Remuneración 01/2026 - Frank Julcarima",
            "Remuneración 01/2026 - Rodney Artica",
            "Remuneración 01/2026 - Paola Rojas",
            "Remuneración 01/2026 - Xioamara Marticorena",
            "Remuneración 01/2026 - Jhoseph Mozombite",
            "Remuneración 01/2026 - Fiorella Ponce",
            "Remuneración 01/2026 - Katty Cuicapusa",
            "Adelanto de Remuneracion 01/2026 - Katty Cuicapusa",
            "Adelanto de Remuneracion 01/2026 Joshep Mozombite",
            "Remuneracion 02/2026 - Maikol Pumacahua",
            "Remuneracion 04/2026 - Patrick Atao",
            "Remuneracion 04/2026 - Deysi Chuquillanqui",
            "Remuneracion 04/2026 - Yerson Benites",
            "Remuneracion 04/2026 - Wilder Bendezu",
            "Remuneracion 06/26 - Kelly Guerra",
            "Remuneracion 06/26 - Sebastian Merge",
            "Remuneracion 07/2026 - John Cordova Bendezu",
            "Remuneracion 08/2026 - Ivanna Crisologo",
            "Remuneracion 08/2026 - Victor Carhuamaca",
            "Remuneracion 10/26 - Kharen Acosta",
            "Remuneracion 10/26 - Valeria Castro",
        ]
        libro = {
            "filas": {
                "cat": ["Remuneracion"],
                "f": [
                    ["2026-12-01", 0, 0, concepto, 10, 0, 0, "gasto"]
                    for concepto in conceptos
                ],
            },
        }

        resumen, detalle = resumen_y_detalle_remuneraciones(
            libro, json.dumps(nombres_autorizados)
        )

        self.assertEqual(
            resumen,
            {
                "2026-01": 110.0,
                "2026-02": 10.0,
                "2026-04": 40.0,
                "2026-06": 20.0,
                "2026-07": 10.0,
                "2026-08": 20.0,
                "2026-10": 20.0,
            },
        )
        self.assertEqual(sum(map(len, detalle.values())), len(conceptos))

    def test_matches_authorized_name_tokens_with_intervening_text(self) -> None:
        libro = {
            "filas": {
                "cat": ["Remuneracion"],
                "f": [
                    ["2026-11-08", 0, 0, "Sueldo Casey - RHE - Example", 75, 0, 0, "gasto"],
                ],
            },
        }

        self.assertEqual(
            resumen_remuneraciones(libro, '["Casey Elizabeth Example"]'),
            {"2026-11": 75.0},
        )

    def test_ignores_abbreviation_shared_by_authorized_names(self) -> None:
        libro = {
            "filas": {
                "cat": ["Remuneracion"],
                "f": [
                    ["2026-11-08", 0, 0, "Sueldo Casey Example", 75, 0, 0, "gasto"],
                ],
            },
        }

        self.assertEqual(
            resumen_remuneraciones(
                libro,
                '["Casey Example Person", "Casey Example Other"]',
            ),
            {},
        )

    def test_empty_allowlist_disables_payroll(self) -> None:
        self.assertEqual(resumen_remuneraciones(self.libro, ""), {})
        self.assertEqual(
            resumen_y_detalle_remuneraciones(self.libro, ""),
            ({}, {}),
        )

    def test_malformed_allowlist_is_reported(self) -> None:
        with self.assertRaises(ValueError):
            resumen_remuneraciones(self.libro, "not json")


if __name__ == "__main__":
    unittest.main()

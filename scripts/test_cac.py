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

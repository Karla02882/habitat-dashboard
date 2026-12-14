import unittest

from src.cac import resumen_remuneraciones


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

    def test_empty_allowlist_disables_payroll(self) -> None:
        self.assertEqual(resumen_remuneraciones(self.libro, ""), {})

    def test_malformed_allowlist_is_reported(self) -> None:
        with self.assertRaises(ValueError):
            resumen_remuneraciones(self.libro, "not json")


if __name__ == "__main__":
    unittest.main()

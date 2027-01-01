import unittest

import pandas as pd

from src import areas, periodo


class OrigenDeclaradoTests(unittest.TestCase):
    def test_sin_ventas_en_el_anio_actual(self):
        ventas = pd.DataFrame({
            "date": [f"{periodo.ANIO - 1}-12-30"],
            "marketing_source": ["Facebook"],
        }, dtype="str")

        resultado = areas._origen_declarado(ventas, ventas, ventas)

        self.assertEqual(resultado.valor, 1)
        self.assertIn("0 de 0", resultado.motivo)

    def test_ventas_del_anio_con_y_sin_origen(self):
        ventas = pd.DataFrame({
            "date": [f"{periodo.ANIO}-01-01"] * 3,
            "marketing_source": ["Facebook", " ", None],
        })

        resultado = areas._origen_declarado(ventas, ventas, ventas.iloc[:1])

        self.assertEqual(resultado.valor, 1)
        self.assertIn("2 de 3", resultado.motivo)

    def test_origen_completo_en_el_anio_actual(self):
        ventas = pd.DataFrame({
            "date": [f"{periodo.ANIO}-01-01", f"{periodo.ANIO - 1}-12-30"],
            "marketing_source": ["Facebook", ""],
        })

        resultado = areas._origen_declarado(ventas, ventas, ventas.iloc[:1])

        self.assertEqual(resultado.valor, 1)
        self.assertIn("COMPLETO", resultado.motivo)
        self.assertEqual(resultado.area, "")


if __name__ == "__main__":
    unittest.main()

import os
import subprocess
import sys
import unittest


class ConfiguracionRefrescoTests(unittest.TestCase):
    def test_intervalo_configurado_y_desactivacion(self):
        for valor, esperado in (("1", 1), ("5", 5), ("0", 0)):
            with self.subTest(valor=valor):
                env = os.environ.copy()
                env["TABLERO_REFRESCO_MIN"] = valor
                resultado = subprocess.run(
                    [sys.executable, "-c",
                     "from scripts.servidor import REFRESCO_MIN; print(REFRESCO_MIN)"],
                    env=env, capture_output=True, text=True, check=True,
                )
                self.assertEqual(int(resultado.stdout.strip()), esperado)


if __name__ == "__main__":
    unittest.main()

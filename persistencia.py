import json
import os
from modelos import Expediente


class RepositorioJSON:
    """Gestiona la lectura y escritura de expedientes en un archivo JSON."""
    def __init__(self, ruta_archivo: str = "expedientes.json"):
        self.ruta_archivo = ruta_archivo

    def guardar(self, expedientes: dict[str, Expediente], contador_correlativo: int) -> None:
        datos = {
            "contador_correlativo": contador_correlativo,
            "expedientes": {
                codigo: exp.to_dict() for codigo, exp in expedientes.items()
            }
        }
        with open(self.ruta_archivo, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, indent=4, ensure_ascii=False)

    def cargar(self) -> tuple[dict[str, Expediente], int]:
        if not os.path.exists(self.ruta_archivo):
            return {}, 1

        try:
            with open(self.ruta_archivo, "r", encoding="utf-8") as archivo:
                datos = json.load(archivo)
                contador = datos.get("contador_correlativo", 1)
                expedientes_raw = datos.get("expedientes", {})
                expedientes = {
                    codigo: Expediente.from_dict(exp_data)
                    for codigo, exp_data in expedientes_raw.items()
                }
                return expedientes, contador
        except (json.JSONDecodeError, KeyError, OSError):
            return {}, 1
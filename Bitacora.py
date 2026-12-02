import os
import stat
from datetime import datetime


class RegistroBitacora:
    """Representa una entrada individual dentro de la bitácora del sistema."""
    def __init__(self, modulo: str, accion: str, detalle: str, id_expediente: str = "N/A"):
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.modulo = modulo
        self.accion = accion
        self.id_expediente = id_expediente
        self.detalle = detalle

    def formatear(self) -> str:
        return f"[{self.timestamp}] [{self.modulo}] ({self.id_expediente}) {self.accion}: {self.detalle}"


class Bitacora:
    """Gestiona los eventos de auditoría en memoria y en archivo .log protegido como solo lectura."""
    def __init__(self, archivo_log: str = "bitacora_auditoria.log"):
        self.archivo_log = archivo_log
        self.registros: list[RegistroBitacora] = []
        self.registrar("SISTEMA", "INICIO", "Sesión del sistema municipal iniciada.")

    @staticmethod
    def _establecer_solo_lectura(ruta: str, activar: bool) -> None:
        """Activa o desactiva el atributo de solo lectura en el sistema operativo."""
        if not os.path.exists(ruta):
            return
        if activar:
            # Solo permisos de lectura (Windows / Linux / macOS)
            os.chmod(ruta, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
        else:
            # Habilita escritura temporalmente para que el sistema agregue el registro
            os.chmod(ruta, stat.S_IWRITE | stat.S_IREAD)

    def registrar(self, modulo: str, accion: str, detalle: str, id_expediente: str = "N/A") -> None:
        entrada = RegistroBitacora(modulo, accion, detalle, id_expediente)
        self.registros.append(entrada)
        self._guardar_en_archivo(entrada)

    def _guardar_en_archivo(self, entrada: RegistroBitacora) -> None:
        try:
            # 1. Desbloquea temporalmente el archivo para escribir
            self._establecer_solo_lectura(self.archivo_log, activar=False)
            with open(self.archivo_log, "a", encoding="utf-8") as archivo:
                archivo.write(entrada.formatear() + "\n")
        except OSError as e:
            print(f"Advertencia: No se pudo escribir en la bitácora física ({e}).")
        finally:
            # 2. Vuelve a dejar el archivo protegido como SOLO LECTURA
            self._establecer_solo_lectura(self.archivo_log, activar=True)

    def exportar_solo_lectura(self, carpeta_destino: str = "reportes_auditoria") -> str:
        """Exporta una copia oficial de la bitácora en modo estrictamente solo lectura."""
        os.makedirs(carpeta_destino, exist_ok=True)
        marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
        ruta_exportacion = os.path.join(carpeta_destino, f"auditoria_oficial_{marca_tiempo}.txt")

        with open(ruta_exportacion, "w", encoding="utf-8") as archivo:
            archivo.write("====================================================================\n")
            archivo.write("   MUNICIPALIDAD DE LIMA - REPORTE OFICIAL DE AUDITORÍA (SOLO LECTURA)\n")
            archivo.write(f"   Fecha de emisión: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            archivo.write("====================================================================\n\n")
            for reg in self.registros:
                archivo.write(reg.formatear() + "\n")

        # Bloquear el archivo exportado para que nadie pueda modificarlo
        self._establecer_solo_lectura(ruta_exportacion, activar=True)
        return ruta_exportacion

    def obtener_historial(self) -> list[str]:
        return [reg.formatear() for reg in self.registros]
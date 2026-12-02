import os
from modelos import Establecimiento, Expediente, ValidacionError
from gestor import MesaDePartes
from Bitacora import Bitacora


class OperacionCancelada(Exception):
    """Excepción interna para abortar un flujo y volver al menú principal."""
    pass


class InterfazConsola:
    def __init__(self):
        self.bitacora = Bitacora()
        self.sistema = MesaDePartes(self.bitacora)

    @staticmethod
    def limpiar_pantalla() -> None:
        os.system("cls" if os.name == "nt" else "clear")

    @staticmethod
    def pausar() -> None:
        input("\nPresione Enter para regresar al menú...")

    @staticmethod
    def _leer_entrada(mensaje: str, permitir_cancelar: bool = True) -> str:
        valor = input(mensaje).strip()
        if permitir_cancelar and valor.upper() == "CANCELAR":
            raise OperacionCancelada("Operación cancelada por el usuario.")
        return valor

    @classmethod
    def _leer_si_no(cls, mensaje: str, permitir_cancelar: bool = True) -> bool:
        while True:
            rpta = cls._leer_entrada(mensaje, permitir_cancelar=permitir_cancelar).upper()
            if rpta in ("S", "N"):
                return rpta == "S"
            print("Error: Responda únicamente con 'S' (Sí) o 'N' (No).")

    def ejecutar(self) -> None:
        while True:
            self.limpiar_pantalla()
            print("============================================================")
            print("   MUNICIPALIDAD DE LIMA - SISTEMA DE LICENCIAS BAJO RIESGO")
            print("============================================================")
            print("1. Registrar Nueva Solicitud (Aprobación Automática)")
            print("2. Consultar Estado del Expediente")
            print("3. Ver e Imprimir Licencia Emitida (PDF)")
            print("4. Panel de Control (Simulación de Fiscalización)")
            print("5. Ver Bitácora de Auditoría")
            print("6. Salir del Sistema")
            print("============================================================")
            
            opcion = input("Seleccione una opción (1-6): ").strip()

            if opcion == "1":
                self._registrar_solicitud()
            elif opcion == "2":
                self._consultar_expediente()
            elif opcion == "3":
                self._emitir_licencia()
            elif opcion == "4":
                self._panel_fiscalizacion()
            elif opcion == "5":
                self._ver_bitacora()
            elif opcion == "6":
                self.bitacora.registrar("SISTEMA", "CIERRE", "Sesión finalizada por el usuario.")
                print("\nFinalizando el prototipo del sistema municipal. ¡Hasta pronto!")
                break
            else:
                print("\nError: Opción inválida. Marque un número del 1 al 6.")
                self.pausar()

    def _solicitar_establecimiento(self) -> Establecimiento:
        """Solicita y valida los datos del local campo por campo (permite escribir CANCELAR)."""
        while True:
            ruc = self._leer_entrada("Ingrese RUC (11 dígitos, debe empezar con 10 o 20): ")
            try:
                Establecimiento._validar_ruc(ruc)
                break
            except ValidacionError as e:
                print(f"Error: {e}")

        while True:
            dni = self._leer_entrada("Ingrese DNI del solicitante (8 dígitos): ")
            try:
                Establecimiento._validar_dni(dni)
                break
            except ValidacionError as e:
                print(f"Error: {e}")

        while True:
            razon_social = self._leer_entrada("Ingrese la Razón Social / Nombre Comercial: ")
            if razon_social:
                break
            print("Error: La Razón Social no puede estar vacía.")

        while True:
            direccion = self._leer_entrada("Ingrese la Dirección del Local: ")
            if direccion:
                break
            print("Error: La Dirección no puede estar vacía.")

        while True:
            giro = self._leer_entrada("Ingrese el Giro Comercial (ej: Bodega, Oficina, Bazar): ")
            if giro:
                break
            print("Error: El Giro Comercial no puede estar vacío.")

        while True:
            area_str = self._leer_entrada("Ingrese el Área del local en m² (Máx 100 m² para riesgo bajo): ")
            try:
                area = float(area_str)
                Establecimiento._validar_area(area)
                break
            except ValueError:
                print("Error: Ingrese un valor numérico válido para el área.")
            except ValidacionError as e:
                print(f"Error: {e}")

        return Establecimiento(ruc, dni, razon_social, direccion, giro, area)

    def _registrar_solicitud(self) -> None:
        self.limpiar_pantalla()
        print("--- REGISTRO DE NUEVA SOLICITUD ---")
        print("(Escriba 'CANCELAR' en cualquier momento para volver al menú)\n")
        
        try:
            establecimiento = self._solicitar_establecimiento()
            acepto_ddjj = self._leer_si_no("¿Declara bajo juramento que el local cumple con las condiciones de seguridad? (S/N): ")
            
            while True:
                recibo_pago = self._leer_entrada("Ingrese el número de Recibo de Pago Municipal (ej. REC-0045821, o Enter si no tiene): ")
                try:
                    Expediente._validar_formato_recibo(recibo_pago)
                    break
                except ValidacionError as e:
                    print(f"Error: {e}")

            # Resumen de verificación antes de procesar
            print("\n------------------------------------------------------------")
            print("RESUMEN DE DATOS INGRESADOS:")
            print(f"  Titular / Razón Social: {establecimiento.razon_social}")
            print(f"  RUC / DNI Solicitante:  {establecimiento.ruc} / {establecimiento.dni_solicitante}")
            print(f"  Dirección / Giro:       {establecimiento.direccion} ({establecimiento.giro})")
            print(f"  Área del Local:         {establecimiento.area} m²")
            print(f"  Declaración Jurada:     {'ACEPTADA (Sí)' if acepto_ddjj else 'NO ACEPTADA (No)'}")
            print(f"  Recibo de Pago:         {recibo_pago.upper() if recibo_pago else 'SIN RECIBO'}")
            print("------------------------------------------------------------")

            if not self._leer_si_no("¿Confirma que los datos son correctos para procesar el trámite? (S/N): "):
                raise OperacionCancelada("Registro descartado por el usuario en pantalla de confirmación.")

            expediente = self.sistema.procesar_solicitud(establecimiento, acepto_ddjj, recibo_pago)

        except OperacionCancelada as e:
            print(f"\nAviso: {e}")
            self.pausar()
            return
        except ValidacionError as e:
            print(f"\n¡SOLICITUD BLOQUEADA POR CONTROL DE DUPLICADOS!\nMotivo: {e}")
            self.pausar()
            return

        print()
        if expediente.estado_tramite == "APROBADO_AUTOMATICAMENTE":
            print("¡PROCESAMIENTO EXITOSO!")
            print("El expediente cumple las reglas de la Ley N° 28976.")
            print(f"Código Generado: {expediente.id_expediente}")
            print(f"Nro. Licencia:   {expediente.nro_licencia}")
            print(f"Estado actual:   {expediente.estado_tramite}")
        else:
            print("¡TRÁMITE RECHAZADO!")
            print("Motivo: No aceptó la DDJJ de seguridad o falta el recibo de pago.")

        self.pausar()

    def _consultar_expediente(self) -> None:
        self.limpiar_pantalla()
        print("--- CONSULTA AVANZADA DE EXPEDIENTES ---\n")
        
        if not self.sistema.listar_todos():
            print("No existen expedientes registrados en el sistema.")
            self.pausar()
            return

        termino = input("Ingrese Código (EXP-...), RUC, Razón Social (o Enter para ver todos): ")
        resultados = self.sistema.buscar_avanzado(termino=termino)

        if not resultados:
            self.bitacora.registrar("CONSULTA", "BUSQUEDA_SIN_RESULTADOS", f"Término: '{termino.strip()}'")
            print(f"\nNo se encontraron expedientes que coincidan con '{termino.strip()}'.")
        else:
            print(f"\nSe encontraron {len(resultados)} expediente(s):\n")
            for exp in resultados:
                self.bitacora.registrar("CONSULTA", "LECTURA_EXPEDIENTE", f"Consulta ({exp.estado_tramite})", exp.id_expediente)
                print("-" * 58)
                print(f"Código de Seguimiento: {exp.id_expediente}")
                print(f"RUC / Titular:         {exp.establecimiento.ruc} - {exp.establecimiento.razon_social}")
                print(f"Estado del Trámite:    {exp.estado_tramite}")
                print(f"Detalle ITSE:          {exp.detalle_itse}")
                print(f"Trazabilidad:          {' -> '.join(exp.trazabilidad)}")
            print("-" * 58)

        self.pausar()

    def _emitir_licencia(self) -> None:
        self.limpiar_pantalla()
        print("--- MÓDULO DE EMISIÓN DE DOCUMENTOS (PDF) ---\n")

        if not self.sistema.listar_todos():
            print("No existen expedientes registrados en el sistema.")
            self.pausar()
            return

        codigo = input("Ingrese el Código de Expediente (ej. EXP-2026-0001): ")
        expediente = self.sistema.buscar_expediente(codigo)

        if not expediente:
            print(f"\nNo se encontró el expediente '{codigo.strip().upper()}'.")
        else:
            try:
                certificado = expediente.obtener_certificado()
                ruta_pdf = expediente.exportar_certificado_pdf()
                self.bitacora.registrar(
                    "EMISION",
                    "CERTIFICADO_PDF_EXPORTADO",
                    f"Licencia {expediente.nro_licencia} exportada en PDF: {ruta_pdf}",
                    expediente.id_expediente
                )
                print("\n" + certificado)
                print(f"\nCertificado oficial generado en PDF:\n -> {ruta_pdf}")
            except ValidacionError as e:
                self.bitacora.registrar("EMISION", "IMPRESION_DENEGADA", str(e), expediente.id_expediente)
                print(f"\nError: {e}")

        self.pausar()

    def _panel_fiscalizacion(self) -> None:
        self.limpiar_pantalla()
        print("--- PANEL DE ADMINISTRACIÓN (MUNICIPALIDAD DE LIMA) ---")
        print("Acceso Restringido: Solo Inspectores Municipales ITSE")
        print("----------------------------------------------------------------\n")

        acceso_concedido = False
        for intento in range(1, 4):
            pin = input(f"Ingrese PIN de Inspector Municipal (Intento {intento}/3): ")
            if self.sistema.autenticar_inspector(pin):
                acceso_concedido = True
                break
            print("Error: PIN incorrecto.\n")

        if not acceso_concedido:
            print("Acceso denegado. Se ha registrado el incidente en la bitácora de auditoría.")
            self.pausar()
            return

        self.limpiar_pantalla()
        print("--- PANEL DE ADMINISTRACIÓN (MUNICIPALIDAD DE LIMA) ---")
        print("Filtro de Fiscalización Posterior Ex-Post (Cola de Inspecciones)")
        print("----------------------------------------------------------------\n")

        pendientes = self.sistema.obtener_pendientes_itse()
        if not pendientes:
            print("No hay expedientes pendientes en la cola de fiscalización.")
            self.pausar()
            return

        print("Expedientes pendientes de inspección:")
        for exp in pendientes:
            print(f" - {exp.id_expediente} | {exp.establecimiento.razon_social} | {exp.establecimiento.direccion}")

        codigo = input("\nIngrese el Código de Expediente a inspeccionar: ")
        expediente = self.sistema.buscar_expediente(codigo)

        if not expediente or expediente.estado_tramite != "APROBADO_AUTOMATICAMENTE":
            print("\nCódigo inválido o el expediente no está pendiente de inspección.")
            self.pausar()
            return

        print(f"\nInspeccionando local: {expediente.establecimiento.direccion}")
        print(f"Alerta de Plazo ITSE: {expediente.detalle_itse}")
        aprobo = self._leer_si_no("¿Aprobó la inspección técnica de seguridad física? (S/N): ", permitir_cancelar=False)

        self.sistema.registrar_resultado_itse(expediente.id_expediente, aprobo)

        if aprobo:
            self.bitacora.registrar("FISCALIZACION", "ITSE_APROBADA", "Inspección aprobada. Certificado ITSE emitido.", expediente.id_expediente)
            print("\nEstado actualizado: El trámite cerró su ciclo con éxito (CERTIFICADO ITSE EMITIDO).")
        else:
            self.bitacora.registrar("FISCALIZACION", "LICENCIA_REVOCADA", "Inspección desaprobada. Clausura temporal.", expediente.id_expediente)
            print("\nAlerta: LICENCIA REVOCADA. Se requiere clausura temporal hasta subsanar observaciones.")

        self.pausar()

    def _ver_bitacora(self) -> None:
        self.limpiar_pantalla()
        print("--- BITÁCORA DE AUDITORÍA DEL SISTEMA (PROTEGIDA SOLO LECTURA) ---")
        print(f"Archivo activo: {self.bitacora.archivo_log}")
        print("------------------------------------------------------------------\n")
        
        for linea in self.bitacora.obtener_historial():
            print(linea)

        if self._leer_si_no("\n¿Desea exportar un reporte oficial de solo lectura ahora? (S/N): ", permitir_cancelar=False):
            ruta = self.bitacora.exportar_solo_lectura()
            print(f"\nReporte exportado y bloqueado como SOLO LECTURA en:\n -> {ruta}")

        self.pausar()


if __name__ == "__main__":
    app = InterfazConsola()
    app.ejecutar()
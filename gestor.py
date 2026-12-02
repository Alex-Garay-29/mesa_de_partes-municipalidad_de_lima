from modelos import Establecimiento, Expediente, ValidacionError
from Bitacora import Bitacora
from persistencia import RepositorioJSON


class MesaDePartes:
    """Controlador principal que administra expedientes, persistencia y auditoría."""
    PIN_INSPECTOR = "2026"

    def __init__(self, bitacora: Bitacora, repositorio: RepositorioJSON | None = None):
        self.bitacora = bitacora
        self.repositorio = repositorio or RepositorioJSON()
        self.expedientes, self._contador_correlativo = self.repositorio.cargar()

        if self.expedientes:
            self.bitacora.registrar(
                modulo="SISTEMA",
                accion="CARGA_DATOS",
                detalle=f"Se cargaron {len(self.expedientes)} expediente(s) previos desde almacenamiento."
            )

    def autenticar_inspector(self, pin_ingresado: str) -> bool:
        """Verifica el PIN del inspector municipal y audita el intento en bitácora."""
        if pin_ingresado.strip() == self.PIN_INSPECTOR:
            self.bitacora.registrar(
                modulo="SEGURIDAD",
                accion="ACCESO_INSPECTOR_AUTORIZADO",
                detalle="Ingreso válido al Panel de Fiscalización Posterior."
            )
            return True
        else:
            self.bitacora.registrar(
                modulo="SEGURIDAD",
                accion="ACCESO_INSPECTOR_DENEGADO",
                detalle="Intento de acceso con PIN incorrecto al Panel de Fiscalización."
            )
            return False

    def guardar_cambios(self) -> None:
        self.repositorio.guardar(self.expedientes, self._contador_correlativo)

    def _recibo_ya_registrado(self, recibo_pago: str) -> str | None:
        recibo_normalizado = recibo_pago.strip().upper()
        if not recibo_normalizado:
            return None
        for exp in self.expedientes.values():
            if exp.recibo_pago.strip().upper() == recibo_normalizado:
                return exp.id_expediente
        return None

    def _local_tiene_licencia_vigente(self, ruc: str, direccion: str) -> str | None:
        dir_normalizada = " ".join(direccion.strip().lower().split())
        for exp in self.expedientes.values():
            if exp.estado_tramite in ("APROBADO_AUTOMATICAMENTE", "FINALIZADO_CON_ITSE"):
                dir_exp = " ".join(exp.establecimiento.direccion.strip().lower().split())
                if exp.establecimiento.ruc == ruc and dir_exp == dir_normalizada:
                    return exp.id_expediente
        return None

    def procesar_solicitud(self, establecimiento: Establecimiento, acepto_ddjj: bool, recibo_pago: str) -> Expediente:
        exp_recibo = self._recibo_ya_registrado(recibo_pago)
        if exp_recibo:
            self.bitacora.registrar(
                modulo="REGISTRO",
                accion="INTENTO_DUPLICADO_RECIBO",
                detalle=f"Recibo '{recibo_pago.strip()}' ya usado en {exp_recibo} (RUC {establecimiento.ruc})"
            )
            raise ValidacionError(f"El recibo de pago '{recibo_pago.strip()}' ya fue utilizado en el expediente {exp_recibo}.")

        exp_local = self._local_tiene_licencia_vigente(establecimiento.ruc, establecimiento.direccion)
        if exp_local:
            self.bitacora.registrar(
                modulo="REGISTRO",
                accion="INTENTO_DUPLICADO_LOCAL",
                detalle=f"RUC {establecimiento.ruc} en '{establecimiento.direccion}' ya posee licencia vigente ({exp_local})"
            )
            raise ValidacionError(f"Este RUC y dirección ya cuentan con una licencia vigente en el expediente {exp_local}.")

        expediente = Expediente(
            correlativo=self._contador_correlativo,
            establecimiento=establecimiento,
            acepto_ddjj=acepto_ddjj,
            recibo_pago=recibo_pago
        )
        if expediente.estado_tramite == "APROBADO_AUTOMATICAMENTE" and expediente.id_expediente:
            self.expedientes[expediente.id_expediente] = expediente
            self._contador_correlativo += 1
            self.guardar_cambios()
            self.bitacora.registrar(
                modulo="REGISTRO",
                accion="APROBACION_AUTOMATICA",
                detalle=f"RUC {establecimiento.ruc} - {establecimiento.razon_social} | Licencia: {expediente.nro_licencia}",
                id_expediente=expediente.id_expediente
            )
        else:
            motivo = "No aceptó DDJJ" if not acepto_ddjj else "Falta recibo de pago"
            self.bitacora.registrar(
                modulo="REGISTRO",
                accion="TRAMITE_RECHAZADO",
                detalle=f"RUC {establecimiento.ruc} ({establecimiento.razon_social}) - Motivo: {motivo}"
            )
        return expediente

    def registrar_resultado_itse(self, id_expediente: str, aprobo: bool) -> Expediente:
        expediente = self.buscar_expediente(id_expediente)
        if not expediente:
            raise ValueError("Expediente no encontrado.")
        
        expediente.registrar_fiscalizacion(aprobo_itse=aprobo)
        self.guardar_cambios()
        return expediente

    def buscar_expediente(self, id_expediente: str) -> Expediente | None:
        return self.expedientes.get(id_expediente.strip().upper())

    def buscar_avanzado(self, termino: str = "", estado: str = "TODOS") -> list[Expediente]:
        termino = termino.strip().lower()
        resultados = []
        for exp in self.expedientes.values():
            if estado != "TODOS" and exp.estado_tramite != estado:
                continue
            if not termino:
                resultados.append(exp)
                continue
            coincide_codigo = exp.id_expediente and termino in exp.id_expediente.lower()
            coincide_ruc = termino in exp.establecimiento.ruc
            coincide_nombre = termino in exp.establecimiento.razon_social.lower()
            if coincide_codigo or coincide_ruc or coincide_nombre:
                resultados.append(exp)
        return resultados

    def obtener_pendientes_itse(self) -> list[Expediente]:
        return [
            exp for exp in self.expedientes.values()
            if exp.estado_tramite == "APROBADO_AUTOMATICAMENTE"
        ]

    def listar_todos(self) -> list[Expediente]:
        return list(self.expedientes.values())
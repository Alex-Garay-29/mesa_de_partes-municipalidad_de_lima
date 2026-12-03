import os
import stat
import re
from datetime import datetime
try:
    from fpdf import FPDF
except ImportError as exc:
    raise ImportError(
        "Falta la librería 'fpdf2' necesaria para generar los certificados en PDF.\n"
        "Instálala ejecutando en la terminal: pip install fpdf2"
    ) from exc


class ValidacionError(Exception):
    """Excepción personalizada para errores de validación de reglas de negocio."""
    pass


class Establecimiento:
    def __init__(self, ruc: str, dni_solicitante: str, razon_social: str, direccion: str, giro: str, area: float):
        self.ruc = self._validar_ruc(ruc)
        self.dni_solicitante = self._validar_dni(dni_solicitante)
        self.razon_social = self._validar_texto_obligatorio(razon_social, "Razón Social")
        self.direccion = self._validar_texto_obligatorio(direccion, "Dirección")
        self.giro = self._validar_texto_obligatorio(giro, "Giro Comercial")
        self.area = self._validar_area(area)

    @staticmethod
    def _validar_texto_obligatorio(valor: str, campo: str) -> str:
        texto = valor.strip()
        if not texto:
            raise ValidacionError(f"El campo '{campo}' no puede estar vacío.")
        return texto

    @staticmethod
    def _validar_ruc(ruc: str) -> str:
        ruc = ruc.strip()
        if len(ruc) == 11 and ruc.isdigit() and ruc.startswith(("10", "20")):
            return ruc
        raise ValidacionError("El RUC debe tener 11 dígitos numéricos y empezar con '10' o '20'.")

    @staticmethod
    def _validar_dni(dni: str) -> str:
        dni = dni.strip()
        if len(dni) == 8 and dni.isdigit():
            return dni
        raise ValidacionError("El DNI debe tener exactamente 8 dígitos numéricos.")

    @staticmethod
    def _validar_area(area: float) -> float:
        if 0 < area <= 100:
            return area
        raise ValidacionError("El área debe ser mayor a 0 y máximo 100 m² para Riesgo Bajo.")

    def to_dict(self) -> dict:
        return {
            "ruc": self.ruc,
            "dni_solicitante": self.dni_solicitante,
            "razon_social": self.razon_social,
            "direccion": self.direccion,
            "giro": self.giro,
            "area": self.area
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Establecimiento":
        return cls(
            ruc=data["ruc"],
            dni_solicitante=data["dni_solicitante"],
            razon_social=data["razon_social"],
            direccion=data["direccion"],
            giro=data["giro"],
            area=data["area"]
        )


class Expediente:
    def __init__(self, correlativo: int, establecimiento: Establecimiento, acepto_ddjj: bool, recibo_pago: str, cargar_desde_db: bool = False):
        self.establecimiento = establecimiento
        self.acepto_ddjj = acepto_ddjj
        self.recibo_pago = recibo_pago.strip()
        self.fecha_registro = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        self.id_expediente: str | None = None
        self.nro_licencia: str | None = None
        self.estado_tramite: str = "EN_EVALUACION"
        self.detalle_itse: str = ""
        self.trazabilidad: list[str] = [f"Recibido ({self.fecha_registro})"]

        if not cargar_desde_db:
            self._evaluar_aprobacion_automatica(correlativo)
    @staticmethod
    def _validar_formato_recibo(recibo: str) -> str:
            """Permite vacío (para evaluar rechazo por falta de pago) o formato válido REC-XXXX."""
            recibo = recibo.strip().upper()
            if recibo == "":
                return ""
            if not re.match(r"^REC-[A-Z0-9]{4,12}$", recibo):
                raise ValidacionError(
                    "Formato de recibo inválido. Debe iniciar con 'REC-' seguido de 4 a 12 dígitos/letras (ej. REC-0045821)."
                )
            return recibo

    def _evaluar_aprobacion_automatica(self, correlativo: int) -> None:
        self.trazabilidad.append("Evaluado")
        if self.acepto_ddjj and self.recibo_pago != "":
            self.id_expediente = f"EXP-2026-{correlativo:04d}"
            self.nro_licencia = f"LIC-AUTOMATICA-{correlativo:05d}"
            self.estado_tramite = "APROBADO_AUTOMATICAMENTE"
            self.detalle_itse = "Programada dentro de los próximos 9 días hábiles."
            self.trazabilidad.append("Emitido")
        else:
            self.estado_tramite = "RECHAZADO"
            self.detalle_itse = "No aplica (Trámite rechazado por falta de DDJJ o recibo)."

    def registrar_fiscalizacion(self, aprobo_itse: bool) -> None:
        if self.estado_tramite != "APROBADO_AUTOMATICAMENTE":
            raise ValidacionError("Este expediente no está pendiente de fiscalización.")

        if aprobo_itse:
            self.estado_tramite = "FINALIZADO_CON_ITSE"
            self.detalle_itse = "CERTIFICADO ITSE EMITIDO (Válido por 2 años)"
            self.trazabilidad.append("ITSE Aprobada")
        else:
            self.estado_tramite = "LICENCIA_REVOCADA"
            self.detalle_itse = "RECHAZADO - SE REQUIERE CLAUSURA TEMPORAL"
            self.trazabilidad.append("Licencia Revocada por ITSE")

    def puede_imprimir_licencia(self) -> bool:
        return self.estado_tramite in ("APROBADO_AUTOMATICAMENTE", "FINALIZADO_CON_ITSE")

    def obtener_certificado(self) -> str:
        """Devuelve la vista previa en texto para la consola."""
        if not self.puede_imprimir_licencia():
            raise ValidacionError("No cuenta con una licencia vigente/aprobada para su impresión.")

        est = self.establecimiento
        return (
            "==========================================================\n"
            "         CERTIFICADO DE LICENCIA DE FUNCIONAMIENTO        \n"
            "==========================================================\n"
            f" LICENCIA NRO:  {self.nro_licencia}\n"
            f" EXPEDIENTE:    {self.id_expediente}\n"
            f" TITULAR:       {est.razon_social}\n"
            f" RUC:           {est.ruc}\n"
            f" DIRECCIÓN:     {est.direccion}\n"
            f" GIRO:          {est.giro}\n"
            f" ÁREA:          {est.area} m²\n"
            "----------------------------------------------------------\n"
            f" ESTADO ACTUAL: {self.estado_tramite}\n"
            " VIGENCIA:      INDETERMINADA\n"
            " FIRMA DIGITAL: MUNICIPALIDAD DE LIMA - PERÚ\n"
            "==========================================================\n"
            " Nota: Sujeto a Fiscalización Posterior (ITSE)."
        )

    def exportar_certificado_pdf(self, carpeta_destino: str = "certificados_emitidos") -> str:
        """Genera y exporta el Certificado oficial en formato PDF protegido de solo lectura."""
        if not self.puede_imprimir_licencia():
            raise ValidacionError("No cuenta con una licencia vigente/aprobada para su exportación.")

        base_dir = os.path.dirname(os.path.abspath(__file__))
        ruta_carpeta = os.path.join(base_dir, carpeta_destino)
        os.makedirs(ruta_carpeta, exist_ok=True)

        ruta_pdf = os.path.join(ruta_carpeta, f"{self.nro_licencia}.pdf")
        if os.path.exists(ruta_pdf):
            try:
                os.chmod(ruta_pdf, stat.S_IWRITE)
            except OSError:
                pass

        est = self.establecimiento
        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.add_page()

        # Marco decorativo institucional
        pdf.set_draw_color(20, 60, 110)
        pdf.set_line_width(1.2)
        pdf.rect(10, 10, 190, 277)
        pdf.set_line_width(0.3)
        pdf.rect(13, 13, 184, 271)

        # Encabezado Municipal
        pdf.set_y(22)
        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(20, 60, 110)
        pdf.cell(0, 8, "MUNICIPALIDAD METROPOLITANA DE LIMA", align="C", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(0, 6, "Gerencia de Desarrollo Económico - Subgerencia de Autorizaciones Comerciales", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(6)

        # Título del Certificado
        pdf.set_fill_color(20, 60, 110)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 12, "CERTIFICADO DE LICENCIA DE FUNCIONAMIENTO", fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, f"N° {self.nro_licencia}", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6, f"Expediente N°: {self.id_expediente}  |  Nivel de Riesgo: BAJO (Aprobación Automática)", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(8)

        # Texto legal introductorio
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(
            0, 6,
            "De conformidad con lo establecido en el Texto Único Ordenado de la Ley N° 28976, "
            "Ley Marco de Licencia de Funcionamiento, se otorga la presente autorización municipal a favor de:"
        )
        pdf.ln(6)

        # Tabla de datos del establecimiento
        datos_tabla = [
            ("TITULAR / RAZÓN SOCIAL:", est.razon_social),
            ("NÚMERO DE RUC:", est.ruc),
            ("DNI DEL SOLICITANTE:", est.dni_solicitante),
            ("DIRECCIÓN DEL LOCAL:", est.direccion),
            ("GIRO AUTORIZADO:", est.giro),
            ("ÁREA DEL ESTABLECIMIENTO:", f"{est.area} m²"),
            ("ESTADO DEL TRÁMITE:", self.estado_tramite),
            ("FECHA DE EMISIÓN:", self.fecha_registro),
            ("VIGENCIA:", "INDETERMINADA")
        ]

        for etiqueta, valor in datos_tabla:
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_fill_color(240, 244, 248)
            pdf.cell(65, 9, f"  {etiqueta}", border=1, fill=True)
            pdf.set_font("Helvetica", "", 10)
            pdf.cell(0, 9, f"  {valor}", border=1, new_x="LMARGIN", new_y="NEXT")

        pdf.ln(10)

        # Nota de Fiscalización Posterior (ITSE)
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(60, 60, 60)
        pdf.multi_cell(
            0, 5,
            "NOTA IMPORTANTE: Esta licencia se otorga bajo presunción de veracidad de la Declaración Jurada "
            "de Condiciones de Seguridad y se encuentra sujeta a Inspección Técnica de Seguridad en Edificaciones "
            "(ITSE) posterior dentro de los plazos establecidos por ley."
        )
        pdf.ln(18)

        # Bloque de Firma Digital
        pdf.set_draw_color(20, 60, 110)
        pdf.set_fill_color(245, 248, 252)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(20, 60, 110)
        pdf.cell(0, 8, "FIRMADO DIGITALMENTE POR:", align="C", border="LTR", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(40, 40, 40)
        pdf.cell(0, 6, "MESA DE PARTES DIGITAL - MUNICIPALIDAD DE LIMA - PERÚ", align="C", border="LR", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 6, f"Código de Verificación: {self.id_expediente}-{est.ruc}", align="C", border="LBR", fill=True, new_x="LMARGIN", new_y="NEXT")

        pdf.output(ruta_pdf)

        try:
            os.chmod(ruta_pdf, stat.S_IREAD)
        except OSError:
            pass

        return ruta_pdf

    def to_dict(self) -> dict:
        return {
            "establecimiento": self.establecimiento.to_dict(),
            "acepto_ddjj": self.acepto_ddjj,
            "recibo_pago": self.recibo_pago,
            "fecha_registro": self.fecha_registro,
            "id_expediente": self.id_expediente,
            "nro_licencia": self.nro_licencia,
            "estado_tramite": self.estado_tramite,
            "detalle_itse": self.detalle_itse,
            "trazabilidad": self.trazabilidad
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Expediente":
        est = Establecimiento.from_dict(data["establecimiento"])
        exp = cls(
            correlativo=0,
            establecimiento=est,
            acepto_ddjj=data["acepto_ddjj"],
            recibo_pago=data["recibo_pago"],
            cargar_desde_db=True
        )
        exp.fecha_registro = data["fecha_registro"]
        exp.id_expediente = data["id_expediente"]
        exp.nro_licencia = data["nro_licencia"]
        exp.estado_tramite = data["estado_tramite"]
        exp.detalle_itse = data["detalle_itse"]
        exp.trazabilidad = data["trazabilidad"]
        return exp
   
# Mesa de Partes Digital - Municipalidad de Lima
**Prototipo de Trámite de Licencia de Funcionamiento de Riesgo Bajo con Aprobación Automática**

Sistema desarrollado en Python bajo el paradigma de Programación Orientada a Objetos (POO) que digitaliza y automatiza la recepción, validación, emisión de certificados en PDF, fiscalización posterior (ITSE) y auditoría de licencias de funcionamiento de riesgo bajo (hasta $100\text{ m}^2$), conforme al TUO de la Ley N.° 28976 y la Ley N.° 31170.

---

## Arquitectura del Proyecto

El código está organizado de forma modular separando responsabilidades:

* **`modelos.py`**: Define las entidades `Establecimiento` y `Expediente`, las validaciones de negocio (RUC, DNI, área máxima, formato de recibo), la máquina de estados del trámite y la generación de certificados oficiales en PDF.
* **`gestor.py`**: Implementa el controlador `MesaDePartes`, encargado de gestionar múltiples expedientes, evitar duplicidad de recibos o locales vigentes, realizar búsquedas avanzadas, asignar correlativos secuenciales (`EXP-2026-XXXX`) y autenticar el acceso de inspectores mediante PIN.
* **`persistencia.py`**: Contiene `RepositorioJSON` para almacenar y recuperar los expedientes y el contador correlativo en `expedientes.json`.
* **`Bitacora.py`**: Registra cada evento del sistema con fecha y hora en `bitacora_auditoria.log` (protegido como solo lectura) y permite exportar reportes oficiales de auditoría.
* **`main.py`**: Interfaz de consola interactiva con confirmación previa de datos, opción de cancelación (`CANCELAR`) y acceso a todos los módulos.
* **`test_mesa_partes.py`**: Suite de pruebas unitarias automatizadas (`unittest`) que valida los casos de prueba y reglas del negocio.

## Autores
* Garay Acuña, Alexander
* Aranda Villoslada, Fabián Ibrahim
* Yupan Escobar, Oscar Miguel
* **Curso:** Fundamentos de Programación (CIIN1205P) - Universidad Privada del Norte (UPN), 2026.
---
## Instalación y Ejecución

> **⚠️ Requisito indispensable (`fpdf2`):** Este sistema utiliza la librería **`fpdf2`** para generar los certificados oficiales de licencia en formato PDF. Si utilizas un entorno virtual (`.venv`), asegúrate de activarlo antes de instalar las dependencias.

1. **Clonar el repositorio:**
   ```bash
   git clone [https://github.com/Alex-Garay-29/mesa_de_partes-municipalidad_de_lima.git](https://github.com/Alex-Garay-29/mesa_de_partes-municipalidad_de_lima.git)
   cd mesa_de_partes-municipalidad_de_lima


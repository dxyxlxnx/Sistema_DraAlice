# Explicación Técnica y Funcional del Sistema — Consultorio de la Dra. Alice

## 1. Propósito y Contexto del Sistema

El **Sistema de Información para la Gestión Administrativa, Análisis de Datos y Procesamiento de Imágenes Médicas** está diseñado específicamente para el consultorio de **Neumonología de la Dra. Alice**.

El diseño responde a cuatro restricciones reales levantadas en el estudio preliminar:
1. **Entorno offline-first:** La inestabilidad eléctrica y de internet impide depender de plataformas puramente en la nube. El sistema opera 100% de manera local, listo para respaldar/sincronizar cuando haya conexión.
2. **Hardware ligero:** Debe ejecutarse fluidamente en la laptop personal de la doctora (Windows 10) y también en entornos Linux (Pop!_OS / Ubuntu) de desarrollo.
3. **Usabilidad (bajo manejo técnico):** La doctora opera el consultorio sin personal fijo de apoyo, por lo que la interfaz prioriza claridad visual, flujos secuenciales, botones grandes y baja carga cognitiva.
4. **Cumplimiento normativo:** Control de acceso por roles/permisos, custodia de historias clínicas, exportación médica controlada y preservación de datos por estados clínicos (`ACTIVO`, `RECUPERADO`, `DESHABILITADO`).

---

## 2. Justificación de Tecnologías, Dependencias y Herramientas

| Tecnología / Dependencia | Versión | Por qué se eligió y qué problema resuelve |
| :--- | :--- | :--- |
| **Python** | 3.12+ | Lenguaje único para interfaz, lógica de negocio, procesamiento de imágenes y futura integración con SQLite, FastAPI e IA. Reduce la complejidad de mantenimiento. |
| **CustomTkinter** | `6.0.0` | Framework gráfico de escritorio nativo, liviano y moderno sobre Tkinter. Consume pocos recursos de RAM/CPU frente a aplicaciones Electron/navegador y funciona 100% offline. |
| **Pillow (PIL)** | `13.0.0` | Cumple tres funciones críticas sin añadir dependencias pesadas: (1) generación de íconos vectoriales nítidos en `CTkImage` (evitando fallos de emojis de Tk en Linux), (2) procesamiento diagnóstico no destructivo de placas Rx (zoom, brillo, contraste, negativo, rotación) y (3) convertidor ligero de formatos (`WEBP` / `JPEG` / `PNG`) para reducir hasta un 85% el espacio en disco. |
| **fpdf2** | `2.9.0` | Generación de documentos **PDF profesionales** en Python puro, 100% offline y multiplataforma (sin depender de LibreOffice, LaTeX ni navegadores). Permite replicar la estructura clínica de `INFORME MEDICO DE NEUMONOLOGIA.docx`. |
| **Librería estándar (`pathlib`, `platform`, `calendar`, `datetime`)** | Nativa | Garantiza portabilidad real entre **Windows y Linux**: rutas absolutas independientes del directorio de ejecución (`BASE_DIR`), detección automática de fuente del sistema (`Segoe UI` en Windows, `Ubuntu` en Linux) y manejo exacto de fechas y cálculo de edad. |

---

## 3. Decisiones de Arquitectura y Buenas Prácticas

### 3.1 Arquitectura Modular por Capas
El frontend en `doctors-office-project-UI/` fue estructurado separando responsabilidades para permitir escalar hacia **SQLite** y microservicios **FastAPI** sin reescribir la interfaz:

* **`config/` (`settings.py`, `theme.py`):** Centraliza rutas absolutas (`BASE_DIR`, `ASSETS_DIR`, `RX_STORAGE_DIR`), paleta corporativa azul médico, radios y tipografías multiplataforma.
* **`components/` (`form_fields.py`, `buttons.py`, `icons.py`, `sidebar.py`, `date_picker.py`, `select_field.py`):** Biblioteca propia de widgets reutilizables que asegura consistencia visual y resuelve limitaciones nativas de Tk/X11.
* **`layouts/` (`main_layout.py`):** Contenedor principal persistente (Sidebar desplegable + área de contenido dinámica con sincronización de estado activo).
* **`services/` (`auth_service.py`, `user_service.py`, `patient_service.py`, `appointment_service.py`, `image_service.py`, `pdf_export_service.py`):** Capa de lógica de negocio y validaciones. Para la expoferia opera con datos demo en memoria; al conectar SQLite o FastAPI solo se reemplaza la implementación interna de estos servicios sin alterar las vistas.
* **`views/`:** Una vista independiente por módulo funcional (`auth_view`, `dashboard_view`, `profile_view`, `users_view`, `consultations_view`, `clinical_history_view`, `appointments_view`, `xray_viewer_view`).

### 3.2 Componentes Propios Multiplataforma (`SelectField` y `DatePickerField`)
* **`SelectField`:** Reemplazó en todo el sistema a `CTkOptionMenu` porque el menú nativo `tk.Menu` presenta desbordamientos y cierres prematuros en Linux/X11. Al ser 100% CustomTkinter con `CTkScrollableFrame`, se comporta de forma idéntica en Windows y Linux.
* **`DatePickerField`:** Calendario flotante sin librerías externas con cuadrículas internas de meses y años (con scroll desde 1920), validación de fechas futuras y **cálculo automático de la edad** al seleccionar la fecha de nacimiento.

### 3.3 Estrategia de Almacenamiento de Imágenes Médicas (Sin `BLOB`)
Para evitar que la base de datos SQLite crezca descontroladamente y pierda velocidad:
* **Archivos en disco:** Las placas se optimizan (por defecto en formato `WEBP`) y se guardan en `storage/rx_images/<cedula>/`.
* **Metadatos en BD:** La base de datos solo almacena registros livianos (~200 bytes) con la ruta relativa (`filePath`), `idPat` indexado, formato, peso en KB, fecha y hallazgos.
* **Carga bajo demanda (*lazy loading*):** Las imágenes solo se leen del disco cuando la doctora abre el visor, manteniendo las consultas de historias clínicas en milisegundos.

### 3.4 Validaciones en Capas
* Las vistas proporcionan feedback inmediato de UX (campos vacíos, formato inválido).
* Los servicios (`services/`) concentran las reglas de integridad: cédulas enteras de 8 a 9 dígitos sin prefijos ni puntos, normalización a **MAYÚSCULAS**, bloqueo de edición/eliminación del Super Usuario, prevención de solapamiento de citas y omisión de estudios complementarios vacíos.

---

## 4. Flujo de Trabajo y Manejo de Procesos

1. **Acceso y Seguridad (`AuthView` + `ProfileView` + `UsersView`):**
   * El usuario ingresa con **cédula entera (8–9 dígitos) o correo** y contraseña, con recuperación en 2 pasos mediante **preguntas de seguridad**.
   * Cada usuario puede consultar su información personal, rol, permisos y **cambiar su propia contraseña** haciendo clic en su nombre en la sidebar (`ProfileView`).
   * La administración de cuentas, asignación de permisos por módulo, eliminación y reportes (`.pdf` y `.txt`) es exclusiva para **Super Usuario (Máster)** y **Administradora General (Dra. Alice)**, manteniendo la cuenta del Super Usuario estrictamente protegida.

2. **Panel de Inicio (`DashboardView`):**
   * Presenta métricas en vivo (pacientes activos, citas del día, consultas totales, placas Rx optimizadas), **frecuencia de patologías respiratorias (morbilidad)** con barras porcentuales, accesos rápidos y resumen de próximas citas y expedientes recientes.

3. **Consultas Médicas y Control (`ConsultationsView` — Flujo Clínico Principal):**
   * **Primera Valoración:** Registra al nuevo paciente (con calendario de nacimiento y cálculo automático de edad), interrogatorio inicial, antecedentes, epidemiología, examen físico/funcional, `IDX` y 3 apartados opcionales en pestañas (**Rx de Tórax**, **Espirometría** y **Laboratorios Preoperatorios**). Todo se guarda en un solo paso y los apartados vacíos no se almacenan.
   * **Control de Paciente:** Filtra pacientes existentes por nombre, ID o cédula, omite el registro personal y captura nueva epidemiología, nuevos antecedentes, examen físico/observaciones, estudios opcionales, planificación y actualización del estado (`ACTIVO`, `RECUPERADO`, `DESHABILITADO`).

4. **Control de Historias Clínicas (`ClinicalHistoryView`):**
   * Permite buscar expedientes por nombre/ID/cédula y estado, consultar el historial cronológico, **modificar datos personales** con registro automático de **última modificación (`updatedAt`)**, cambiar estado, eliminar con confirmación inline y generar **3 tipos de reportes individuales** (pudiendo elegir una consulta específica o todas) más un **reporte general de morbilidad**, todos exportables en **PDF** y **TXT**.

5. **Control de Citas (`AppointmentsView`):**
   * Combina un calendario mensual interactivo con **bloques horarios de trabajo dinámicos** (agregables y eliminables), validación anti-solapamiento en tiempo real, agendado para pacientes registrados o nuevos, reagendado y **recordatorios automáticos** a **hoy, 1 día, 15 días y 1 mes antes**.

6. **Visor de Imágenes Médicas y Convertidor (`XRayViewerView`):**
   * Galería filtrable por paciente, visor diagnóstico oscuro con **zoom por scroll (40%–400%)**, **movimiento libre arrastrando con el mouse**, brillo, contraste, negativo, rotación 90°, **modo Pantalla Completa** (`Esc` para salir), importador con optimización automática y convertidor ligero de formatos con métricas de ahorro de espacio.

# Contexto General del Proyecto — Sistema del Consultorio Dra. Alice

> **Uso de este documento:** Importa o pega este archivo al iniciar un nuevo chat para transferir el contexto completo, arquitectura, reglas de negocio, estado actual y convenciones acordadas hasta la fecha.

---

## 1. Resumen Ejecutivo

* **Proyecto:** *Sistema de información para la gestión administrativa, análisis de datos y procesamiento de imágenes médicas en el consultorio de la Dra. Alice (Neumonología)* — Período 2026-2027 (UNEFA Táchira).
* **Objetivo inmediato:** Frontend funcional en modo demo para **expoferia** (rápido de presentar, estable, con datos realistas en memoria), pero modularizado correctamente para conectar después **SQLite (offline-first)** y microservicios **FastAPI** sin reescribir las vistas.
* **Proyecto activo:** `/home/dxyxlxnx/Documentos/Sistema_DraAlice/doctors-office-project-UI` (Python + CustomTkinter).
  *(Existe una carpeta anterior en React/Vite llamada `doctors-office-project`, pero NO es la rama activa).*
* **Documentación fuente en `/home/dxyxlxnx/Documentos/Sistema_DraAlice/`:**
  * `informational-resources-doctors-office/Proyecto para el Consultorio de la Dra.Alice (revision y correccion).pdf`
  * `informational-resources-doctors-office/sistem_process.md` *(guía funcional principal de módulos)*
  * `informational-resources-doctors-office/INFORME MEDICO DE NEUMONOLOGIA.docx` *(plantilla clínica oficial)*
  * `informational-resources-doctors-office/guionEntrevistaPropuestaProyectoDra.odt`
  * `data-base-doctors-office/Diccionario_Datos_Consultorio_DraAlice.md` y `MER-bd.drawio`

---

## 2. Reglas Estrictas y Convenciones Acordadas (Obligatorias)

1. **Formato de Cédula (ID):** Solo **números enteros de 8 a 9 dígitos**, SIN tipo de documento (`V-`, `E-`) ni puntos separadores (ej. `14582390`). Validado centralmente en `UserService.validate_id_card()`.
2. **Normalización de registros (Diccionario de Datos):**
   * Valores almacenados en **MAYÚSCULAS**.
   * Entidades de BD en `PascalCase` abreviado (máx. 15 caracteres: `UsrSys`, `RolUsrSys`, `PrmUsrSys`, `RecPrmUsrSys`, `PatRec`, `SchApp`, `DetSchApp`), atributos en `camelCase`.
3. **Estándar de Reportes (Global):** **Todo** generador de reportes del sistema debe ofrecer siempre **2 opciones estándar**: exportación a **`.pdf`** (profesional con `fpdf2`, membrete y firma) y exportación a **`.txt`**.
4. **Roles y Protección del Super Usuario:**
   * Solo 2 roles pueden administrar usuarios y editar datos personales de cuentas: **`SUPER USUARIO`** (Desarrollador / Máster) y **`ADMINISTRADORA GENERAL`** (Dra. Alice).
   * La cuenta del **`SUPER USUARIO`** está **estrictamente protegida**: nadie puede modificar su información ni eliminarla (ni desde UI ni desde `UserService`), y no se puede asignar el rol `SUPER USUARIO` a otras cuentas.
   * En la vista de cuenta propia (`ProfileView`), el usuario solo visualiza sus datos personales/rol/permisos y puede **cambiar su propia contraseña** (NO editar datos personales allí).
5. **Componentes Multiplataforma (Linux + Windows 10):**
   * **NO usar `ctk.CTkOptionMenu`** (falla en Linux/X11 con desbordamiento y cierre prematuro). Usar siempre **`components.SelectField`**.
   * **Todo campo de fecha** debe usar **`components.DatePickerField`** (calendario flotante propio sin librerías externas; para fecha de nacimiento calcula y llena automáticamente la edad).
   * **NO usar emojis de color** en widgets de Tk/CustomTkinter (pueden crashear Xft en Linux). Usar **`components.get_icon()`** (íconos vectoriales con Pillow).
   * Rutas siempre absolutas desde `config/settings.py` (`pathlib.Path`) y fuentes adaptables por SO desde `config/theme.py` (`Segoe UI` en Windows, `Ubuntu` en Linux).
6. **Estudios Complementarios en Consultas:** Rx de Tórax, Espirometría y Laboratorios Preoperatorios se guardan **todos juntos** al guardar la consulta, pero **los apartados vacíos no se almacenan**.
7. **Almacenamiento de Imágenes Médicas:** Las placas se guardan optimizadas en disco (`storage/rx_images/<cedula>/`) en formato ligero (`WEBP` por defecto) y en memoria/BD solo se almacenan metadatos livianos (nunca `BLOB`).
8. **Modo de trabajo:** Explicar detalladamente los cambios realizados y pedir confirmación antes de pasar de un módulo/paso al siguiente.

---

## 3. Entorno de Ejecución y Dependencias

* **Entorno virtual:** `doctors-office-project-UI/.venv`
* **Dependencias (`requirements.txt`):** `customtkinter==6.0.0`, `fpdf2==2.9.0`, `pillow==13.0.0`, `packaging==26.4` (y `darkdetect`, `fonttools`).
* **Comandos rápidos (Linux):**
  ```bash
  cd /home/dxyxlxnx/Documentos/Sistema_DraAlice/doctors-office-project-UI
  source .venv/bin/activate
  python main.py
  # Modo auto-recarga (con watchdog):
  watchmedo auto-restart --directory=. --pattern="*.py" --recursive -- python main.py
  ```
* **Logo del consultorio:** Colocar en `doctors-office-project-UI/assets/logo.png` (lo cargan automáticamente `AuthView` y `PdfExportService`).
* **Credenciales demo de acceso:**
  * **Administradora General (Dra. Alice):** ID `14582390` o `dra.alice@consultorio.com` | Clave: `123456` *(Preguntas de seguridad: `SAN CRISTOBAL`, `NEUMONOLOGIA`)*.
  * **Super Usuario (Máster):** ID `31762757` o `desarrollador@sistema.com` | Clave: `123456`.
  * **Asistente Médico (sin acceso a módulo Usuarios):** ID `20415832` | Clave: `123456`.

---

## 4. Estructura Actual de Archivos (`doctors-office-project-UI/`)

```text
doctors-office-project-UI/
├── main.py                          # App principal (alterna AuthView ↔ MainLayout)
├── requirements.txt                 # customtkinter, fpdf2, pillow, packaging
├── assets/                          # Colocar logo.png aquí
├── storage/rx_images/<cedula>/      # Placas Rx optimizadas en WEBP (generadas en disco)
├── config/
│   ├── settings.py                  # BASE_DIR, ASSETS_DIR, STORAGE_DIR, RX_STORAGE_DIR, ventana
│   └── theme.py                     # COLORS, FONTS (multiplataforma), RADIUS
├── components/
│   ├── __init__.py
│   ├── form_fields.py               # InputField, PasswordField (con Ver/Ocultar)
│   ├── buttons.py                   # PrimaryButton, LinkButton
│   ├── icons.py                     # Generador de íconos vectoriales nítidos con Pillow
│   ├── date_picker.py               # DatePickerField + calendario interno meses/años + calculate_age()
│   ├── select_field.py              # SelectField (reemplazo multiplataforma de CTkOptionMenu)
│   └── sidebar.py                   # Sidebar desplegable (cabecera clicable -> Perfil, módulos, bloque inferior Config + Cerrar sesión)
├── layouts/
│   └── main_layout.py               # Shell autenticado (Sidebar + área dinámica sincronizada)
├── services/
│   ├── auth_service.py              # Login (ID o correo) + recuperación por preguntas de seguridad
│   ├── user_service.py              # 4 usuarios demo, roles, permisos, CRUD, protección Super Usuario, reporte TXT
│   ├── patient_service.py           # 15 pacientes demo (varios con 3-4 consultas), Primera Valoración, Control, edición + updatedAt, frecuencias de patologías, reportes TXT
│   ├── appointment_service.py       # 9 citas demo relativas a hoy, bloques horarios dinámicos, anti-solapamiento, recordatorios (hoy, 1d, 15d, 1m)
│   ├── image_service.py             # 3 placas Rx demo en WEBP, importador, convertidor ligero (WEBP/JPEG/PNG), procesamiento diagnóstico
│   └── pdf_export_service.py        # Exportación PDF profesional: informe médico individual, reporte general morbilidad y reporte de usuarios
└── views/
    ├── auth_view.py                 # Inicio de sesión (sin registro) + recuperación en 2 pasos
    ├── dashboard_view.py            # KPIs en vivo, frecuencia de patologías (barras), accesos rápidos, recordatorios y expedientes recientes
    ├── profile_view.py              # Control personal: datos solo lectura, permisos asignados, cambio de contraseña propia
    ├── users_view.py                # Gestión de usuarios y permisos (Admin/Máster), protección Super Usuario, reporte PDF/TXT
    ├── consultations_view.py        # Flujo principal: Primera Valoración y Control de Paciente (con buscador y estudios opcionales)
    ├── clinical_history_view.py     # Directorio de expedientes, edición de datos + updatedAt, estados, eliminación, reportes PDF/TXT con selector de consulta
    ├── appointments_view.py         # Calendario mensual, bloques horarios dinámicos, recordatorios clicables, agendar/reagendar
    └── xray_viewer_view.py          # Galería por paciente, visor Canvas (zoom scroll, pan libre, brillo/contraste/negativo/rotar), Pantalla Completa, importador y convertidor
```

---

## 5. Estado de Avance y Pendientes

### Completados (Pasos 1 a 6 de `sistem_process.md`)
* [x] **Paso 1:** Permisos y Manejo de Usuarios (Login ID/correo + preguntas de seguridad, Perfil con permisos y cambio de clave, Administración de Usuarios con permisos, eliminación, protección Super Usuario y reportes PDF/TXT, Sidebar alineada por rol).
* [x] **Paso 2:** Consultas Médicas y Control (*Primera Valoración* + *Control* con buscador, `DatePickerField` con edad automática y 3 pestañas de estudios que omiten campos vacíos).
* [x] **Paso 3:** Control de Historias Clínicas (consulta, edición de paciente + `updatedAt`, cambio de estado, eliminación con confirmación, 3 tipos de reportes por consulta específica o consolidado + reporte general, todos en PDF y TXT).
* [x] **Paso 4:** Control de Citas (calendario interactivo, bloques horarios dinámicos, 9 citas demo, validación anti-solapamiento y recordatorios a 1 día, 15 días y 1 mes).
* [x] **Paso 5:** Visor de Imágenes Médicas Rx y Convertidor de Formatos (zoom con scroll, pan libre, brillo/contraste/negativo/rotación, modo Pantalla Completa, importador optimizado en `storage/rx_images/` y convertidor ligero).
* [x] **Paso 6:** Dashboard de Inicio (4 KPIs en vivo, frecuencia de patologías respiratorias sobre 15 pacientes, accesos rápidos, recordatorios y expedientes recientes).

### Pendientes opcionales / Siguientes fases
* [ ] **Módulo Asistente IA / Chatbot** (actualmente placeholder en `MainLayout`).
* [ ] **Módulo Configuración / Respaldos locales** (actualmente placeholder en `MainLayout`).
* [ ] **Persistencia real en SQLite** (reemplazar las listas en memoria dentro de `services/` por repositorios SQLite manteniendo intactas las vistas).
* [ ] **Integración FastAPI** (microservicio de procesamiento/análisis IA de imágenes médicas Rx).

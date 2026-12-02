# Módulo Permisos y Manejo de usuarios:
Existencia de 1 Usuario Master y 1 Administrador y creación de diversos usuarios más con roles y permisos de acceso y manipulación de info limitados.
## Adimintrador:
teniendo acceso en su totalidad a los módulos pudiendo alterar, eliminar, crear y consultar registros y nuevos usuarios .
## Máster :
teniendo acceso a la administración y completa estructura de los modulos.
## Administración de usuarios:
Es administrada exclusivamente por los dos super usuarios, los cuales tienen permisos de crear, actualizar, consultar información (reportes de usuarios) y eliminar además de designar los permisos correspondiente a cada usuario, el panel de creación de usuarios se maneja ya dentro del sistema el cuál solo es accesible para estos dos usuarios
## Control personal e información de cuenta propia
Este módulo estara disponible para todos los usuarios indiferentemente de sus permisos o roles, en este se mostrara la información perteneciente al usuario como su información personal, cambio de contraseña, rol y permisos.
## Panel de inicio de sesión
Primer panel con el cuál interactuar el usuario para ceder al sistema con la opción de iniciar sesión con su contraseña y su ID o correo electrónico, también con opción de recuperación de contraseña que se podrá hacer mediante el envio de un formulario con preguntas de seguridad 
<br><hr><hr>

# Módulo Visor de imágenes médicas y análisis 
Módulo específico q manejara una serie de herramientas para la visualización de Rx realizados 
Y la exportación de imágenes en formatos a través de fastApi (microservicios), para caso práctico de la feria se usará un simple visor de imágenes, se trabajará también con un convertidor de formatos de imagen para mantener el consumo de almacenamiento ligero
<br><hr><hr>

# Módulo de Control de citas
Módulo encargado de manejar un horario y calendario con las citas planificadas o bloques de tiempo estipulados de uso en el trabajo q puede estar sujeto a cambios haciendo lo dinámico, dando un recordatorio de próximas sitas un mes, 15 días y un día antes de la misma cita, pudiendo agregar tambien descripcion a la cita agendada, el paciente al que pertenece en caso de estar registrado.
<br><hr><hr>

# Módulo de Control de Historias Clinicas :
en este modulo se podran consultar y generar diferentes reportes ascociados a la informacion personal almacenada de los diferentes pacientes pudiendo gestionar el estad de los mismos, o inclusa eliminar la informacion personal de los mismos, aunq comparte similitudes con el modulo de **consultas medicas y control** su objetivo y funcion es distinto.
<br><hr><hr>

# Módulo de Consultas medicas y Control:
modulo encargado de crear los nuevos registro de pacientes en el sistema, en donde ocurrira el principal flujo de trabajo, aca se registraran toda la informacion correspondiente al paciente, luego se decidira si la informacion es una primera valoracion o un control, segun sea el caso se manejaran dos formularios distintos:
## Primera Valoracion:
En esta seccion se creara el nuevo registro del paciente con su ionformacion personal, sus antecedentes y datos del interrogatorio inicial, luego se almacenara la info respecto a los examenes fisicos y examenes funcionales, las observaciones, luego en caso de tener la informacion en este mismo sub modulo habran 3 apartadoos donde se almacenara informacion respecto al rx de torax, otro con respecto a la espirometria.
## Control:
En el control se manejaran compos similares pero omitiendo el registro del paciente pasando directamente al sub modulo de agregar un nuevo registro de epidemiologia, uno para agreegar nuevos antecedentes (qirurgicos o personales), el submodulo de observaciones junto con os examens fisicos y de valoracion, y al igual q el otro agregar informacion con respcto al rx de torax o la espirometria, tambien otro submodulo de planificacion del paciente y el cambio del estado del paciente (activo, recuperado, deshabilitado). Para poder usar este modulo se hara a travez de un filtrado de pacientes segun su nombre, id o cedula
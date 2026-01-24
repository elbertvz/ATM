# User Stories - Audio-to-Minutes

## Informacion del Documento

| Campo | Valor |
| ----- | ----- |
| Proyecto | Audio-to-Minutes |
| Version | 1.0 |
| Fecha | 2026-01-16 |
| Autor | Elbert Villarreal |

---

## Roles de Usuario

| Rol | Descripcion |
| --- | ----------- |
| **Usuario** | Persona que necesita transcribir reuniones o grabaciones de audio/video |
| **Administrador** | Personal de TI que configura y mantiene el servidor |

---

## Historias de Usuario

### US-001: Subir archivo de audio o video

**Como** usuario
**Quiero** subir un archivo de audio o video a la aplicacion
**Para** obtener una transcripcion del contenido hablado

#### Criterios de Aceptacion

- [ ] El usuario puede arrastrar y soltar un archivo en el area designada
- [ ] El usuario puede hacer clic para seleccionar un archivo manualmente
- [ ] El sistema valida que el formato sea soportado (MP4, AVI, MOV, MKV, WAV, MP3, OGG, FLAC, M4A, WebM)
- [ ] El sistema muestra el nombre del archivo seleccionado
- [ ] El usuario puede eliminar el archivo seleccionado y elegir otro
- [ ] El sistema rechaza archivos con formatos no soportados mostrando un mensaje de error

#### Prioridad: Alta

---

### US-002: Configurar modelo de transcripcion

**Como** usuario
**Quiero** seleccionar el modelo de Whisper a utilizar
**Para** balancear entre velocidad y precision segun mis necesidades

#### Criterios de Aceptacion

- [ ] El usuario puede seleccionar entre los modelos: Tiny, Base, Small, Medium, Large
- [ ] El sistema muestra una descripcion de cada modelo (Fastest, Recommended, Better, Accurate, Best)
- [ ] El modelo Base esta seleccionado por defecto
- [ ] La seleccion persiste hasta que el usuario la cambie

#### Prioridad: Media

---

### US-003: Ingresar token de Hugging Face

**Como** usuario
**Quiero** ingresar mi token de Hugging Face
**Para** autenticarme y usar el modelo de diarizacion PyAnnote

#### Criterios de Aceptacion

- [ ] El sistema proporciona un campo para ingresar el token
- [ ] El token se oculta por defecto (tipo password)
- [ ] El sistema valida el formato del token en tiempo real
- [ ] El sistema muestra un indicador visual de validacion (checkmark verde o X roja)
- [ ] El sistema proporciona un enlace a la pagina de tokens de Hugging Face
- [ ] El boton de procesar permanece deshabilitado si el token no es valido

#### Prioridad: Alta

---

### US-004: Procesar archivo y obtener transcripcion

**Como** usuario
**Quiero** iniciar el procesamiento del archivo subido
**Para** obtener la transcripcion con identificacion de hablantes

#### Criterios de Aceptacion

- [ ] El boton "Process File" se habilita solo cuando hay un archivo y un token valido
- [ ] El sistema muestra un indicador de procesamiento mientras trabaja
- [ ] El sistema extrae el audio si el archivo es video
- [ ] El sistema identifica los diferentes hablantes (diarizacion)
- [ ] El sistema transcribe el audio a texto
- [ ] El sistema asocia cada fragmento de texto con su hablante correspondiente

#### Prioridad: Alta

---

### US-005: Monitorear progreso en tiempo real

**Como** usuario
**Quiero** ver los logs del procesamiento en tiempo real
**Para** saber en que etapa se encuentra y si hay errores

#### Criterios de Aceptacion

- [ ] El sistema muestra un area de logs con timestamps
- [ ] Los mensajes aparecen automaticamente conforme avanza el proceso
- [ ] El area de logs hace scroll automatico hacia el ultimo mensaje
- [ ] Los errores se muestran con formato diferenciado (color rojo)
- [ ] Los mensajes de exito se muestran con formato diferenciado (color verde)
- [ ] El usuario puede ver el historial completo del procesamiento

#### Prioridad: Media

---

### US-006: Descargar resultados generados

**Como** usuario
**Quiero** descargar los archivos generados por el procesamiento
**Para** usar la transcripcion en mis documentos o sistemas

#### Criterios de Aceptacion

- [ ] El sistema muestra una seccion de resultados al completar el proceso
- [ ] El usuario puede descargar el audio extraido en formato MP3
- [ ] El usuario puede descargar el audio extraido en formato WAV
- [ ] El usuario puede descargar el CSV de diarizacion (tiempos y hablantes)
- [ ] El usuario puede descargar la transcripcion completa en formato TXT
- [ ] Cada archivo tiene un boton de descarga individual
- [ ] Los archivos muestran un icono representativo de su tipo

#### Prioridad: Alta

---

### US-007: Generar minutas con IA (opcional)

**Como** usuario
**Quiero** generar minutas estructuradas automaticamente
**Para** obtener un resumen profesional de la reunion sin trabajo manual

#### Criterios de Aceptacion

- [ ] El usuario puede habilitar la generacion de minutas mediante un checkbox
- [ ] Al habilitar, se activan los campos de Ollama (token y modelo)
- [ ] El usuario puede seleccionar el modelo de Ollama a utilizar
- [ ] El sistema valida el token de Ollama en tiempo real
- [ ] Las minutas generadas estan disponibles para descarga al finalizar
- [ ] Si la opcion esta deshabilitada, el procesamiento omite este paso

#### Prioridad: Media

---

### US-008: Recuperar sesion en progreso

**Como** usuario
**Quiero** que si recargo la pagina durante el procesamiento, pueda ver el progreso actual
**Para** no perder visibilidad del estado aunque cierre o refresque el navegador

#### Criterios de Aceptacion

- [ ] El sistema detecta si hay un procesamiento en curso al cargar la pagina
- [ ] Si hay procesamiento activo, el sistema reconecta al stream de logs
- [ ] El boton de procesar permanece deshabilitado mientras hay un proceso activo
- [ ] El indicador de procesamiento se muestra automaticamente

#### Prioridad: Baja

---

### US-009: Recordar tokens configurados

**Como** usuario
**Quiero** que mis tokens se recuerden entre sesiones
**Para** no tener que ingresarlos cada vez que uso la aplicacion

#### Criterios de Aceptacion

- [ ] El sistema carga los tokens guardados al iniciar la pagina
- [ ] Los campos de token muestran los valores guardados
- [ ] El sistema valida los tokens cargados automaticamente
- [ ] Los indicadores de validacion reflejan el estado de los tokens cargados

#### Prioridad: Baja

---

### US-010: Recibir notificacion de error claro

**Como** usuario
**Quiero** recibir mensajes de error claros cuando algo falla
**Para** entender que salio mal y como solucionarlo

#### Criterios de Aceptacion

- [ ] El sistema muestra errores de validacion de archivo (formato no soportado)
- [ ] El sistema muestra errores de token invalido
- [ ] El sistema muestra errores de procesamiento en los logs
- [ ] Los mensajes de error son descriptivos y en lenguaje comprensible
- [ ] El sistema permite reintentar despues de un error

#### Prioridad: Media

---

## Resumen de Prioridades

| Prioridad | Cantidad | Historias |
| --------- | -------- | --------- |
| Alta | 4 | US-001, US-003, US-004, US-006 |
| Media | 4 | US-002, US-005, US-007, US-010 |
| Baja | 2 | US-008, US-009 |

---

## Notas Adicionales

- Las historias de prioridad **Alta** representan el flujo principal de la aplicacion
- Las historias de prioridad **Media** mejoran la experiencia del usuario
- Las historias de prioridad **Baja** son funcionalidades de conveniencia
- Todas las historias estan basadas en funcionalidad **ya implementada** en la aplicacion

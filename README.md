# Audio-to-Minutes

## Descripcion

Audio-to-Minutes es una aplicacion web que transforma archivos de audio y video en transcripciones con identificacion de hablantes y minutas generadas por IA. Utiliza modelos de inteligencia artificial para diarizacion (PyAnnote), transcripcion (OpenAI Whisper) y generacion de minutas (Ollama).

---

## Proposito

### Que hace

- Extrae audio de archivos de video (MP4, AVI, MOV, MKV)
- Procesa archivos de audio directamente (WAV, MP3, OGG, FLAC)
- Identifica diferentes hablantes en la grabacion (diarizacion)
- Transcribe el contenido hablado a texto con marcas de tiempo
- Genera minutas estructuradas usando modelos de IA local (Ollama)
- Proporciona una interfaz web accesible desde cualquier navegador

### Que NO hace

- No realiza traduccion de idiomas
- No edita ni mejora la calidad del audio
- No procesa transmisiones en vivo (streaming)
- No almacena datos en la nube (todo es local)
- No requiere conexion a internet para el procesamiento (excepto descarga inicial de modelos)

---

## Flujo de Trabajo

```text
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Usuario sube  │────>│  Extraccion de  │────>│   Diarizacion   │
│  archivo media  │     │  audio (FFmpeg) │     │   (PyAnnote)    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                                        │
                                                        v
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Descarga de   │<────│   Generacion    │<────│  Transcripcion  │
│   resultados    │     │   de minutas    │     │    (Whisper)    │
└─────────────────┘     │    (Ollama)     │     └─────────────────┘
                        └─────────────────┘
```

1. **Subida de archivo**: El usuario sube un archivo de audio o video
2. **Extraccion**: Si es video, se extrae la pista de audio (MP3/WAV)
3. **Diarizacion**: PyAnnote identifica y segmenta los diferentes hablantes
4. **Transcripcion**: Whisper convierte el audio a texto con timestamps
5. **Minutas (opcional)**: Ollama genera un resumen estructurado
6. **Resultados**: El usuario descarga los archivos generados

---

## Estructura del Proyecto

```text
meeting-minutes-app/
│
├── app.py                      # Servidor Flask principal
├── flask_processor.py          # Adaptador Flask para AudioTranscriber
├── AudioTranscript.py          # Motor de transcripcion (clase OOP)
├── Audio_To_Minutes.py         # Pipeline de procesamiento core
├── atm_gui.py                  # Interfaz GUI Tkinter (alternativa)
│
├── templates/
│   └── index.html              # Interfaz web HTML
│
├── static/
│   ├── css/
│   │   └── style.css           # Estilos de la interfaz
│   └── js/
│       └── app.js              # Logica del cliente JavaScript
│
├── tests/                      # Suite de pruebas unitarias
│   ├── __init__.py
│   ├── conftest.py             # Fixtures compartidos de pytest
│   ├── test_app.py             # Tests de rutas Flask
│   ├── test_flask_processor.py # Tests del procesador Flask
│   ├── test_audio_transcript.py# Tests de AudioTranscriber
│   ├── test_audio_to_minutes.py# Tests del pipeline core
│   └── test_atm_gui.py         # Tests de funciones GUI
│
├── codecs/                     # FFmpeg y dependencias de codecs
├── uploads/                    # Archivos subidos y resultados
├── Video/                      # Archivos de ejemplo/prueba
│
├── requirements.txt            # Dependencias Python
├── .env                        # Variables de entorno (tokens)
└── .gitignore                  # Archivos ignorados por git
```

---

## Caracteristicas de la Interfaz Web

### Subida de Archivos

- Drag & drop o seleccion manual
- Validacion de formato en tiempo real
- Soporte para video: MP4, AVI, MOV, MKV, WebM
- Soporte para audio: WAV, MP3, OGG, FLAC, M4A

### Configuracion

- Selector de modelo Whisper (tiny, base, small, medium, large)
- Validacion de tokens en tiempo real
- Opcion para generar minutas con IA
- Selector de modelo Ollama

### Monitoreo en Tiempo Real

- Logs via Server-Sent Events (SSE)
- Timestamps en cada mensaje
- Auto-scroll automatico
- Indicadores visuales de progreso

### Resultados Descargables

- Audio extraido (MP3, WAV)
- CSV de diarizacion (tiempos y hablantes)
- Transcripcion completa (TXT)
- Minutas generadas por IA (si se habilitaron)

---

## Uso Basico

### Iniciar el servidor

```bash
python app.py
```

El navegador se abrira automaticamente en `http://localhost:5000`

### Procesar un archivo

1. Arrastra un archivo de audio/video al area de subida
2. Configura el modelo Whisper deseado
3. Ingresa el token de Hugging Face
4. (Opcional) Habilita generacion de minutas e ingresa token Ollama
5. Click en "Process File"
6. Espera a que termine el procesamiento
7. Descarga los resultados

---

## Instalacion

### 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd meeting-minutes-app
```

### 2. Crear entorno virtual (recomendado)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar FFmpeg

Coloca los binarios de FFmpeg en la carpeta `codecs/` o asegurate de que esten en el PATH del sistema.

### 5. Ejecutar tests (opcional)

```bash
pytest tests/ --cov=. --cov-report=html
```

---

## Requisitos del Servidor

### Hardware Minimo

- **CPU**: 4 cores (8 recomendado)
- **RAM**: 8 GB minimo (16 GB recomendado para modelos large)
- **GPU**: NVIDIA con CUDA (opcional, mejora rendimiento significativamente)
- **Almacenamiento**: 20 GB libres (modelos + archivos temporales)

### Software

- **Python**: 3.10 o superior
- **Sistema Operativo**: Windows 10/11, Ubuntu 20.04+, macOS 12+
- **FFmpeg**: Version 4.4 o superior
- **CUDA**: 11.8+ (opcional, para aceleracion GPU)

### Dependencias Principales

| Paquete | Version | Proposito |
| ------- | ------- | --------- |
| Flask | >= 3.0.0 | Framework web |
| PyAnnote.audio | >= 3.1.0 | Diarizacion de hablantes |
| openai-whisper | >= 20231117 | Transcripcion de audio |
| torch | >= 2.0.0 | Backend de ML |
| moviepy | >= 1.0.3 | Procesamiento de video |
| ollama | >= 0.1.0 | Generacion de minutas |

---

## Arquitectura Tecnica

### Backend

#### Flask Application (`app.py`)

- Servidor HTTP principal
- Rutas REST para upload, validacion y descarga
- Server-Sent Events para streaming de logs
- Manejo de archivos subidos

#### Flask Processor (`flask_processor.py`)

- Adaptador entre Flask y el motor de transcripcion
- Callbacks para enviar logs al frontend
- Gestion de rutas de archivos de salida

#### Audio Transcriber (`AudioTranscript.py`)

- Clase OOP que encapsula todo el pipeline
- Metodos: `extract_audio()`, `diarize()`, `transcribe()`
- Configuracion de modelos (Whisper, PyAnnote)

#### Pipeline Core (`Audio_To_Minutes.py`)

- Funciones utilitarias de procesamiento
- Parseo de SRT y timestamps
- Limpieza y formateo de texto
- Integracion con Ollama para minutas

### Frontend

#### HTML (`templates/index.html`)

- Estructura semantica de la interfaz
- Formularios de configuracion
- Contenedores para logs y resultados

#### CSS (`static/css/style.css`)

- Diseno responsivo
- Variables CSS para personalizacion
- Animaciones y transiciones

#### JavaScript (`static/js/app.js`)

- Drag & drop de archivos
- Validacion en tiempo real
- EventSource para SSE
- Actualizacion dinamica de UI

### Seguridad

| Medida | Descripcion |
| ------ | ----------- |
| Validacion de archivos | Solo formatos permitidos (audio/video) |
| Limite de tamano | Configurable, aumentado a **10 GB** para archivos grandes |
| Nombres seguros | Archivos renombrados con timestamp unico |
| Aislamiento | Solo descarga de archivos en directorio `uploads/` |

---

## Testing

### Ejecutar tests

```bash
# Todos los tests
pytest tests/

# Con cobertura
pytest tests/ --cov=. --cov-report=html

# Test especifico
pytest tests/test_app.py -v
```

### Cobertura actual

| Modulo | Cobertura |
| ------ | --------- |
| flask_processor.py | 81% |
| app.py | 52% |
| AudioTranscript.py | 37% |
| Audio_To_Minutes.py | 30% |
| atm_gui.py | 27% |

> Nota: La cobertura de los modulos core es menor debido al mocking de dependencias pesadas (Whisper, PyAnnote, FFmpeg).

---

## Troubleshooting

### Error: "Module 'flask' not found"

```bash
pip install -r requirements.txt
```

### Error: "Port 5000 already in use"

Cambia el puerto en `app.py`:

```python
app.run(debug=True, port=5001)
```

### Logs no se actualizan

- Verifica soporte de SSE en el navegador
- Revisa la consola del navegador (F12)

### Modelo Whisper no carga

- Verifica espacio en disco (modelos pueden pesar varios GB)
- Confirma instalacion de torch con CUDA si usas GPU

---

## Contacto

- **Autor**: Elbert Villarreal
- **Email**: <evillarrea@infinite.com>
- **Proyecto**: Audio-to-Minutes
- **Organizacion**: Infinite Computer Solutions

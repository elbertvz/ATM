# Guía de configuración del entorno ATM en Windows

## Contexto

Este documento describe paso a paso cómo configurar el entorno de desarrollo del proyecto ATM (Audio to Minutes) en Windows desde cero, usando `uv` como gestor de entornos y dependencias.

El flujo usa:
- `uv` para gestionar Python y el entorno virtual
- `pyproject.toml` como archivo de dependencias de alto nivel
- `uv.lock` como archivo de lock con versiones exactas y hashes
- `requirements.txt` generado desde el lock, para uso en Docker

---

## Parte 1: Instalar uv en Windows

Abrí PowerShell y ejecutá:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Luego **cerrá y volvé a abrir la terminal** para que uv quede disponible en el PATH.

Verificá que se instaló correctamente:

```bash
uv --version
```

---

## Parte 2: Instalar Python 3.12.13 con uv

uv puede descargar y administrar versiones de Python sin necesidad de instalarlas manualmente desde python.org.

```bash
uv python install 3.12.13
```

Luego fijar esa versión como la versión del proyecto:

```bash
uv python pin 3.12.13
```

Esto crea un archivo `.python-version` en el proyecto con el contenido `3.12.13`. uv lo leerá automáticamente cada vez que se use en este directorio.

---

## Parte 3: Crear el entorno virtual

El entorno virtual del proyecto se llama `.vatm`. Para crearlo con Python 3.12.13:

```bash
uv venv .vatm --python 3.12.13
```

---

## Parte 4: Configurar el archivo activate.bat

El proyecto tiene un archivo `activate.bat` que activa el entorno y configura la variable de entorno necesaria para que uv reconozca `.vatm` como el entorno del proyecto (en lugar de `.venv` que es el nombre que uv usa por defecto).

El archivo debe verse así:

```bat
@echo off
set ENV_NAME=.vatm

if exist %ENV_NAME%\Scripts\activate.bat (
    echo Activando entorno %ENV_NAME%...
    set UV_PROJECT_ENVIRONMENT=%ENV_NAME%
    prompt $G
    call %ENV_NAME%\Scripts\activate.bat

    echo Verificando dependencias de build...

    %ENV_NAME%\Scripts\python -c "import pkg_resources; assert pkg_resources.__version__ == '69.5.1'" 2>nul
    if errorlevel 1 (
        echo Instalando setuptools==69.5.1...
        uv pip install setuptools==69.5.1
    ) else (
        echo setuptools==69.5.1 OK
    )

    %ENV_NAME%\Scripts\python -c "import wheel" 2>nul
    if errorlevel 1 (
        echo Instalando wheel...
        uv pip install wheel
    ) else (
        echo wheel OK
    )

) else (
    echo Error: No se encontro la carpeta '%ENV_NAME%'.
    pause
)
```

La variable `UV_PROJECT_ENVIRONMENT=.vatm` es clave. Sin ella, uv ignora el entorno activo y siempre intenta crear o usar `.venv`.

Para activar el entorno:

```bash
activate.bat
```

---

## Parte 5: El archivo pyproject.toml

Este archivo define las dependencias del proyecto. Ya está configurado y commiteado en el repositorio. No hay que crearlo desde cero.

Puntos importantes:
- `requires-python = "==3.12.13"` fija la versión de Python
- `setuptools==69.5.1` y `wheel` están incluidos como dependencias porque `openai-whisper==20240930` es un paquete legacy que los necesita en el entorno para poder compilarse
- Las dependencias de desarrollo (`pytest`, `pytest-cov`) están en `[dependency-groups] dev` y no se incluyen en Docker
- `[tool.uv.extra-build-dependencies]` le indica a uv que `openai-whisper` necesita `setuptools` para su build

---

## Parte 6: Instalar las dependencias

### Por qué se usa --no-build-isolation

`openai-whisper==20240930` es un paquete antiguo que usa `setup.py` en lugar de `pyproject.toml` y depende de `pkg_resources` (incluido en `setuptools<=69.x`) sin declararlo correctamente como dependencia de build.

Cuando uv o pip usan build isolation (comportamiento por defecto), crean un entorno temporal limpio para compilar el paquete, donde `setuptools==69.5.1` no está disponible. Esto causa el error `No module named 'pkg_resources'`.

Con `--no-build-isolation`, el build usa el entorno actual donde `setuptools==69.5.1` ya está instalado, resolviendo el problema.

### Comando de instalación

Con el entorno activado:

```bash
uv pip install -r requirements.txt --no-build-isolation
```

### Si aparece el error "Access is denied"

Este error ocurre cuando OneDrive está sincronizando archivos al mismo tiempo que uv intenta escribirlos. La solución es:

```bash
uv sync --no-cache
```

O cerrá OneDrive temporalmente y volvé a ejecutar el comando.

---

## Parte 7: Generar el lock file

El `uv.lock` contiene las versiones exactas y los hashes de todas las dependencias (incluyendo las transitivas). Es la fuente de verdad para reproducir el entorno.

```bash
uv lock
```

Este archivo se commitea al repositorio. Cada vez que se modifique el `pyproject.toml`, hay que volver a ejecutar `uv lock`.

---

## Parte 8: Generar requirements.txt para Docker

Docker no usa uv. En su lugar, usa un `requirements.txt` generado desde el lock file. Este archivo también se commitea al repositorio.

```bash
uv export --frozen --no-dev -o requirements.txt
```

- `--frozen`: usa el lock sin modificarlo
- `--no-dev`: excluye `pytest` y `pytest-cov` que no se necesitan en producción

---

## Parte 9: Uso en Docker

El `Dockerfile` usa el `requirements.txt` generado en el paso anterior. No necesita uv instalado.

```dockerfile
FROM python:3.12.13-slim

WORKDIR /app
COPY requirements.txt .

RUN pip install setuptools==69.5.1 wheel && \
    pip install -r requirements.txt --no-build-isolation

COPY . .
```

Notas:
- Se usa `python:3.12.13-slim` con el patch version fijo para garantizar que Docker siempre use exactamente la misma versión de Python que el entorno local
- Se instalan `setuptools==69.5.1` y `wheel` antes del resto por el mismo motivo explicado en la Parte 6

---

## Resumen del flujo completo

```
Primera vez (setup desde cero):
1. Instalar uv
2. uv python install 3.12.13
3. uv python pin 3.12.13
4. uv venv .vatm --python 3.12.13
5. activate.bat
6. uv pip install -r requirements.txt --no-build-isolation
7. uv lock
8. uv export --frozen --no-dev -o requirements.txt

Recrear entorno en otra máquina (ya existe uv.lock):
1. uv python install 3.12.13
2. uv venv .vatm --python 3.12.13
3. activate.bat  (instala setuptools y wheel automáticamente)
4. uv pip install -r requirements.txt --no-build-isolation

Cada vez que cambien dependencias:
1. Editar pyproject.toml
2. uv pip install -r requirements.txt --no-build-isolation
3. uv lock
4. uv export --frozen --no-dev -o requirements.txt
5. Commitear pyproject.toml, uv.lock y requirements.txt
```

---

## Archivos que se deben commitear al repositorio

| Archivo | Propósito |
|---|---|
| `pyproject.toml` | Dependencias de alto nivel |
| `uv.lock` | Lock file con versiones exactas y hashes |
| `requirements.txt` | Generado desde el lock, para Docker |
| `.python-version` | Fija Python 3.12.13 para uv |
| `activate.bat` | Script de activación del entorno en Windows |

---

## Archivos que NO se deben commitear (agregar al .gitignore)

```
.vatm/
.venv/
__pycache__/
*.pyc
```
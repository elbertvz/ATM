# Plan de Migración a Servidor en Línea
## Audio-to-Minutes Web Application

**Fecha de elaboración:** 12 de diciembre de 2025
**Versión:** 1.0 - Primer Prototipo
**Estado:** Planificación

---

## 1. Resumen Ejecutivo

Este documento detalla el plan de migración de la aplicación **Audio-to-Minutes** desde un entorno de desarrollo local a un servidor en línea, permitiendo que la aplicación esté disponible públicamente para usuarios remotos.

**Objetivo Principal:** Desplegar el primer prototipo funcional de la aplicación web Flask en un servidor cloud con acceso público vía HTTPS.

---

## 2. Estado Actual de la Aplicación

### 2.1 Arquitectura Actual

La aplicación consta de los siguientes componentes:

#### **Backend (Python/Flask)**
- **app.py** (405 líneas): Servidor Flask principal con endpoints REST y SSE
- **flask_processor.py**: Wrapper para procesamiento de audio/video
- **atm_gui.py** (30,822 bytes): Lógica de procesamiento y gestión de tokens
- **AudioTranscript.py**: Motor de transcripción con Whisper
- **Audio_To_Minutes.py**: Generación de minutas con IA

#### **Frontend (Web)**
- **templates/index.html**: Interfaz de usuario HTML
- **static/css/**: Estilos CSS
- **static/js/app.js**: Lógica del cliente JavaScript

#### **Dependencias Críticas**
```
Python 3.8+
Flask 3.0.0+
PyTorch 2.0.0+
OpenAI Whisper
Pyannote.audio 3.1.0+
FFmpeg (en carpeta codecs/)
Ollama (para generación de minutas)
```

### 2.2 Características Implementadas

- Upload de archivos (drag & drop)
- Procesamiento de video → audio
- Diarización de hablantes (Pyannote)
- Transcripción automática (Whisper)
- Generación de minutas con IA (Ollama)
- Logs en tiempo real (Server-Sent Events)
- Descarga de resultados

### 2.3 Limitaciones Actuales

- **Procesamiento concurrente:** Solo 1 archivo a la vez
- **Almacenamiento:** Local en carpeta `uploads/`
- **Seguridad:** Sin autenticación de usuarios
- **Persistencia:** Sin base de datos
- **Escalabilidad:** Limitada a recursos de una máquina

---

## 3. Requisitos del Servidor

### 3.1 Requisitos de Hardware (Mínimos)

| Componente     | Especificación Mínima      | Recomendado          |
|----------------|----------------------------|----------------------|
| CPU            | 4 vCPUs                    | 8 vCPUs              |
| RAM            | 8 GB                       | 16 GB                |
| Almacenamiento | 50 GB SSD                  | 100 GB SSD           |
| GPU            | Opcional (acelera Whisper) | NVIDIA T4 o superior |
| Ancho de banda | 100 Mbps                   | 1 Gbps               |

**Justificación:**
- PyTorch y Whisper requieren RAM significativa
- Procesamiento de videos puede generar archivos grandes temporales
- GPU opcional pero mejora velocidad de transcripción 10x

### 3.2 Requisitos de Software

#### Sistema Operativo
- **Opción 1:** Ubuntu Server 24.04.3 LTS (recomendado)
- **Opción 2:** Debian 11+
- **Opción 3:** CentOS 8+ / Rocky Linux

#### Software Base
```bash
- Python 3.10 o 3.11
- FFmpeg 4.4+
- Nginx 1.18+ (proxy reverso)
- Supervisor (gestión de procesos)
- Git
- pip, venv
```

#### Servicios Adicionales (Opcional)
- **Redis:** Para caché y colas (futuro)
- **PostgreSQL:** Base de datos (futuro)
- **Certbot:** Certificados SSL gratuitos

---

## 4. Opciones de Plataformas Cloud

## 4.0 Azure
- Que tipo de maquina se requiere?
- Existe algo disponible?
- Azure DevOps para CI/CD
   - Averiguar sobre el App Center (Danny, Fabian)
- WebApp en Azure (Mas probable)

### 4.1 Comparativa de Proveedores

#### **Opción A: DigitalOcean (RECOMENDADO para prototipo)**

**Ventajas:**
- Configuración simple y rápida
- Droplets pre-configurados con Python
- Pricing transparente (~$40-80/mes)
- Buena documentación en español
- Snapshots y backups automáticos

**Plan Recomendado:**
- **Droplet Basic:** 8GB RAM / 4 vCPUs / 160GB SSD
- **Costo:** ~$48/mes
- **IP Estática:** Incluida
- **Almacenamiento adicional:** Spaces (~$5/mes por 250GB)

**Despliegue estimado:** 2-4 horas

---

#### **Opción B: AWS (Amazon Web Services)**

**Ventajas:**
- Altamente escalable
- Servicios adicionales disponibles (S3, RDS, etc.)
- Free tier disponible (12 meses)

**Desventajas:**
- Curva de aprendizaje más pronunciada
- Costos pueden variar

**Plan Recomendado:**
- **EC2 t3.xlarge:** 4 vCPUs / 16GB RAM
- **Costo:** ~$120-150/mes (sin free tier)
- **S3:** Para almacenamiento de archivos

**Despliegue estimado:** 4-8 horas

---

#### **Opción C: Heroku**

**Ventajas:**
- Despliegue extremadamente rápido (git push)
- Gestión automática de infraestructura
- Integración con GitHub

**Desventajas:**
- **LIMITACIÓN CRÍTICA:** Timeout de 30 segundos en requests HTTP
- Procesamiento de audio puede tomar minutos → NO VIABLE
- Costos más altos para recursos necesarios

**Conclusión:** ❌ **No recomendado** para esta aplicación

---

#### **Opción D: Railway / Render**

**Ventajas:**
- Similar a Heroku pero más flexible
- Pricing más competitivo
- Soporte para procesos largos

**Desventajas:**
- Menos maduro que AWS/DigitalOcean
- Recursos limitados en planes básicos

**Plan Recomendado:**
- Railway Pro: ~$20/mes + uso
- Render Pro: ~$25/mes

**Despliegue estimado:** 2-3 horas

---

### 4.2 Recomendación Final

**Para el primer prototipo: DigitalOcean**

**Razones:**
1. Balance costo/beneficio óptimo
2. Documentación clara para configuración manual
3. Control completo del servidor
4. Fácil migración a otras plataformas si es necesario
5. Snapshots para respaldos rápidos

---

## 5. Plan de Migración Detallado

### 5.1 Fase 1: Preparación del Servidor (Día 1)

#### **Paso 1.1: Crear y Configurar Droplet**

```bash
# En DigitalOcean:
# - Crear Droplet Ubuntu 22.04 LTS
# - Seleccionar: 8GB RAM / 4 vCPUs
# - Región: Más cercana a usuarios (ej: NYC, SFO)
# - SSH key: Configurar tu llave pública
```

#### **Paso 1.2: Configuración Inicial del Servidor**

```bash
# Conectar vía SSH
ssh root@YOUR_SERVER_IP

# Actualizar sistema
apt update && apt upgrade -y

# Crear usuario no-root
adduser atmuser
usermod -aG sudo atmuser
su - atmuser

# Configurar firewall
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

#### **Paso 1.3: Instalar Software Base**

```bash
# Python y herramientas de desarrollo
sudo apt install -y python3.10 python3.10-venv python3-pip
sudo apt install -y build-essential git curl wget

# FFmpeg (CRÍTICO para procesamiento de video)
sudo apt install -y ffmpeg

# Nginx (proxy reverso)
sudo apt install -y nginx

# Supervisor (gestión de procesos)
sudo apt install -y supervisor

# Verificar instalaciones
python3 --version  # Debe ser 3.10+
ffmpeg -version
nginx -v
```

**Tiempo estimado:** 30-45 minutos

---

### 5.2 Fase 2: Despliegue de la Aplicación (Día 1-2)

#### **Paso 2.1: Clonar Repositorio**

```bash
# En el servidor
cd /home/atmuser
git clone https://github.com/TU_USUARIO/ATM_01.git
cd ATM_01
```

**NOTA:** Asegúrate de tener el repositorio en GitHub primero. Si no:

```bash
# En tu máquina local
cd "c:\Users\evillarreal\OneDrive - Infinite Computer Solutions (India) Limited\Documents\08 GitHub\ATM_01"
git remote add origin https://github.com/TU_USUARIO/ATM_01.git
git push -u origin master
```

#### **Paso 2.2: Configurar Entorno Python**

```bash
# Crear virtual environment
python3 -m venv venv
source venv/bin/activate

# Actualizar pip
pip install --upgrade pip

# Instalar dependencias
pip install -r requirements.txt
pip install -r requirements_flask.txt

# Instalar gunicorn (servidor WSGI para producción)
pip install gunicorn
```

**Tiempo estimado:** 15-30 minutos (dependiendo de descarga de PyTorch)

#### **Paso 2.3: Configurar Variables de Entorno**

```bash
# Crear archivo .env en el servidor
nano .env
```

Contenido del `.env` (usa los tokens del servidor, NO los de desarrollo):

```bash
# Hugging Face token (necesario)
HUGGINGFACE_TOKEN=hf_XXXXXXXXXXXXXXXXXXXXXXX

# Ollama API key (opcional para minutas)
OLLAMA_API_KEY=XXXXXXXXXXXXXXXXXXXXXXX

# Flask configuration
FLASK_ENV=production
SECRET_KEY=GENERA_UNA_CLAVE_SECRETA_AQUI
```

Para generar SECRET_KEY:
```bash
python3 -c 'import secrets; print(secrets.token_hex(32))'
```

**IMPORTANTE:** NO subas el archivo `.env` a GitHub. Ya está en `.gitignore`.

#### **Paso 2.4: Crear Carpetas Necesarias**

```bash
# Carpeta para uploads (temporal)
mkdir -p uploads
chmod 755 uploads

# Carpeta para logs
mkdir -p logs
```

#### **Paso 2.5: Configurar FFmpeg**

```bash
# Verificar que FFmpeg esté disponible globalmente
which ffmpeg  # Debe mostrar /usr/bin/ffmpeg

# Si usas FFmpeg personalizado en codecs/, crear symlink
# (Solo si es necesario)
sudo ln -s /home/atmuser/ATM_01/codecs/ffmpeg /usr/local/bin/ffmpeg
```

**Tiempo estimado:** 10 minutos

---

### 5.3 Fase 3: Configuración de Servidor Web (Día 2)

#### **Paso 3.1: Configurar Gunicorn**

Crear archivo de configuración de Gunicorn:

```bash
nano /home/atmuser/ATM_01/gunicorn_config.py
```

Contenido:

```python
# Gunicorn configuration file
import multiprocessing

bind = "127.0.0.1:8000"
workers = 2  # Pocas workers porque cada proceso consume mucha RAM
worker_class = "sync"
timeout = 600  # 10 minutos (procesamiento puede ser largo)
keepalive = 5
accesslog = "/home/atmuser/ATM_01/logs/gunicorn_access.log"
errorlog = "/home/atmuser/ATM_01/logs/gunicorn_error.log"
loglevel = "info"
```

#### **Paso 3.2: Configurar Supervisor**

Crear archivo de configuración:

```bash
sudo nano /etc/supervisor/conf.d/atm.conf
```

Contenido:

```ini
[program:atm]
directory=/home/atmuser/ATM_01
command=/home/atmuser/ATM_01/venv/bin/gunicorn -c gunicorn_config.py app:app
user=atmuser
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/home/atmuser/ATM_01/logs/supervisor.log
environment=PATH="/home/atmuser/ATM_01/venv/bin"
```

Activar y iniciar:

```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start atm
sudo supervisorctl status atm  # Debe mostrar "RUNNING"
```

#### **Paso 3.3: Configurar Nginx**

```bash
sudo nano /etc/nginx/sites-available/atm
```

Contenido:

```nginx
server {
    listen 80;
    server_name tu-dominio.com;  # O la IP del servidor

    client_max_body_size 600M;  # Permitir uploads grandes

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Para Server-Sent Events
        proxy_buffering off;
        proxy_cache off;
        proxy_set_header Connection '';
        proxy_http_version 1.1;
        chunked_transfer_encoding off;
    }

    location /static {
        alias /home/atmuser/ATM_01/static;
        expires 30d;
    }
}
```

Habilitar sitio:

```bash
sudo ln -s /etc/nginx/sites-available/atm /etc/nginx/sites-enabled/
sudo nginx -t  # Verificar configuración
sudo systemctl restart nginx
```

**Tiempo estimado:** 30 minutos

---

### 5.4 Fase 4: Configuración de Dominio y SSL (Día 2-3)

#### **Opción A: Usar Dominio Propio**

1. **Comprar dominio** (ej: Namecheap, GoDaddy) ~$10-15/año
2. **Configurar DNS:**
   - Crear registro A apuntando a IP del servidor
   - Esperar propagación (5min - 48hrs, usualmente ~1hr)

3. **Instalar certificado SSL con Certbot:**

```bash
# Instalar Certbot
sudo apt install -y certbot python3-certbot-nginx

# Obtener certificado (reemplaza tu-dominio.com)
sudo certbot --nginx -d tu-dominio.com

# Certbot configurará auto-renovación
sudo certbot renew --dry-run  # Probar renovación
```

#### **Opción B: Usar IP del Servidor (Temporal)**

- Acceder directamente vía `http://YOUR_SERVER_IP`
- **Limitación:** No se puede usar HTTPS sin dominio
- **Recomendación:** Solo para pruebas iniciales

**Tiempo estimado:** 2-24 horas (dependiendo de propagación DNS)

---

### 5.5 Fase 5: Pruebas y Verificación (Día 3)

#### **Checklist de Verificación**

```bash
# 1. Verificar que Supervisor esté ejecutando la app
sudo supervisorctl status atm
# Debe mostrar: atm RUNNING pid XXXX, uptime X:XX:XX

# 2. Verificar logs
tail -f /home/atmuser/ATM_01/logs/gunicorn_error.log
tail -f /home/atmuser/ATM_01/logs/supervisor.log

# 3. Verificar Nginx
sudo systemctl status nginx
# Debe mostrar: active (running)

# 4. Probar acceso web
curl http://localhost:8000
# Debe retornar HTML

curl http://YOUR_SERVER_IP
# Debe retornar HTML
```

#### **Pruebas Funcionales**

1. **Acceder desde navegador:** `http://tu-dominio.com` o `http://IP`
2. **Verificar carga de interfaz:** Interfaz debe mostrarse correctamente
3. **Test de upload:** Subir archivo de audio pequeño (~5MB)
4. **Verificar logs en tiempo real:** Los logs deben actualizarse en el navegador
5. **Descargar resultados:** Links de descarga deben funcionar
6. **Test con video:** Subir video y verificar conversión a audio
7. **Test de generación de minutas:** Con Ollama token válido

#### **Monitoreo de Recursos**

```bash
# Monitorear uso de CPU/RAM durante procesamiento
htop

# Monitorear espacio en disco
df -h

# Verificar logs de errores
grep -i error /home/atmuser/ATM_01/logs/*.log
```

**Tiempo estimado:** 2-4 horas

---

## 6. Configuraciones Adicionales de Producción

### 6.1 Seguridad

#### **Configurar Límites de Rate Limiting (Nginx)**

```nginx
# En /etc/nginx/sites-available/atm
# Agregar antes del bloque server:

limit_req_zone $binary_remote_addr zone=upload:10m rate=2r/m;

# Dentro del bloque location /:
limit_req zone=upload burst=5;
```

Esto limita a 2 requests por minuto por IP (previene abuso).

#### **Configurar Fail2ban (Opcional)**

```bash
sudo apt install -y fail2ban
sudo systemctl enable fail2ban
sudo systemctl start fail2ban
```

#### **Restringir Acceso SSH**

```bash
# Editar configuración SSH
sudo nano /etc/ssh/sshd_config

# Cambiar:
PermitRootLogin no
PasswordAuthentication no  # Solo SSH keys

sudo systemctl restart sshd
```

### 6.2 Backups Automáticos

#### **Script de Backup**

```bash
# Crear script
nano /home/atmuser/backup.sh
```

Contenido:

```bash
#!/bin/bash
BACKUP_DIR="/home/atmuser/backups"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Backup de código (sin venv)
tar -czf $BACKUP_DIR/atm_code_$DATE.tar.gz \
    --exclude='venv' \
    --exclude='uploads/*' \
    --exclude='__pycache__' \
    /home/atmuser/ATM_01

# Backup de .env
cp /home/atmuser/ATM_01/.env $BACKUP_DIR/env_$DATE.backup

# Eliminar backups antiguos (más de 7 días)
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "Backup completado: $DATE"
```

Hacer ejecutable y programar:

```bash
chmod +x /home/atmuser/backup.sh

# Agregar a crontab (cada día a las 3 AM)
crontab -e
# Agregar línea:
0 3 * * * /home/atmuser/backup.sh >> /home/atmuser/backup.log 2>&1
```

### 6.3 Limpieza Automática de Uploads

```bash
# Crear script de limpieza
nano /home/atmuser/cleanup_uploads.sh
```

Contenido:

```bash
#!/bin/bash
# Eliminar archivos en uploads/ más antiguos de 24 horas
find /home/atmuser/ATM_01/uploads -type f -mtime +1 -delete
echo "Cleanup ejecutado: $(date)"
```

Programar:

```bash
chmod +x /home/atmuser/cleanup_uploads.sh

# Ejecutar cada 6 horas
crontab -e
# Agregar:
0 */6 * * * /home/atmuser/cleanup_uploads.sh >> /home/atmuser/cleanup.log 2>&1
```

### 6.4 Monitoreo y Alertas

#### **Configurar Email de Alertas (Opcional)**

```bash
# Instalar msmtp para enviar emails
sudo apt install -y msmtp msmtp-mta

# Configurar (ejemplo con Gmail)
nano ~/.msmtprc
```

Contenido:

```
defaults
auth           on
tls            on
tls_trust_file /etc/ssl/certs/ca-certificates.crt
logfile        ~/.msmtp.log

account        gmail
host           smtp.gmail.com
port           587
from           tu-email@gmail.com
user           tu-email@gmail.com
password       tu-app-password

account default : gmail
```

---

## 7. Estimación de Costos Mensuales

### 7.1 Opción DigitalOcean (Recomendada)

| Servicio | Especificación | Costo Mensual |
|----------|----------------|---------------|
| Droplet | 8GB RAM / 4 vCPUs | $48 |
| Almacenamiento adicional | Spaces 250GB (opcional) | $5 |
| Bandwidth | 5TB incluido | $0 |
| Snapshots/Backups | Semanales (opcional) | $10 |
| **Total Mínimo** | | **$48** |
| **Total Recomendado** | | **$63** |

### 7.2 Costos Adicionales

- **Dominio:** $10-15/año (~$1.25/mes)
- **Certificado SSL:** $0 (Let's Encrypt gratuito)
- **Emails transaccionales:** $0 (si usas Gmail/SMTP propio)

**TOTAL ESTIMADO:** $50-65/mes

---

## 8. Cronograma de Implementación

### Cronograma Detallado (3 días)

| Día | Fase | Actividades | Tiempo Estimado |
|-----|------|-------------|-----------------|
| **Día 1** | Preparación | Crear servidor, configuración inicial, instalar software | 4 horas |
| **Día 1-2** | Despliegue | Clonar repo, instalar dependencias, configurar env | 3 horas |
| **Día 2** | Servidor Web | Configurar Gunicorn, Supervisor, Nginx | 2 horas |
| **Día 2-3** | Dominio/SSL | Configurar DNS, instalar certificado | 1-24 horas |
| **Día 3** | Pruebas | Verificación funcional, ajustes | 4 horas |
| **Post** | Optimización | Seguridad, backups, monitoreo | 2-4 horas |

**TOTAL:** 16-40 horas de trabajo activo (+ tiempos de espera DNS)

---

## 9. Riesgos y Mitigaciones

### 9.1 Riesgos Técnicos

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| Falta de RAM durante procesamiento | Alta | Alto | Limitar uploads simultáneos, aumentar swap |
| Timeout en procesamiento largo | Media | Alto | Aumentar timeout Nginx/Gunicorn |
| Llenado de disco (uploads) | Alta | Medio | Script de limpieza automática |
| Dependencias de Python incompatibles | Baja | Alto | Usar virtual environment, fijar versiones |
| FFmpeg no disponible | Baja | Crítico | Verificar instalación en setup |

### 9.2 Riesgos de Seguridad

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| Upload de archivos maliciosos | Media | Alto | Validación de extensiones, sandboxing |
| Abuso de recursos (DoS) | Media | Alto | Rate limiting, monitoreo |
| Exposición de tokens en logs | Baja | Crítico | Sanitizar logs, no loguear tokens |
| Acceso no autorizado | Baja | Alto | Firewall, fail2ban, SSH keys only |

---

## 10. Post-Migración

### 10.1 Checklist de Validación Final

- [ ] La aplicación responde en `http://tu-dominio.com`
- [ ] HTTPS funciona correctamente (certificado válido)
- [ ] Upload de archivos funciona (video y audio)
- [ ] Logs en tiempo real se actualizan en el navegador
- [ ] Transcripción se completa exitosamente
- [ ] Generación de minutas con IA funciona
- [ ] Descarga de archivos funciona
- [ ] Supervisor reinicia la app automáticamente si falla
- [ ] Backups automáticos programados
- [ ] Limpieza de uploads funciona
- [ ] Monitoreo de recursos configurado
- [ ] Documentación actualizada con URLs de producción

### 10.2 Tareas de Mantenimiento Recurrentes

#### Diarias
- Revisar logs de errores: `tail -f logs/gunicorn_error.log`
- Verificar espacio en disco: `df -h`

#### Semanales
- Revisar uso de recursos: `htop`
- Verificar backups: `ls -lh ~/backups/`
- Actualizar dependencias de seguridad: `sudo apt update && sudo apt upgrade`

#### Mensuales
- Renovar certificado SSL (automático con Certbot)
- Revisar y optimizar base de código
- Analizar logs de acceso para patrones de uso

---

## 11. Próximos Pasos (Post-Prototipo)

### 11.1 Mejoras Prioritarias

1. **Sistema de colas (Celery + Redis):**
   - Permitir procesamiento asíncrono
   - Múltiples usuarios simultáneos
   - Estimado: 8-16 horas de desarrollo

2. **Autenticación de usuarios:**
   - Registro/login
   - Historial de procesamiento por usuario
   - Estimado: 12-20 horas

3. **Base de datos (PostgreSQL):**
   - Tracking de jobs
   - Historial de procesamiento
   - Estadísticas de uso
   - Estimado: 8-12 horas

4. **Almacenamiento en cloud (S3/Spaces):**
   - Reducir carga en servidor
   - Mejor gestión de archivos grandes
   - Estimado: 4-8 horas

### 11.2 Optimizaciones Futuras

- Caché con Redis para transcripciones repetidas
- WebSockets para mejor performance en logs
- API REST para integraciones externas
- Dashboard de administración
- Soporte multi-idioma
- Integración con servicios de pago (Stripe)

---

## 12. Documentación de Referencia

### 12.1 Enlaces Útiles

**DigitalOcean:**
- Documentación: https://docs.digitalocean.com/
- Tutorial Flask: https://www.digitalocean.com/community/tutorials/how-to-serve-flask-applications-with-gunicorn-and-nginx-on-ubuntu-22-04
- Tutorial SSL: https://www.digitalocean.com/community/tutorials/how-to-secure-nginx-with-let-s-encrypt-on-ubuntu-22-04

**Flask:**
- Documentación oficial: https://flask.palletsprojects.com/
- Deployment options: https://flask.palletsprojects.com/en/3.0.x/deploying/

**Gunicorn:**
- Documentación: https://docs.gunicorn.org/en/stable/
- Configuration: https://docs.gunicorn.org/en/stable/settings.html

**Nginx:**
- Documentación: https://nginx.org/en/docs/
- Reverse proxy: https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/

**Supervisor:**
- Documentación: http://supervisord.org/
- Configuration: http://supervisord.org/configuration.html

### 12.2 Comandos Útiles para Administración

```bash
# Ver logs de la aplicación
tail -f ~/ATM_01/logs/gunicorn_error.log

# Reiniciar la aplicación
sudo supervisorctl restart atm

# Ver estado de servicios
sudo supervisorctl status
sudo systemctl status nginx
sudo systemctl status supervisor

# Verificar uso de recursos
htop
df -h
free -h

# Limpiar uploads manualmente
rm -rf ~/ATM_01/uploads/*

# Ver conexiones activas
netstat -tlnp

# Verificar firewall
sudo ufw status

# Renovar certificado SSL manualmente
sudo certbot renew
```

---

## 13. Contactos y Soporte

### 13.1 Recursos de Ayuda

**Problemas de Despliegue:**
- Documentación de DigitalOcean Community
- Stack Overflow (tag: flask, nginx, gunicorn)
- GitHub Issues del proyecto

**Problemas de Código:**
- Revisar logs en `~/ATM_01/logs/`
- Documentación de dependencias (PyTorch, Whisper, Pyannote)

### 13.2 Información de Contacto

**Desarrollador:** [Tu nombre]
**Email:** [Tu email]
**Repositorio:** https://github.com/TU_USUARIO/ATM_01

---

## 14. Conclusiones

Este plan proporciona una ruta clara para migrar la aplicación **Audio-to-Minutes** a un servidor en línea con las siguientes características:

✅ **Acceso público** vía HTTP/HTTPS
✅ **Seguridad básica** con SSL y firewall
✅ **Escalabilidad inicial** para usuarios concurrentes limitados
✅ **Mantenibilidad** con logs, backups y monitoreo
✅ **Costo razonable** (~$50-65/mes)

**Tiempo estimado total:** 3 días de trabajo activo
**Nivel de dificultad:** Intermedio
**Requisitos técnicos:** Conocimientos básicos de Linux y SSH

---

## Apéndice A: Comandos de Despliegue Rápido

Para referencia rápida, aquí están todos los comandos en secuencia:

```bash
# === EN EL SERVIDOR ===

# 1. Actualizar sistema
sudo apt update && sudo apt upgrade -y

# 2. Instalar software
sudo apt install -y python3.10 python3.10-venv python3-pip build-essential git curl wget ffmpeg nginx supervisor

# 3. Clonar repositorio
cd /home/atmuser
git clone https://github.com/TU_USUARIO/ATM_01.git
cd ATM_01

# 4. Configurar Python
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt -r requirements_flask.txt
pip install gunicorn

# 5. Configurar .env (editar con tus tokens)
nano .env

# 6. Crear carpetas
mkdir -p uploads logs

# 7. Configurar Gunicorn
nano gunicorn_config.py  # (copiar contenido del plan)

# 8. Configurar Supervisor
sudo nano /etc/supervisor/conf.d/atm.conf  # (copiar contenido del plan)
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start atm

# 9. Configurar Nginx
sudo nano /etc/nginx/sites-available/atm  # (copiar contenido del plan)
sudo ln -s /etc/nginx/sites-available/atm /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# 10. Configurar SSL (si tienes dominio)
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d tu-dominio.com

# 11. Verificar
sudo supervisorctl status atm
curl http://localhost:8000
```

---

**Fin del documento**
**Versión:** 1.0
**Última actualización:** 12 de diciembre de 2025

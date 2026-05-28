# Server Sentinel Pro
> Captura métricas de CPU, RAM y disco cada N segundos, dispara alertas a Telegram cuando superan umbrales y genera reportes HTML diarios.
> Monitoreo completo de servidor sin agentes externos ni suscripciones de pago.

## ¿Qué es esto?
Tres scripts Python para monitoreo continuo de servidores: captura de métricas en tiempo real, alertas automáticas a Telegram cuando hay valores críticos y reportes HTML diarios con estado general del servidor.

- `server-monitor.py` — Captura CPU, RAM y disco cada N segundos con psutil, registra alertas cuando superan umbrales y guarda todas las métricas en JSON
- `alert-telegram.py` — Envía notificaciones a Telegram con formato Markdown cuando una métrica cruza su umbral; incluye hostname, IP y estado del sistema en el mensaje
- `health-report.py` — Genera reporte HTML diario con CPU, RAM, disco, uptime y top 5 procesos; funciona con psutil o como fallback desde `/proc` en Linux

**Resultado:** Servidor monitoreado con alertas automáticas y reporte diario sin configurar Prometheus, Grafana ni ningún agente externo.

## ✓ Qué obtienes
- ✅ **Captura continua de métricas** — CPU por núcleo, RAM física + swap, disco con I/O stats; guarda en JSON actualizado en cada captura
- ✅ **Alertas a Telegram con contexto** — Mensaje en Markdown con hostname, IP, severidad escalada (medio/alto/crítico) y métricas actuales del sistema
- ✅ **Reporte HTML diario** — Estado general (OK/ADVERTENCIA/CRÍTICO), métricas de recursos, uptime y top 5 procesos por CPU
- ✅ **Sin dependencias externas obligatorias** — Funciona con solo psutil; health-report.py tiene fallback a `/proc` para Linux sin psutil
- ✅ **Modo dry-run en alertas** — Previsualiza el mensaje de Telegram sin enviarlo para verificar formato y contenido
- ✅ **Umbrales configurables por métrica** — CPU, RAM, disco y temperatura con niveles de advertencia y crítico independientes

## 📦 Qué incluye

### server-monitor.py
**Captura métricas de CPU, RAM y disco cada N segundos y las guarda en JSON con alertas en consola cuando superan umbrales.**

```bash
# Monitoreo básico: captura cada 30s indefinidamente
python server-monitor.py
# Monitoreo por 5 minutos con capturas cada 10 segundos
python server-monitor.py --interval 10 --duration 300 --output metricas.json
```

```python
DEFAULT_INTERVAL = 30          # segundos entre capturas de métricas
DEFAULT_DURATION = 0           # 0 = infinito; N = detener tras N segundos
DEFAULT_OUTPUT = "server_metrics.json"  # archivo JSON donde se guardan las métricas
ALERT_CPU_THRESHOLD = 85.0     # % de CPU para activar alerta en consola
ALERT_RAM_THRESHOLD = 85.0     # % de RAM para activar alerta en consola
ALERT_DISK_THRESHOLD = 90.0    # % de disco para activar alerta en consola
DEFAULT_DISK_PATH = "/"        # ruta del disco a monitorear (usa "C:\\" en Windows)
```

```bash
# Monitoreo básico con valores por defecto
python server-monitor.py

# Captura cada 10s durante 1 hora guardando en /var/log/metricas.json
python server-monitor.py --interval 10 --duration 3600 --output /var/log/metricas.json

# Monitorear disco específico en modo silencioso (sin output en consola)
python server-monitor.py --disk /home --interval 60 --quiet
```

```
═══════════════════════════════════════════════════════
🛡️   Server Sentinel Pro — Monitor de Sistema
    @felipotech · felipotech.com · v1.0.0
═══════════════════════════════════════════════════════
⚙️  Configuración:
   • Intervalo de captura: 30 segundos
   • Duración total:       ∞ (infinito)
   • Disco monitoreado:    /
   • Umbrales de alerta:   CPU 85% | RAM 85% | Disco 90%

▶️  Iniciando monitoreo... (Ctrl+C para detener)

📊 Captura #1 — 2025-01-15T14:30:00.123456
   🖥️  CPU:   23.4% uso  |  4 núcleos  |  2800.0 MHz
   🧠 RAM:   61.2% uso  |  2048 MB usados  |  1287 MB libres
   💾 Disco: 78.3% uso  |  156.23 GB usados  |  43.77 GB libres

📊 Captura #2 — 2025-01-15T14:30:30.456789
   🖥️  CPU:   87.1% uso  |  4 núcleos  |  2800.0 MHz
   🔴 ALERTA CPU: 87.1% (umbral: 85.0%)
   🧠 RAM:   63.4% uso  |  2119 MB usados  |  1216 MB libres

═══════════════════════════════════════════════════════
✅ Monitoreo finalizado — Resumen de sesión
═══════════════════════════════════════════════════════
   📊 Total capturas:  48
   🔴 Total alertas:   3
   💾 Datos guardados: server_metrics.json
```

### alert-telegram.py
**Envía alertas formateadas a Telegram con hostname, IP, severidad y estado del sistema cuando una métrica supera su umbral.**

```bash
# Enviar alerta de CPU al 95% con umbral de 90%
python alert-telegram.py --metric cpu --value 95 --threshold 90 \
  --token "123456:ABC-DEF" --chat-id "-100123456789"
```

```python
TELEGRAM_BOT_TOKEN_DEFAULT = ""    # token del bot (obtenido desde @BotFather)
TELEGRAM_CHAT_ID_DEFAULT = ""      # ID del chat o canal de destino
UMBRALES_DEFAULT = {
    "cpu": 90,           # % umbral para CPU
    "memoria": 85,       # % umbral para memoria RAM
    "disco": 80,         # % umbral para disco
    "temperatura": 75,   # °C umbral para temperatura
    "personalizado": 100 # umbral para métricas personalizadas
}
NOMBRE_PRODUCTO = "Server Sentinel Pro"  # nombre que aparece en el mensaje
TIMEOUT_SEGUNDOS = 10   # timeout para la petición HTTP a la API de Telegram
```

```bash
# Alerta de CPU con mensaje personalizado y métricas del sistema incluidas
python alert-telegram.py --metric cpu --value 95 --threshold 90 \
  --token "TOKEN" --chat-id "CHAT_ID" --message "Revisar proceso de indexación" --check-system

# Previsualizar mensaje sin enviar (dry-run)
python alert-telegram.py --metric memoria --value 88 --threshold 85 \
  --token "TOKEN" --chat-id "CHAT_ID" --dry-run

# Forzar envío aunque el valor no supere el umbral (para pruebas)
python alert-telegram.py --metric disco --value 75 --threshold 80 \
  --token "TOKEN" --chat-id "CHAT_ID" --force
```

```
═══════════════════════════════════════════════════════
  🚨 Server Sentinel Pro — Sistema de Alertas Telegram
═══════════════════════════════════════════════════════

⚙️  Validando configuración...
   ✅ Configuración válida

🔍 Verificando conexión con Telegram...
   ✅ Bot verificado: @mi_sentinel_bot

📝 Construyendo mensaje de alerta...
   ✅ Mensaje construido correctamente

📤 Enviando alerta a Telegram (chat: -100123456789)...
   ✅ Mensaje enviado exitosamente (ID: 1247)

═══════════════════════════════════════════════════════
  ✅ ALERTA ENVIADA EXITOSAMENTE
═══════════════════════════════════════════════════════
  📊 Métrica:    CPU
  📈 Valor:      95.0%
  ⚠️  Umbral:     90.0%
  🔴 Severidad:  CRITICO
  🖥️  Servidor:   prod-web-01
  💬 Chat ID:    -100123456789
═══════════════════════════════════════════════════════
```

### health-report.py
**Genera reporte HTML diario con CPU, RAM, disco, uptime y top 5 procesos por CPU; funciona con o sin psutil.**

```bash
# Generar reporte HTML en directorio por defecto
python3 health-report.py
# Guardar en ruta específica y abrir en navegador
python3 health-report.py --output /var/reports --open
```

```python
DIRECTORIO_REPORTES = "./reportes"          # directorio donde se guardan los reportes HTML
NOMBRE_BASE_REPORTE = "health-report"       # prefijo del nombre de archivo (se agrega fecha)
UMBRAL_CPU_ADVERTENCIA = 75.0               # % de CPU para estado advertencia
UMBRAL_CPU_CRITICO = 90.0                   # % de CPU para estado crítico
UMBRAL_RAM_ADVERTENCIA = 75.0               # % de RAM para estado advertencia
UMBRAL_RAM_CRITICO = 90.0                   # % de RAM para estado crítico
UMBRAL_DISCO_ADVERTENCIA = 80.0             # % de disco para estado advertencia
UMBRAL_DISCO_CRITICO = 95.0                 # % de disco para estado crítico
TITULO_REPORTE = "Server Sentinel Pro — Reporte de Salud"  # título del HTML
```

```bash
# Generar reporte con valores por defecto
python3 health-report.py

# Guardar en /var/reports y abrir automáticamente
python3 health-report.py --output /var/reports --open

# Mostrar detalles durante la generación
python3 health-report.py --output ./reportes --verbose
```

```
═══════════════════════════════════════════════════════
  Server Sentinel Pro — Generador de Reportes de Salud
═══════════════════════════════════════════════════════

[1/3] Recopilando métricas del sistema...
  → Midiendo uso de CPU...
  → Midiendo uso de RAM...
  → Midiendo uso de disco...
  → Obteniendo uptime del sistema...
  → Obteniendo lista de procesos...

[2/3] Generando reporte HTML...

[3/3] Guardando reporte en: /var/reports

═══════════════════════════════════════════════════════
  ✓ Reporte generado exitosamente
═══════════════════════════════════════════════════════
  Archivo  : /var/reports/health-report_2025-01-15_14-30-00.html
  Servidor : prod-web-01
  Fecha    : 15/01/2025 14:30:00
  Estado   : ⚡ ADVERTENCIA — Algunos recursos están elevados
═══════════════════════════════════════════════════════
```

## 🚀 Quickstart (10 minutos)

1. **Instalar psutil y verificar funcionamiento**
```bash
pip install psutil
python server-monitor.py --interval 5 --duration 30
```

2. **Crear bot de Telegram y probar alerta en dry-run**
```bash
# 1. Hablar con @BotFather en Telegram para obtener TOKEN
# 2. Obtener CHAT_ID hablando con el bot y usando la API getUpdates
python alert-telegram.py --metric cpu --value 95 --threshold 90 \
  --token "TU_TOKEN" --chat-id "TU_CHAT_ID" --dry-run
```

3. **Configurar monitoreo continuo y alertas reales**
```bash
# Verificar que el bot funciona antes del monitoreo real
python alert-telegram.py --metric cpu --value 95 --threshold 90 \
  --token "TU_TOKEN" --chat-id "TU_CHAT_ID" --force
# Iniciar monitoreo continuo en background
nohup python server-monitor.py --interval 30 --output /var/log/server_metrics.json &
```

4. **Generar primer reporte HTML y programar con cron**
```bash
python3 health-report.py --output /var/reports --open
# Agregar al crontab para reporte diario a las 8am
echo "0 8 * * * /usr/bin/python3 /opt/sentinel/health-report.py --output /var/reports" | crontab -
```

## 📈 Casos reales

**Escenario:** VPS de e-commerce con picos de CPU sin causa aparente durante la madrugada.

- `server-monitor.py` capturó 288 snapshots durante 24 horas (cada 5 minutos); los datos JSON mostraron picos de CPU al 97% entre las 2:00 y 3:00 AM con RAM estable, descartando fuga de memoria.
- `alert-telegram.py` integrado con un script cron envió 4 alertas con severidad "crítico" durante esa ventana, cada una con el hostname, IP y estado completo del sistema en el momento del pico.
- `health-report.py` generado al día siguiente mostró en el top 5 de procesos que `php-fpm` acaparaba el 94% de CPU; el proceso correspondía a un plugin de WooCommerce ejecutando exportaciones programadas.
- Resolución: mover las exportaciones a las 4:00 AM y limitar `pm.max_children` en PHP-FPM a 8. Sin este kit: los picos habrían continuado sin diagnóstico hasta afectar transacciones de clientes.

## ⚠️ Requisitos previos
- Python 3.6+
- `psutil` para métricas completas (health-report.py funciona sin él en Linux vía `/proc`)
- Linux, macOS o Windows
- Conexión a internet para `alert-telegram.py` (API de Telegram)

```bash
# Instalar dependencia principal
pip install psutil

# Verificar instalación
python -c "import psutil; print(psutil.__version__)"
```

## 🔍 Troubleshooting

**Error: `psutil no está instalado`**
```bash
pip install psutil
# Si pip no está disponible
python -m ensurepip --upgrade && python -m pip install psutil
# En sistemas con restricciones
pip install --user psutil
```

**Error: `El token del bot de Telegram es obligatorio (--token)`**
```bash
# Obtener token desde @BotFather en Telegram con el comando /newbot
# Obtener chat_id iniciando conversación con el bot y consultando:
curl "https://api.telegram.org/botTU_TOKEN/getUpdates"
# El chat_id aparece en el campo "chat" -> "id"
```

**health-report.py genera reporte pero muestra "No disponible" en todas las métricas**
```bash
# Verificar que psutil está instalado correctamente
python3 -c "import psutil; print(psutil.cpu_percent(interval=1))"
# Si falla, reinstalar
pip3 install --upgrade psutil
# En Linux sin psutil, verificar acceso a /proc
cat /proc/stat | head -3
cat /proc/meminfo | head -5
```

**Un servidor sin monitoreo no está funcionando bien: está funcionando y nadie lo sabe.**

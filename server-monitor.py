#!/usr/bin/env python3
# ============================================
# Nombre: server-monitor.py
# Propósito: Captura métricas de CPU, RAM y disco cada 30 segundos
# Autor: @felipotech · felipotech.com
# Versión: 1.0.0
# Uso: python server-monitor.py --interval 30 --duration 300 --output metricas.json
# ============================================

import argparse
import json
import os
import signal
import sys
import time
from datetime import datetime

# Verificar e importar psutil (requerido para métricas del sistema)
try:
    import psutil
except ImportError:
    print("❌ Error: psutil no está instalado.")
    print("   Instálalo con: pip install psutil")
    sys.exit(1)

# ── CONFIGURACIÓN ────────────────────────────
# Cambia estos valores según tu entorno

# Intervalo por defecto entre capturas (en segundos)
DEFAULT_INTERVAL = 30

# Duración total por defecto del monitoreo (en segundos, 0 = infinito)
DEFAULT_DURATION = 0

# Archivo de salida por defecto para guardar las métricas
DEFAULT_OUTPUT = "server_metrics.json"

# Umbral de alerta para CPU (porcentaje)
ALERT_CPU_THRESHOLD = 85.0

# Umbral de alerta para RAM (porcentaje)
ALERT_RAM_THRESHOLD = 85.0

# Umbral de alerta para disco (porcentaje)
ALERT_DISK_THRESHOLD = 90.0

# Ruta del disco a monitorear (usa "/" en Linux/Mac, "C:\\" en Windows)
DEFAULT_DISK_PATH = "/"

# ── CÓDIGO PRINCIPAL ─────────────────────────

# Variable global para controlar el bucle principal desde la señal de interrupción
monitoreo_activo = True


def manejar_senal_interrupcion(signum, frame):
    """
    Maneja la señal SIGINT (Ctrl+C) de forma elegante.
    Permite que el programa termine limpiamente mostrando el resumen final.
    """
    global monitoreo_activo
    print("\n\n⚠️  Señal de interrupción recibida. Finalizando monitoreo...")
    monitoreo_activo = False


def obtener_metricas_cpu():
    """
    Captura el uso actual de la CPU.
    Usa interval=1 para obtener una medición más precisa (promedio de 1 segundo).
    Retorna un diccionario con el porcentaje de uso por núcleo y el total.
    """
    try:
        # Porcentaje total de uso de CPU (promedio de todos los núcleos)
        uso_total = psutil.cpu_percent(interval=1)

        # Uso por cada núcleo individual
        uso_por_nucleo = psutil.cpu_percent(interval=None, percpu=True)

        # Información adicional de la CPU
        frecuencia = psutil.cpu_freq()
        frecuencia_mhz = round(frecuencia.current, 2) if frecuencia else None

        return {
            "uso_total_porcentaje": uso_total,
            "uso_por_nucleo": uso_por_nucleo,
            "nucleos_logicos": psutil.cpu_count(logical=True),
            "nucleos_fisicos": psutil.cpu_count(logical=False),
            "frecuencia_mhz": frecuencia_mhz,
            "alerta": uso_total >= ALERT_CPU_THRESHOLD
        }
    except Exception as e:
        # Si falla la captura de CPU, retornamos error sin detener el programa
        return {"error": f"No se pudo obtener métricas de CPU: {str(e)}"}


def obtener_metricas_ram():
    """
    Captura el uso actual de la memoria RAM.
    Incluye memoria virtual (RAM) y swap (memoria de intercambio en disco).
    Retorna los valores en MB para mejor legibilidad.
    """
    try:
        # Métricas de memoria RAM física
        ram = psutil.virtual_memory()

        # Métricas de memoria swap (paginación en disco)
        swap = psutil.swap_memory()

        # Convertir bytes a megabytes para mayor legibilidad
        mb = 1024 * 1024

        return {
            "ram": {
                "total_mb": round(ram.total / mb, 2),
                "disponible_mb": round(ram.available / mb, 2),
                "usado_mb": round(ram.used / mb, 2),
                "uso_porcentaje": ram.percent,
                "alerta": ram.percent >= ALERT_RAM_THRESHOLD
            },
            "swap": {
                "total_mb": round(swap.total / mb, 2),
                "usado_mb": round(swap.used / mb, 2),
                "libre_mb": round(swap.free / mb, 2),
                "uso_porcentaje": swap.percent
            }
        }
    except Exception as e:
        return {"error": f"No se pudo obtener métricas de RAM: {str(e)}"}


def obtener_metricas_disco(ruta_disco):
    """
    Captura el uso actual del disco para la ruta especificada.
    También incluye estadísticas de I/O del disco (lecturas/escrituras).
    Retorna los valores en GB para mejor legibilidad.
    """
    try:
        # Verificar que la ruta del disco existe
        if not os.path.exists(ruta_disco):
            return {"error": f"La ruta del disco '{ruta_disco}' no existe"}

        # Uso del disco en la ruta especificada
        disco = psutil.disk_usage(ruta_disco)

        # Estadísticas de I/O del disco (lecturas y escrituras totales)
        io_stats = psutil.disk_io_counters()

        # Convertir bytes a gigabytes para mayor legibilidad
        gb = 1024 * 1024 * 1024

        resultado = {
            "ruta": ruta_disco,
            "total_gb": round(disco.total / gb, 2),
            "usado_gb": round(disco.used / gb, 2),
            "libre_gb": round(disco.free / gb, 2),
            "uso_porcentaje": disco.percent,
            "alerta": disco.percent >= ALERT_DISK_THRESHOLD
        }

        # Agregar estadísticas de I/O si están disponibles
        if io_stats:
            resultado["io"] = {
                "lecturas_totales": io_stats.read_count,
                "escrituras_totales": io_stats.write_count,
                "bytes_leidos_mb": round(io_stats.read_bytes / (1024 * 1024), 2),
                "bytes_escritos_mb": round(io_stats.write_bytes / (1024 * 1024), 2)
            }

        return resultado
    except Exception as e:
        return {"error": f"No se pudo obtener métricas de disco: {str(e)}"}


def capturar_snapshot(ruta_disco):
    """
    Captura un snapshot completo de todas las métricas en un momento dado.
    Combina CPU, RAM y disco en un único registro con timestamp.
    Retorna un diccionario con todas las métricas y la hora de captura.
    """
    timestamp = datetime.now().isoformat()

    snapshot = {
        "timestamp": timestamp,
        "cpu": obtener_metricas_cpu(),
        "ram": obtener_metricas_ram(),
        "disco": obtener_metricas_disco(ruta_disco)
    }

    return snapshot


def verificar_alertas(snapshot):
    """
    Verifica si alguna métrica supera los umbrales de alerta configurados.
    Imprime advertencias en consola cuando se detectan valores críticos.
    Retorna True si hay alguna alerta activa.
    """
    hay_alerta = False

    # Verificar alerta de CPU
    cpu = snapshot.get("cpu", {})
    if cpu.get("alerta", False):
        print(f"   🔴 ALERTA CPU: {cpu.get('uso_total_porcentaje')}% (umbral: {ALERT_CPU_THRESHOLD}%)")
        hay_alerta = True

    # Verificar alerta de RAM
    ram_data = snapshot.get("ram", {})
    ram = ram_data.get("ram", {})
    if ram.get("alerta", False):
        print(f"   🔴 ALERTA RAM: {ram.get('uso_porcentaje')}% (umbral: {ALERT_RAM_THRESHOLD}%)")
        hay_alerta = True

    # Verificar alerta de disco
    disco = snapshot.get("disco", {})
    if disco.get("alerta", False):
        print(f"   🔴 ALERTA DISCO: {disco.get('uso_porcentaje')}% (umbral: {ALERT_DISK_THRESHOLD}%)")
        hay_alerta = True

    return hay_alerta


def imprimir_snapshot_consola(snapshot, numero_captura):
    """
    Imprime en consola un resumen legible del snapshot actual.
    Muestra los valores más importantes de forma compacta y clara.
    """
    ts = snapshot.get("timestamp", "")
    cpu = snapshot.get("cpu", {})
    ram_data = snapshot.get("ram", {})
    ram = ram_data.get("ram", {})
    disco = snapshot.get("disco", {})

    print(f"\n📊 Captura #{numero_captura} — {ts}")
    print(f"   🖥️  CPU:   {cpu.get('uso_total_porcentaje', 'N/A')}% uso  |  {cpu.get('nucleos_logicos', 'N/A')} núcleos  |  {cpu.get('frecuencia_mhz', 'N/A')} MHz")
    print(f"   🧠 RAM:   {ram.get('uso_porcentaje', 'N/A')}% uso  |  {ram.get('usado_mb', 'N/A')} MB usados  |  {ram.get('disponible_mb', 'N/A')} MB libres")
    print(f"   💾 Disco: {disco.get('uso_porcentaje', 'N/A')}% uso  |  {disco.get('usado_gb', 'N/A')} GB usados  |  {disco.get('libre_gb', 'N/A')} GB libres")


def guardar_metricas(metricas, archivo_salida):
    """
    Guarda todas las métricas capturadas en un archivo JSON.
    Incluye metadatos de la sesión de monitoreo para referencia futura.
    Sobrescribe el archivo en cada guardado para mantener el estado actualizado.
    """
    try:
        with open(archivo_salida, "w", encoding="utf-8") as f:
            json.dump(metricas, f, indent=2, ensure_ascii=False)
    except PermissionError:
        print(f"\n❌ Error: Sin permisos para escribir en '{archivo_salida}'")
        print("   Verifica los permisos del directorio o usa otra ruta con --output")
        raise
    except Exception as e:
        print(f"\n❌ Error al guardar métricas: {str(e)}")
        raise


def configurar_argumentos():
    """
    Configura y parsea los argumentos de línea de comandos con argparse.
    Define todos los parámetros configurables que el usuario puede pasar al script.
    """
    parser = argparse.ArgumentParser(
        prog="server-monitor.py",
        description="🛡️  Server Sentinel Pro — Monitor de métricas de sistema",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  python server-monitor.py
  python server-monitor.py --interval 10 --duration 60
  python server-monitor.py --interval 30 --output /var/log/metricas.json
  python server-monitor.py --disk /home --interval 15 --duration 300
        """
    )

    # Argumento: intervalo entre capturas
    parser.add_argument(
        "--interval",
        type=int,
        default=DEFAULT_INTERVAL,
        metavar="SEGUNDOS",
        help=f"Intervalo entre capturas en segundos (default: {DEFAULT_INTERVAL})"
    )

    # Argumento: duración total del monitoreo
    parser.add_argument(
        "--duration",
        type=int,
        default=DEFAULT_DURATION,
        metavar="SEGUNDOS",
        help=f"Duración total del monitoreo en segundos. 0 = infinito (default: {DEFAULT_DURATION})"
    )

    # Argumento: archivo de salida
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_OUTPUT,
        metavar="ARCHIVO",
        help=f"Archivo JSON de salida para guardar métricas (default: {DEFAULT_OUTPUT})"
    )

    # Argumento: ruta del disco a monitorear
    parser.add_argument(
        "--disk",
        type=str,
        default=DEFAULT_DISK_PATH,
        metavar="RUTA",
        help=f"Ruta del disco a monitorear (default: {DEFAULT_DISK_PATH})"
    )

    # Argumento: modo silencioso (sin output en consola)
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Modo silencioso: no muestra métricas en consola, solo guarda en archivo"
    )

    return parser.parse_args()


def main():
    """
    Función principal que orquesta todo el proceso de monitoreo.
    Inicializa la configuración, ejecuta el bucle de captura y genera el resumen final.
    """
    global monitoreo_activo

    # Registrar manejador de señal para Ctrl+C (permite salida limpia)
    signal.signal(signal.SIGINT, manejar_senal_interrupcion)

    # Parsear argumentos de línea de comandos
    args = configurar_argumentos()

    # Validar que el intervalo sea positivo
    if args.interval <= 0:
        print("❌ Error: El intervalo debe ser mayor que 0 segundos")
        sys.exit(1)

    # Validar que la duración sea no negativa
    if args.duration < 0:
        print("❌ Error: La duración no puede ser negativa")
        sys.exit(1)

    # ── Mensaje de inicio ──
    print("=" * 55)
    print("🛡️   Server Sentinel Pro — Monitor de Sistema")
    print("    @felipotech · felipotech.com · v1.0.0")
    print("=" * 55)
    print(f"⚙️  Configuración:")
    print(f"   • Intervalo de captura: {args.interval} segundos")
    print(f"   • Duración total:       {'∞ (infinito)' if args.duration == 0 else f'{args.duration} segundos'}")
    print(f"   • Disco monitoreado:    {args.disk}")
    print(f"   • Archivo de salida:    {args.output}")
    print(f"   • Umbrales de alerta:   CPU {ALERT_CPU_THRESHOLD}% | RAM {ALERT_RAM_THRESHOLD}% | Disco {ALERT_DISK_THRESHOLD}%")
    print("\n▶️  Iniciando monitoreo... (Ctrl+C para detener)\n")

    # Estructura principal que se guardará en el archivo JSON
    datos_sesion = {
        "producto": "Server Sentinel Pro",
        "version": "1.0.0",
        "autor": "@felipotech · felipotech.com",
        "sesion": {
            "inicio": datetime.now().isoformat(),
            "fin": None,
            "intervalo_segundos": args.interval,
            "duracion_configurada_segundos": args.duration,
            "disco_monitoreado": args.disk,
            "total_capturas": 0,
            "total_alertas": 0
        },
        "capturas": []
    }

    # Contadores de la sesión
    numero_captura = 0
    total_alertas = 0
    tiempo_inicio = time.time()

    # ── Bucle principal de monitoreo ──
    while monitoreo_activo:
        # Verificar si se alcanzó la duración máxima configurada
        if args.duration > 0:
            tiempo_transcurrido = time.time() - tiempo_inicio
            if tiempo_transcurrido >= args.duration:
                print(f"\n⏱️  Duración máxima de {args.duration}s alcanzada. Finalizando...")
                break

        try:
            # Incrementar contador de capturas
            numero_captura += 1

            # Capturar todas las métricas del sistema en este momento
            snapshot = capturar_snapshot(args.disk)

            # Agregar el snapshot a la lista de capturas de la sesión
            datos_sesion["capturas"].append(snapshot)

            # Mostrar métricas en consola (si no está en modo silencioso)
            if not args.quiet:
                imprimir_snapshot_consola(snapshot, numero_captura)

                # Verificar y mostrar alertas si hay valores críticos
                if verificar_alertas(snapshot):
                    total_alertas += 1

            # Guardar métricas actualizadas en el archivo JSON después de cada captura
            try:
                guardar_metricas(datos_sesion, args.output)
            except Exception:
                # Si falla el guardado, continuamos el monitoreo pero avisamos
                print(f"   ⚠️  Advertencia: No se pudo guardar en '{args.output}'")

            # Esperar el intervalo configurado antes de la siguiente captura
            # Usamos un bucle corto para poder responder a Ctrl+C más rápido
            tiempo_espera = args.interval
            while tiempo_espera > 0 and monitoreo_activo:
                # Verificar también si se alcanzó la duración máxima durante la espera
                if args.duration > 0:
                    tiempo_transcurrido = time.time() - tiempo_inicio
                    if tiempo_transcurrido >= args.duration:
                        monitoreo_activo = False
                        break
                time.sleep(min(1, tiempo_espera))
                tiempo_espera -= 1

        except Exception as e:
            # Capturar cualquier error inesperado durante la captura de métricas
            print(f"\n⚠️  Error en captura #{numero_captura}: {str(e)}")
            print("   Continuando con la siguiente captura...")
            time.sleep(args.interval)

    # ── Finalización y resumen ──
    tiempo_fin = datetime.now()
    tiempo_total = round(time.time() - tiempo_inicio, 2)

    # Actualizar metadatos de la sesión con los datos finales
    datos_sesion["sesion"]["fin"] = tiempo_fin.isoformat()
    datos_sesion["sesion"]["total_capturas"] = numero_captura
    datos_sesion["sesion"]["total_alertas"] = total_alertas
    datos_sesion["sesion"]["duracion_real_segundos"] = tiempo_total

    # Guardar el archivo final con todos los datos completos
    try:
        guardar_metricas(datos_sesion, args.output)
        archivo_guardado = True
    except Exception:
        archivo_guardado = False

    # Mostrar resumen final de la sesión de monitoreo
    print("\n" + "=" * 55)
    print("✅ Monitoreo finalizado — Resumen de sesión")
    print("=" * 55)
    print(f"   📅 Inicio:          {datos_sesion['sesion']['inicio']}")
    print(f"   📅 Fin:             {tiempo_fin.isoformat()}")
    print(f"   ⏱️  Duración total:  {tiempo_total} segundos")
    print(f"   📊 Total capturas:  {numero_captura}")
    print(f"   🔴 Total alertas:   {total_alertas}")

    if archivo_guardado:
        print(f"   💾 Datos guardados: {args.output}")
    else:
        print(f"   ❌ No se pudo guardar el archivo final: {args.output}")

    print("=" * 55)
    print("🛡️  Server Sentinel Pro — @felipotech · felipotech.com")
    print("=" * 55)


if __name__ == "__main__":
    main()
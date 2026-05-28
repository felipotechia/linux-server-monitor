#!/usr/bin/env python3
# ============================================
# Nombre: health-report.py
# Propósito: Genera reportes HTML diarios del estado del servidor
# Autor: @felipotech · felipotech.com
# Versión: 1.0.0
# Uso: python3 health-report.py --output /var/reports --open
# ============================================

import argparse
import os
import sys
import platform
import datetime
import socket

# ── CONFIGURACIÓN ────────────────────────────
# Cambia estos valores según tu entorno

# Directorio donde se guardarán los reportes HTML
DIRECTORIO_REPORTES = "./reportes"

# Nombre base del archivo de reporte (se agrega fecha automáticamente)
NOMBRE_BASE_REPORTE = "health-report"

# Umbrales de alerta para métricas del sistema
UMBRAL_CPU_ADVERTENCIA = 75.0       # % de uso de CPU para advertencia
UMBRAL_CPU_CRITICO = 90.0           # % de uso de CPU para estado crítico
UMBRAL_RAM_ADVERTENCIA = 75.0       # % de uso de RAM para advertencia
UMBRAL_RAM_CRITICO = 90.0           # % de uso de RAM para estado crítico
UMBRAL_DISCO_ADVERTENCIA = 80.0     # % de uso de disco para advertencia
UMBRAL_DISCO_CRITICO = 95.0         # % de uso de disco para estado crítico

# Título que aparecerá en el reporte HTML
TITULO_REPORTE = "Server Sentinel Pro — Reporte de Salud"

# ── CÓDIGO PRINCIPAL ─────────────────────────

def obtener_uso_cpu():
    """
    Intenta obtener el uso de CPU actual del sistema.
    Usa psutil si está disponible, sino intenta leer /proc/stat en Linux.
    Retorna un float con el porcentaje o None si no puede obtenerlo.
    """
    try:
        import psutil
        # psutil devuelve el porcentaje promedio en 1 segundo de intervalo
        uso = psutil.cpu_percent(interval=1)
        return round(uso, 1)
    except ImportError:
        pass

    # Fallback para Linux: leer /proc/stat dos veces y calcular diferencia
    try:
        if platform.system() == "Linux":
            def leer_cpu_stat():
                with open("/proc/stat", "r") as f:
                    linea = f.readline()
                partes = linea.split()
                # Los valores son: user, nice, system, idle, iowait, irq, softirq
                valores = [int(x) for x in partes[1:]]
                total = sum(valores)
                idle = valores[3]
                return total, idle

            import time
            total1, idle1 = leer_cpu_stat()
            time.sleep(0.5)
            total2, idle2 = leer_cpu_stat()

            delta_total = total2 - total1
            delta_idle = idle2 - idle1

            if delta_total == 0:
                return 0.0

            uso = 100.0 * (1.0 - delta_idle / delta_total)
            return round(uso, 1)
    except Exception:
        pass

    return None


def obtener_uso_ram():
    """
    Intenta obtener el uso de RAM del sistema.
    Usa psutil si está disponible, sino lee /proc/meminfo en Linux.
    Retorna un dict con total_mb, usado_mb, libre_mb, porcentaje o None.
    """
    try:
        import psutil
        mem = psutil.virtual_memory()
        return {
            "total_mb": round(mem.total / 1024 / 1024, 1),
            "usado_mb": round(mem.used / 1024 / 1024, 1),
            "libre_mb": round(mem.available / 1024 / 1024, 1),
            "porcentaje": round(mem.percent, 1)
        }
    except ImportError:
        pass

    # Fallback para Linux: leer /proc/meminfo
    try:
        if platform.system() == "Linux":
            datos = {}
            with open("/proc/meminfo", "r") as f:
                for linea in f:
                    partes = linea.split()
                    if len(partes) >= 2:
                        clave = partes[0].rstrip(":")
                        valor = int(partes[1])  # valor en kB
                        datos[clave] = valor

            total_kb = datos.get("MemTotal", 0)
            libre_kb = datos.get("MemAvailable", datos.get("MemFree", 0))
            usado_kb = total_kb - libre_kb

            if total_kb == 0:
                return None

            porcentaje = round(100.0 * usado_kb / total_kb, 1)

            return {
                "total_mb": round(total_kb / 1024, 1),
                "usado_mb": round(usado_kb / 1024, 1),
                "libre_mb": round(libre_kb / 1024, 1),
                "porcentaje": porcentaje
            }
    except Exception:
        pass

    return None


def obtener_uso_disco(ruta="/"):
    """
    Obtiene el uso del disco para la ruta indicada.
    Usa psutil si está disponible, sino usa os.statvfs (Unix).
    Retorna un dict con total_gb, usado_gb, libre_gb, porcentaje o None.
    """
    try:
        import psutil
        disco = psutil.disk_usage(ruta)
        return {
            "total_gb": round(disco.total / 1024 / 1024 / 1024, 2),
            "usado_gb": round(disco.used / 1024 / 1024 / 1024, 2),
            "libre_gb": round(disco.free / 1024 / 1024 / 1024, 2),
            "porcentaje": round(disco.percent, 1)
        }
    except ImportError:
        pass

    # Fallback con os.statvfs disponible en sistemas Unix/Linux/macOS
    try:
        stat = os.statvfs(ruta)
        total = stat.f_blocks * stat.f_frsize
        libre = stat.f_bavail * stat.f_frsize
        usado = total - libre

        if total == 0:
            return None

        porcentaje = round(100.0 * usado / total, 1)

        return {
            "total_gb": round(total / 1024 / 1024 / 1024, 2),
            "usado_gb": round(usado / 1024 / 1024 / 1024, 2),
            "libre_gb": round(libre / 1024 / 1024 / 1024, 2),
            "porcentaje": porcentaje
        }
    except Exception:
        pass

    return None


def obtener_uptime():
    """
    Obtiene el tiempo que lleva encendido el sistema.
    Usa psutil si está disponible, sino lee /proc/uptime en Linux.
    Retorna un string formateado con días, horas, minutos.
    """
    try:
        import psutil
        import time
        # boot_time retorna timestamp Unix del último arranque
        boot_timestamp = psutil.boot_time()
        segundos_uptime = time.time() - boot_timestamp
    except ImportError:
        try:
            if platform.system() == "Linux":
                with open("/proc/uptime", "r") as f:
                    segundos_uptime = float(f.read().split()[0])
            else:
                return "No disponible"
        except Exception:
            return "No disponible"

    # Convertir segundos totales a formato legible
    segundos_uptime = int(segundos_uptime)
    dias = segundos_uptime // 86400
    horas = (segundos_uptime % 86400) // 3600
    minutos = (segundos_uptime % 3600) // 60

    partes = []
    if dias > 0:
        partes.append(f"{dias}d")
    if horas > 0:
        partes.append(f"{horas}h")
    partes.append(f"{minutos}m")

    return " ".join(partes)


def obtener_procesos_top():
    """
    Obtiene los 5 procesos que más CPU consumen.
    Solo funciona si psutil está instalado.
    Retorna una lista de dicts o lista vacía.
    """
    try:
        import psutil
        procesos = []

        # Iterar sobre todos los procesos del sistema
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = proc.info
                procesos.append({
                    "pid": info['pid'],
                    "nombre": info['name'] or "desconocido",
                    "cpu": round(info['cpu_percent'] or 0.0, 1),
                    "ram": round(info['memory_percent'] or 0.0, 1)
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # Proceso puede haber terminado o no tener permisos
                continue

        # Ordenar por uso de CPU descendente y tomar los top 5
        procesos.sort(key=lambda x: x['cpu'], reverse=True)
        return procesos[:5]

    except ImportError:
        return []


def determinar_estado(valor, umbral_advertencia, umbral_critico):
    """
    Determina el estado de una métrica según sus umbrales configurados.
    Retorna 'ok', 'advertencia' o 'critico' según corresponda.
    """
    if valor is None:
        return "desconocido"
    if valor >= umbral_critico:
        return "critico"
    if valor >= umbral_advertencia:
        return "advertencia"
    return "ok"


def color_estado(estado):
    """
    Retorna un color HTML básico según el estado de la métrica.
    Mantiene el HTML simple y funcional.
    """
    colores = {
        "ok": "#2e7d32",           # verde oscuro
        "advertencia": "#f57f17",  # naranja
        "critico": "#c62828",      # rojo
        "desconocido": "#757575"   # gris
    }
    return colores.get(estado, "#000000")


def recopilar_metricas():
    """
    Recopila todas las métricas del sistema en un solo paso.
    Centraliza la recolección para facilitar el manejo de errores.
    Retorna un dict con todas las métricas disponibles.
    """
    print("  → Recopilando métricas del sistema...")

    metricas = {
        "timestamp": datetime.datetime.now(),
        "hostname": socket.gethostname(),
        "sistema_operativo": f"{platform.system()} {platform.release()}",
        "arquitectura": platform.machine(),
        "python_version": platform.python_version(),
        "cpu": None,
        "ram": None,
        "disco": None,
        "uptime": "No disponible",
        "procesos_top": []
    }

    # Obtener cada métrica de forma independiente para no fallar todo si una falla
    try:
        print("  → Midiendo uso de CPU...")
        metricas["cpu"] = obtener_uso_cpu()
    except Exception as e:
        print(f"  ⚠ No se pudo obtener CPU: {e}")

    try:
        print("  → Midiendo uso de RAM...")
        metricas["ram"] = obtener_uso_ram()
    except Exception as e:
        print(f"  ⚠ No se pudo obtener RAM: {e}")

    try:
        print("  → Midiendo uso de disco...")
        metricas["disco"] = obtener_uso_disco("/")
    except Exception as e:
        print(f"  ⚠ No se pudo obtener disco: {e}")

    try:
        print("  → Obteniendo uptime del sistema...")
        metricas["uptime"] = obtener_uptime()
    except Exception as e:
        print(f"  ⚠ No se pudo obtener uptime: {e}")

    try:
        print("  → Obteniendo lista de procesos...")
        metricas["procesos_top"] = obtener_procesos_top()
    except Exception as e:
        print(f"  ⚠ No se pudo obtener procesos: {e}")

    return metricas


def generar_html(metricas):
    """
    Genera el contenido HTML del reporte a partir de las métricas recopiladas.
    El HTML es intencionalmente simple para garantizar compatibilidad.
    Retorna un string con el HTML completo.
    """
    ahora = metricas["timestamp"]
    fecha_formateada = ahora.strftime("%d/%m/%Y %H:%M:%S")

    # Determinar estados de cada métrica según umbrales configurados
    estado_cpu = determinar_estado(
        metricas["cpu"], UMBRAL_CPU_ADVERTENCIA, UMBRAL_CPU_CRITICO
    )
    estado_ram = determinar_estado(
        metricas["ram"]["porcentaje"] if metricas["ram"] else None,
        UMBRAL_RAM_ADVERTENCIA, UMBRAL_RAM_CRITICO
    )
    estado_disco = determinar_estado(
        metricas["disco"]["porcentaje"] if metricas["disco"] else None,
        UMBRAL_DISCO_ADVERTENCIA, UMBRAL_DISCO_CRITICO
    )

    # Estado general: el peor de todos los estados individuales
    estados = [estado_cpu, estado_ram, estado_disco]
    if "critico" in estados:
        estado_general = "CRÍTICO"
        color_general = color_estado("critico")
    elif "advertencia" in estados:
        estado_general = "ADVERTENCIA"
        color_general = color_estado("advertencia")
    elif "desconocido" in estados and "ok" not in estados:
        estado_general = "DESCONOCIDO"
        color_general = color_estado("desconocido")
    else:
        estado_general = "OK"
        color_general = color_estado("ok")

    # Construir filas de la tabla de procesos
    filas_procesos = ""
    if metricas["procesos_top"]:
        for proc in metricas["procesos_top"]:
            filas_procesos += (
                f"<tr>"
                f"<td>{proc['pid']}</td>"
                f"<td>{proc['nombre']}</td>"
                f"<td>{proc['cpu']}%</td>"
                f"<td>{proc['ram']}%</td>"
                f"</tr>\n"
            )
    else:
        filas_procesos = "<tr><td colspan='4'>No disponible (requiere psutil)</td></tr>"

    # Formatear valores de RAM
    if metricas["ram"]:
        ram_texto = (
            f"{metricas['ram']['usado_mb']} MB usados / "
            f"{metricas['ram']['total_mb']} MB totales "
            f"({metricas['ram']['porcentaje']}%)"
        )
        ram_porcentaje = metricas['ram']['porcentaje']
    else:
        ram_texto = "No disponible"
        ram_porcentaje = None

    # Formatear valores de disco
    if metricas["disco"]:
        disco_texto = (
            f"{metricas['disco']['usado_gb']} GB usados / "
            f"{metricas['disco']['total_gb']} GB totales "
            f"({metricas['disco']['porcentaje']}%)"
        )
        disco_porcentaje = metricas['disco']['porcentaje']
    else:
        disco_texto = "No disponible"
        disco_porcentaje = None

    # Formatear CPU
    cpu_texto = f"{metricas['cpu']}%" if metricas["cpu"] is not None else "No disponible"

    # Construir el HTML completo de forma minimalista
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>{TITULO_REPORTE}</title>
<style>
  body {{ font-family: monospace; margin: 20px; background: #f5f5f5; color: #222; }}
  h1 {{ color: #1a237e; }}
  h2 {{ color: #333; border-bottom: 1px solid #ccc; padding-bottom: 4px; }}
  table {{ border-collapse: collapse; width: 100%; max-width: 700px; }}
  th, td {{ border: 1px solid #bbb; padding: 6px 10px; text-align: left; }}
  th {{ background: #e8eaf6; }}
  .estado {{ font-weight: bold; font-size: 1.1em; }}
  .badge {{ display: inline-block; padding: 4px 10px; border-radius: 4px;
            color: white; font-weight: bold; }}
  .seccion {{ background: white; border: 1px solid #ddd; padding: 15px;
              margin-bottom: 15px; max-width: 700px; }}
  .footer {{ color: #888; font-size: 0.85em; margin-top: 20px; }}
</style>
</head>
<body>

<h1>🖥 {TITULO_REPORTE}</h1>
<p><strong>Generado:</strong> {fecha_formateada}</p>

<div class="seccion">
<h2>Estado General</h2>
<p class="estado">
  <span class="badge" style="background:{color_general};">{estado_general}</span>
</p>
</div>

<div class="seccion">
<h2>Información del Sistema</h2>
<table>
  <tr><th>Campo</th><th>Valor</th></tr>
  <tr><td>Hostname</td><td>{metricas['hostname']}</td></tr>
  <tr><td>Sistema Operativo</td><td>{metricas['sistema_operativo']}</td></tr>
  <tr><td>Arquitectura</td><td>{metricas['arquitectura']}</td></tr>
  <tr><td>Python</td><td>{metricas['python_version']}</td></tr>
  <tr><td>Uptime</td><td>{metricas['uptime']}</td></tr>
</table>
</div>

<div class="seccion">
<h2>Métricas de Recursos</h2>
<table>
  <tr><th>Recurso</th><th>Valor</th><th>Estado</th></tr>
  <tr>
    <td>CPU</td>
    <td>{cpu_texto}</td>
    <td><span class="badge" style="background:{color_estado(estado_cpu)};">{estado_cpu.upper()}</span></td>
  </tr>
  <tr>
    <td>RAM</td>
    <td>{ram_texto}</td>
    <td><span class="badge" style="background:{color_estado(estado_ram)};">{estado_ram.upper()}</span></td>
  </tr>
  <tr>
    <td>Disco (/)</td>
    <td>{disco_texto}</td>
    <td><span class="badge" style="background:{color_estado(estado_disco)};">{estado_disco.upper()}</span></td>
  </tr>
</table>
</div>

<div class="seccion">
<h2>Top 5 Procesos por CPU</h2>
<table>
  <tr><th>PID</th><th>Nombre</th><th>CPU</th><th>RAM</th></tr>
  {filas_procesos}
</table>
</div>

<div class="footer">
  <p>Generado por Server Sentinel Pro · felipotech.com</p>
</div>

</body>
</html>"""

    return html


def guardar_reporte(html, directorio_salida):
    """
    Guarda el HTML generado en un archivo con nombre basado en la fecha actual.
    Crea el directorio de salida si no existe.
    Retorna la ruta completa del archivo creado.
    """
    # Crear directorio si no existe
    if not os.path.exists(directorio_salida):
        os.makedirs(directorio_salida)
        print(f"  → Directorio creado: {directorio_salida}")

    # Nombre del archivo incluye fecha para identificación diaria
    fecha_hoy = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    nombre_archivo = f"{NOMBRE_BASE_REPORTE}_{fecha_hoy}.html"
    ruta_completa = os.path.join(directorio_salida, nombre_archivo)

    # Escribir el archivo HTML con codificación UTF-8
    with open(ruta_completa, "w", encoding="utf-8") as f:
        f.write(html)

    return ruta_completa


def abrir_en_navegador(ruta_archivo):
    """
    Intenta abrir el reporte en el navegador por defecto del sistema.
    Usa el módulo webbrowser de la biblioteca estándar de Python.
    """
    try:
        import webbrowser
        # Convertir a ruta absoluta para que el navegador la encuentre
        ruta_absoluta = os.path.abspath(ruta_archivo)
        url = f"file://{ruta_absoluta}"
        webbrowser.open(url)
        print(f"  → Reporte abierto en el navegador.")
    except Exception as e:
        print(f"  ⚠ No se pudo abrir el navegador automáticamente: {e}")
        print(f"     Puedes abrir manualmente: {ruta_archivo}")


def configurar_argumentos():
    """
    Configura y retorna el parser de argumentos de línea de comandos.
    Permite personalizar el comportamiento sin editar el código.
    """
    parser = argparse.ArgumentParser(
        description="Server Sentinel Pro — Genera reportes HTML del estado del servidor.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Ejemplos:\n"
            "  python3 health-report.py\n"
            "  python3 health-report.py --output /var/reports\n"
            "  python3 health-report.py --output ./reportes --open\n"
            "  python3 health-report.py --output ./reportes --open --verbose\n"
        )
    )

    parser.add_argument(
        "--output",
        default=DIRECTORIO_REPORTES,
        metavar="DIRECTORIO",
        help=f"Directorio donde guardar el reporte (default: {DIRECTORIO_REPORTES})"
    )

    parser.add_argument(
        "--open",
        action="store_true",
        help="Abrir el reporte en el navegador al terminar"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Mostrar información adicional durante la ejecución"
    )

    return parser


def main():
    """
    Función principal que orquesta la generación del reporte.
    Sigue el flujo: argumentos → métricas → HTML → guardar → (abrir).
    """
    # Parsear los argumentos de la línea de comandos
    parser = configurar_argumentos()
    args = parser.parse_args()

    print("=" * 55)
    print("  Server Sentinel Pro — Generador de Reportes de Salud")
    print("=" * 55)
    print()

    # Paso 1: Recopilar todas las métricas del sistema
    print("[1/3] Recopilando métricas del sistema...")
    try:
        metricas = recopilar_metricas()
    except Exception as e:
        print(f"\n✗ Error al recopilar métricas: {e}")
        sys.exit(1)

    # Mostrar resumen de métricas si verbose está activo
    if args.verbose:
        print()
        print("  Métricas obtenidas:")
        print(f"    Hostname : {metricas['hostname']}")
        print(f"    CPU      : {metricas['cpu']}%" if metricas['cpu'] is not None else "    CPU      : No disponible")
        if metricas['ram']:
            print(f"    RAM      : {metricas['ram']['porcentaje']}%")
        else:
            print("    RAM      : No disponible")
        if metricas['disco']:
            print(f"    Disco    : {metricas['disco']['porcentaje']}%")
        else:
            print("    Disco    : No disponible")
        print(f"    Uptime   : {metricas['uptime']}")
    print()

    # Paso 2: Generar el contenido HTML del reporte
    print("[2/3] Generando reporte HTML...")
    try:
        html = generar_html(metricas)
    except Exception as e:
        print(f"\n✗ Error al generar HTML: {e}")
        sys.exit(1)

    # Paso 3: Guardar el archivo en el directorio de salida
    print(f"[3/3] Guardando reporte en: {args.output}")
    try:
        ruta_reporte = guardar_reporte(html, args.output)
    except PermissionError:
        print(f"\n✗ Sin permisos para escribir en: {args.output}")
        print("   Prueba con otro directorio usando --output /ruta/con/permisos")
        sys.exit(1)
    except OSError as e:
        print(f"\n✗ Error al guardar el reporte: {e}")
        sys.exit(1)

    # Abrir en el navegador si se solicitó con --open
    if args.open:
        print()
        print("  → Abriendo en el navegador...")
        abrir_en_navegador(ruta_reporte)

    # Mostrar resumen final de lo realizado
    print()
    print("=" * 55)
    print("  ✓ Reporte generado exitosamente")
    print("=" * 55)
    print(f"  Archivo  : {os.path.abspath(ruta_reporte)}")
    print(f"  Servidor : {metricas['hostname']}")
    print(f"  Fecha    : {metricas['timestamp'].strftime('%d/%m/%Y %H:%M:%S')}")

    # Mostrar estado general en el resumen
    estados_metricas = []
    if metricas["cpu"] is not None:
        estados_metricas.append(
            determinar_estado(metricas["cpu"], UMBRAL_CPU_ADVERTENCIA, UMBRAL_CPU_CRITICO)
        )
    if metricas["ram"]:
        estados_metricas.append(
            determinar_estado(metricas["ram"]["porcentaje"], UMBRAL_RAM_ADVERTENCIA, UMBRAL_RAM_CRITICO)
        )
    if metricas["disco"]:
        estados_metricas.append(
            determinar_estado(metricas["disco"]["porcentaje"], UMBRAL_DISCO_ADVERTENCIA, UMBRAL_DISCO_CRITICO)
        )

    if "critico" in estados_metricas:
        print("  Estado   : ⚠ CRÍTICO — Revisa el reporte con urgencia")
    elif "advertencia" in estados_metricas:
        print("  Estado   : ⚡ ADVERTENCIA — Algunos recursos están elevados")
    else:
        print("  Estado   : ✓ OK — Todos los recursos dentro de parámetros normales")

    print("=" * 55)
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        # El usuario interrumpió la ejecución con Ctrl+C
        print("\n\n  Ejecución cancelada por el usuario.")
        sys.exit(0)
    except Exception as e:
        # Captura cualquier error no esperado para evitar traceback confuso
        print(f"\n✗ Error inesperado: {e}")
        print("  Si el problema persiste, verifica permisos y dependencias.")
        sys.exit(1)
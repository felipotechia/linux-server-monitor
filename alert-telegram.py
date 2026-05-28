#!/usr/bin/env python3
# ============================================
# Nombre: alert-telegram.py
# Propósito: Envía notificaciones a Telegram cuando umbral crítico se alcanza
# Autor: @felipotech · felipotech.com
# Versión: 1.0.0
# Uso: python alert-telegram.py --metric cpu --value 95 --threshold 90 --token "BOT_TOKEN" --chat-id "CHAT_ID"
# ============================================

import argparse
import sys
import json
import socket
import platform
from datetime import datetime

try:
    import urllib.request
    import urllib.parse
    import urllib.error
except ImportError:
    print("❌ Error: No se pudo importar urllib. Verifica tu instalación de Python.")
    sys.exit(1)

try:
    import psutil
    PSUTIL_DISPONIBLE = True
except ImportError:
    PSUTIL_DISPONIBLE = False

# ── CONFIGURACIÓN ────────────────────────────
# Cambia estos valores según tu entorno

# Token del bot de Telegram (obtenido desde @BotFather)
TELEGRAM_BOT_TOKEN_DEFAULT = ""

# ID del chat o canal donde se enviarán las alertas
TELEGRAM_CHAT_ID_DEFAULT = ""

# URL base de la API de Telegram
TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"

# Umbrales por defecto para cada métrica (en porcentaje)
UMBRALES_DEFAULT = {
    "cpu": 90,
    "memoria": 85,
    "disco": 80,
    "temperatura": 75,
    "personalizado": 100,
}

# Nombre del producto para identificar el origen de las alertas
NOMBRE_PRODUCTO = "Server Sentinel Pro"

# Tiempo de espera máximo para la petición HTTP (en segundos)
TIMEOUT_SEGUNDOS = 10

# Emojis para cada nivel de severidad
EMOJIS_SEVERIDAD = {
    "critico": "🔴",
    "alto": "🟠",
    "medio": "🟡",
    "bajo": "🟢",
    "info": "ℹ️",
}

# Emojis para cada tipo de métrica
EMOJIS_METRICA = {
    "cpu": "🖥️",
    "memoria": "💾",
    "disco": "💿",
    "temperatura": "🌡️",
    "personalizado": "📊",
}

# ── CÓDIGO PRINCIPAL ─────────────────────────


def obtener_info_servidor():
    """
    Recopila información básica del servidor donde se ejecuta el script.
    Esto permite identificar qué máquina generó la alerta en entornos con múltiples servidores.
    """
    info = {
        "hostname": socket.gethostname(),
        "sistema_operativo": platform.system(),
        "version_os": platform.release(),
        "arquitectura": platform.machine(),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    # Intentamos obtener la IP local del servidor
    try:
        # Creamos conexión temporal para obtener la IP sin enviar datos reales
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            info["ip_local"] = s.getsockname()[0]
    except Exception:
        info["ip_local"] = "No disponible"

    return info


def obtener_metricas_actuales():
    """
    Obtiene las métricas actuales del sistema usando psutil si está disponible.
    Esto permite comparar el valor actual con el umbral definido.
    """
    metricas = {}

    if not PSUTIL_DISPONIBLE:
        return metricas

    try:
        # Porcentaje de uso de CPU (intervalo de 1 segundo para mayor precisión)
        metricas["cpu"] = psutil.cpu_percent(interval=1)
    except Exception:
        pass

    try:
        # Porcentaje de uso de memoria RAM
        memoria = psutil.virtual_memory()
        metricas["memoria"] = memoria.percent
    except Exception:
        pass

    try:
        # Porcentaje de uso del disco principal
        disco = psutil.disk_usage("/")
        metricas["disco"] = disco.percent
    except Exception:
        try:
            # En Windows el disco principal puede estar en C:
            disco = psutil.disk_usage("C:\\")
            metricas["disco"] = disco.percent
        except Exception:
            pass

    try:
        # Temperatura de la CPU si el hardware lo soporta
        temperaturas = psutil.sensors_temperatures()
        if temperaturas:
            # Tomamos la primera lectura disponible como referencia
            for nombre, lecturas in temperaturas.items():
                if lecturas:
                    metricas["temperatura"] = lecturas[0].current
                    break
    except Exception:
        pass

    return metricas


def determinar_severidad(valor, umbral):
    """
    Determina el nivel de severidad de la alerta basándose en qué tan lejos
    está el valor del umbral configurado. Esto permite escalar visualmente las alertas.

    Retorna: string con el nivel de severidad
    """
    # Calculamos el exceso sobre el umbral como porcentaje adicional
    exceso = valor - umbral

    if exceso >= 20:
        return "critico"
    elif exceso >= 10:
        return "alto"
    elif exceso >= 0:
        return "medio"
    else:
        # El valor está por debajo del umbral (no debería alertar, pero lo contemplamos)
        return "bajo"


def construir_mensaje(metrica, valor, umbral, info_servidor, metricas_actuales, mensaje_personalizado=None):
    """
    Construye el mensaje de alerta formateado para Telegram.
    Usamos Markdown de Telegram para mejorar la legibilidad del mensaje.

    Retorna: string con el mensaje completo
    """
    severidad = determinar_severidad(valor, umbral)
    emoji_severidad = EMOJIS_SEVERIDAD.get(severidad, "⚠️")
    emoji_metrica = EMOJIS_METRICA.get(metrica.lower(), "📊")
    nombre_metrica = metrica.upper()

    # Construimos el encabezado de la alerta
    lineas = [
        f"{emoji_severidad} *ALERTA — {NOMBRE_PRODUCTO}*",
        f"",
        f"{emoji_metrica} *Métrica:* {nombre_metrica}",
        f"📈 *Valor actual:* `{valor:.1f}%`",
        f"⚠️ *Umbral configurado:* `{umbral:.1f}%`",
        f"🚨 *Severidad:* {severidad.upper()}",
        f"",
        f"🖥️ *Servidor:* `{info_servidor['hostname']}`",
        f"🌐 *IP:* `{info_servidor['ip_local']}`",
        f"💻 *Sistema:* {info_servidor['sistema_operativo']} {info_servidor['version_os']}",
        f"🕐 *Fecha/Hora:* `{info_servidor['timestamp']}`",
    ]

    # Agregamos métricas actuales del sistema si están disponibles
    if metricas_actuales:
        lineas.append(f"")
        lineas.append(f"📊 *Estado actual del sistema:*")

        if "cpu" in metricas_actuales:
            lineas.append(f"  🖥️ CPU: `{metricas_actuales['cpu']:.1f}%`")
        if "memoria" in metricas_actuales:
            lineas.append(f"  💾 Memoria: `{metricas_actuales['memoria']:.1f}%`")
        if "disco" in metricas_actuales:
            lineas.append(f"  💿 Disco: `{metricas_actuales['disco']:.1f}%`")
        if "temperatura" in metricas_actuales:
            lineas.append(f"  🌡️ Temperatura: `{metricas_actuales['temperatura']:.1f}°C`")

    # Incluimos mensaje personalizado si fue proporcionado por el usuario
    if mensaje_personalizado:
        lineas.append(f"")
        lineas.append(f"💬 *Nota:* {mensaje_personalizado}")

    # Pie del mensaje con identificación del producto
    lineas.append(f"")
    lineas.append(f"_Generado por {NOMBRE_PRODUCTO} · felipotech.com_")

    return "\n".join(lineas)


def enviar_mensaje_telegram(token, chat_id, mensaje):
    """
    Envía el mensaje a Telegram usando la API HTTP oficial.
    Usamos urllib en lugar de requests para no requerir dependencias externas.

    Retorna: dict con la respuesta de la API o lanza excepción si falla
    """
    # Construimos la URL de la API con el token del bot
    url = TELEGRAM_API_URL.format(token=token)

    # Preparamos los datos del mensaje en formato JSON
    datos = {
        "chat_id": chat_id,
        "text": mensaje,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }

    # Codificamos los datos para la petición HTTP POST
    datos_codificados = json.dumps(datos).encode("utf-8")

    # Configuramos la petición con los headers necesarios
    peticion = urllib.request.Request(
        url,
        data=datos_codificados,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    # Enviamos la petición y procesamos la respuesta
    with urllib.request.urlopen(peticion, timeout=TIMEOUT_SEGUNDOS) as respuesta:
        contenido = respuesta.read().decode("utf-8")
        return json.loads(contenido)


def verificar_bot_telegram(token, chat_id):
    """
    Verifica que el token y chat_id de Telegram sean válidos antes de enviar la alerta.
    Esto previene errores silenciosos donde la alerta no llega a su destino.

    Retorna: True si la verificación es exitosa, False en caso contrario
    """
    # Usamos el endpoint getMe para verificar que el bot exista y sea válido
    url_verificacion = f"https://api.telegram.org/bot{token}/getMe"

    try:
        peticion = urllib.request.Request(url_verificacion, method="GET")
        with urllib.request.urlopen(peticion, timeout=TIMEOUT_SEGUNDOS) as respuesta:
            contenido = respuesta.read().decode("utf-8")
            datos = json.loads(contenido)

            if datos.get("ok"):
                nombre_bot = datos.get("result", {}).get("username", "Desconocido")
                print(f"  ✅ Bot verificado: @{nombre_bot}")
                return True
            else:
                print(f"  ❌ Token de bot inválido")
                return False

    except urllib.error.HTTPError as e:
        print(f"  ❌ Error HTTP al verificar bot: {e.code} — {e.reason}")
        return False
    except Exception as e:
        print(f"  ❌ Error al verificar bot: {e}")
        return False


def configurar_argumentos():
    """
    Configura el parser de argumentos CLI usando argparse.
    Cada argumento tiene descripción clara para facilitar el uso del script.

    Retorna: objeto Namespace con los argumentos parseados
    """
    parser = argparse.ArgumentParser(
        prog="alert-telegram.py",
        description=f"🚨 {NOMBRE_PRODUCTO} — Envía alertas a Telegram cuando se superan umbrales críticos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  # Alerta de CPU al 95% con umbral de 90%
  python alert-telegram.py --metric cpu --value 95 --threshold 90 --token "123:ABC" --chat-id "-100123456"

  # Alerta de memoria con mensaje personalizado
  python alert-telegram.py --metric memoria --value 88 --threshold 85 --token "123:ABC" --chat-id "123456" --message "Revisar procesos en background"

  # Verificar métricas actuales del sistema antes de enviar
  python alert-telegram.py --metric disco --value 82 --threshold 80 --token "123:ABC" --chat-id "123456" --check-system

  # Modo de prueba sin enviar realmente (dry-run)
  python alert-telegram.py --metric cpu --value 95 --threshold 90 --token "123:ABC" --chat-id "123456" --dry-run

Autor: @felipotech · felipotech.com
        """,
    )

    # Argumentos obligatorios para definir la alerta
    requeridos = parser.add_argument_group("Argumentos requeridos")

    requeridos.add_argument(
        "--metric",
        type=str,
        required=True,
        choices=["cpu", "memoria", "disco", "temperatura", "personalizado"],
        help="Tipo de métrica que disparó la alerta",
        metavar="METRICA",
    )

    requeridos.add_argument(
        "--value",
        type=float,
        required=True,
        help="Valor actual de la métrica (ej: 95.5)",
        metavar="VALOR",
    )

    requeridos.add_argument(
        "--threshold",
        type=float,
        required=True,
        help="Umbral configurado que fue superado (ej: 90)",
        metavar="UMBRAL",
    )

    # Argumentos de configuración de Telegram
    telegram_grupo = parser.add_argument_group("Configuración de Telegram")

    telegram_grupo.add_argument(
        "--token",
        type=str,
        default=TELEGRAM_BOT_TOKEN_DEFAULT,
        help="Token del bot de Telegram (desde @BotFather)",
        metavar="TOKEN",
    )

    telegram_grupo.add_argument(
        "--chat-id",
        type=str,
        default=TELEGRAM_CHAT_ID_DEFAULT,
        help="ID del chat o canal de destino",
        metavar="CHAT_ID",
        dest="chat_id",
    )

    # Argumentos opcionales para personalización
    opcionales = parser.add_argument_group("Opciones adicionales")

    opcionales.add_argument(
        "--message",
        type=str,
        default=None,
        help="Mensaje personalizado adicional para incluir en la alerta",
        metavar="MENSAJE",
    )

    opcionales.add_argument(
        "--check-system",
        action="store_true",
        default=False,
        help="Incluir métricas actuales del sistema en la alerta (requiere psutil)",
        dest="check_system",
    )

    opcionales.add_argument(
        "--skip-verify",
        action="store_true",
        default=False,
        help="Omitir verificación del bot antes de enviar",
        dest="skip_verify",
    )

    opcionales.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Modo prueba: muestra el mensaje sin enviarlo realmente",
        dest="dry_run",
    )

    opcionales.add_argument(
        "--force",
        action="store_true",
        default=False,
        help="Enviar alerta aunque el valor no supere el umbral",
    )

    opcionales.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0 — Server Sentinel Pro",
    )

    return parser.parse_args()


def validar_argumentos(args):
    """
    Valida que los argumentos proporcionados sean coherentes y completos.
    Esto previene ejecuciones con configuraciones incorrectas.

    Retorna: True si todo es válido, False con mensaje de error si no
    """
    errores = []

    # Verificamos que el token de Telegram no esté vacío
    if not args.token:
        errores.append("El token del bot de Telegram es obligatorio (--token)")

    # Verificamos que el chat_id no esté vacío
    if not args.chat_id:
        errores.append("El ID del chat de Telegram es obligatorio (--chat-id)")

    # Verificamos que el valor sea positivo (los porcentajes no pueden ser negativos)
    if args.value < 0:
        errores.append(f"El valor de la métrica no puede ser negativo: {args.value}")

    # Verificamos que el umbral sea positivo
    if args.threshold < 0:
        errores.append(f"El umbral no puede ser negativo: {args.threshold}")

    # Verificamos que el umbral tenga sentido (0-100 para porcentajes)
    if args.metric != "temperatura" and args.threshold > 100:
        errores.append(f"El umbral para '{args.metric}' no puede superar 100%: {args.threshold}")

    # Verificamos que el valor tenga sentido para métricas de porcentaje
    if args.metric != "temperatura" and args.value > 100:
        errores.append(f"El valor para '{args.metric}' no puede superar 100%: {args.value}")

    # Mostramos todos los errores encontrados
    if errores:
        print("\n❌ Errores de validación:")
        for error in errores:
            print(f"   • {error}")
        return False

    return True


def main():
    """
    Función principal que coordina todo el flujo del script.
    Sigue el flujo: validar → recopilar info → construir mensaje → enviar → confirmar
    """
    print(f"\n{'='*55}")
    print(f"  🚨 {NOMBRE_PRODUCTO} — Sistema de Alertas Telegram")
    print(f"{'='*55}\n")

    # Parseamos los argumentos de línea de comandos
    try:
        args = configurar_argumentos()
    except SystemExit as e:
        # argparse maneja su propio sys.exit, lo dejamos pasar
        sys.exit(e.code)

    # Validamos que todos los argumentos sean correctos
    print("⚙️  Validando configuración...")
    if not validar_argumentos(args):
        print("\n💡 Usa --help para ver los parámetros disponibles\n")
        sys.exit(1)
    print("   ✅ Configuración válida\n")

    # Verificamos si el valor supera el umbral (a menos que se use --force)
    if not args.force and args.value <= args.threshold:
        print(f"ℹ️  El valor actual ({args.value:.1f}) no supera el umbral ({args.threshold:.1f})")
        print(f"   No se enviará la alerta. Usa --force para enviar de todas formas.\n")
        print(f"✅ Script finalizado — Sin alertas que enviar\n")
        sys.exit(0)

    # Recopilamos información del servidor
    print("🖥️  Recopilando información del servidor...")
    try:
        info_servidor = obtener_info_servidor()
        print(f"   ✅ Hostname: {info_servidor['hostname']}")
        print(f"   ✅ IP local: {info_servidor['ip_local']}")
    except Exception as e:
        print(f"   ⚠️  No se pudo obtener info del servidor: {e}")
        info_servidor = {
            "hostname": "Desconocido",
            "ip_local": "No disponible",
            "sistema_operativo": "Desconocido",
            "version_os": "",
            "arquitectura": "Desconocido",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    # Obtenemos métricas actuales si fue solicitado
    metricas_actuales = {}
    if args.check_system:
        print("\n📊 Obteniendo métricas actuales del sistema...")
        if not PSUTIL_DISPONIBLE:
            print("   ⚠️  psutil no está instalado. Instala con: pip install psutil")
        else:
            try:
                metricas_actuales = obtener_metricas_actuales()
                if metricas_actuales:
                    print(f"   ✅ Métricas obtenidas: {', '.join(metricas_actuales.keys())}")
                else:
                    print("   ⚠️  No se pudieron obtener métricas del sistema")
            except Exception as e:
                print(f"   ⚠️  Error obteniendo métricas: {e}")

    # Verificamos la conexión con el bot de Telegram
    if not args.skip_verify and not args.dry_run:
        print("\n🔍 Verificando conexión con Telegram...")
        try:
            if not verificar_bot_telegram(args.token, args.chat_id):
                print("\n❌ No se pudo verificar el bot. Verifica el token.")
                print("   Usa --skip-verify para omitir esta verificación.")
                sys.exit(1)
        except urllib.error.HTTPError as e:
            print(f"   ❌ Error HTTP {e.code}: Token inválido o sin conexión")
            sys.exit(1)
        except Exception as e:
            print(f"   ❌ Error de conexión: {e}")
            sys.exit(1)

    # Construimos el mensaje de alerta
    print("\n📝 Construyendo mensaje de alerta...")
    try:
        mensaje = construir_mensaje(
            metrica=args.metric,
            valor=args.value,
            umbral=args.threshold,
            info_servidor=info_servidor,
            metricas_actuales=metricas_actuales,
            mensaje_personalizado=args.message,
        )
        print("   ✅ Mensaje construido correctamente")
    except Exception as e:
        print(f"   ❌ Error al construir el mensaje: {e}")
        sys.exit(1)

    # Si es modo dry-run, mostramos el mensaje sin enviarlo
    if args.dry_run:
        print("\n" + "─" * 55)
        print("🧪 MODO DRY-RUN — Mensaje que se enviaría:")
        print("─" * 55)
        print(mensaje)
        print("─" * 55)
        print("\n✅ Dry-run completado. No se envió ningún mensaje.\n")
        sys.exit(0)

    # Enviamos la alerta a Telegram
    print(f"\n📤 Enviando alerta a Telegram (chat: {args.chat_id})...")
    try:
        respuesta = enviar_mensaje_telegram(
            token=args.token,
            chat_id=args.chat_id,
            mensaje=mensaje,
        )

        # Verificamos que la respuesta de la API sea exitosa
        if respuesta.get("ok"):
            message_id = respuesta.get("result", {}).get("message_id", "N/A")
            print(f"   ✅ Mensaje enviado exitosamente (ID: {message_id})")
        else:
            error_desc = respuesta.get("description", "Error desconocido")
            print(f"   ❌ Telegram rechazó el mensaje: {error_desc}")
            sys.exit(1)

    except urllib.error.HTTPError as e:
        # Error HTTP de la API de Telegram
        try:
            cuerpo_error = json.loads(e.read().decode("utf-8"))
            descripcion = cuerpo_error.get("description", "Sin descripción")
            print(f"   ❌ Error HTTP {e.code}: {descripcion}")
        except Exception:
            print(f"   ❌ Error HTTP {e.code}: {e.reason}")
        sys.exit(1)

    except urllib.error.URLError as e:
        # Error de conexión (sin internet, DNS, etc.)
        print(f"   ❌ Error de conexión: {e.reason}")
        print("   Verifica que el servidor tenga acceso a internet")
        sys.exit(1)

    except json.JSONDecodeError:
        print("   ❌ Respuesta inválida de la API de Telegram")
        sys.exit(1)

    except Exception as e:
        print(f"   ❌ Error inesperado al enviar: {e}")
        sys.exit(1)

    # Resumen final de la operación completada
    severidad = determinar_severidad(args.value, args.threshold)
    emoji_severidad = EMOJIS_SEVERIDAD.get(severidad, "⚠️")

    print(f"\n{'='*55}")
    print(f"  ✅ ALERTA ENVIADA EXITOSAMENTE")
    print(f"{'='*55}")
    print(f"  📊 Métrica:    {args.metric.upper()}")
    print(f"  📈 Valor:      {args.value:.1f}%")
    print(f"  ⚠️  Umbral:     {args.threshold:.1f}%")
    print(f"  {emoji_severidad} Severidad:  {severidad.upper()}")
    print(f"  🖥️  Servidor:   {info_servidor['hostname']}")
    print(f"  💬 Chat ID:    {args.chat_id}")
    print(f"  🕐 Hora:       {info_servidor['timestamp']}")
    print(f"{'='*55}\n")


# Punto de entrada del script
# Verificamos que se ejecute directamente y no importado como módulo
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        # El usuario interrumpió la ejecución con Ctrl+C
        print("\n\n⚠️  Ejecución interrumpida por el usuario\n")
        sys.exit(130)
    except Exception as e:
        # Capturamos cualquier error no manejado para dar un mensaje claro
        print(f"\n❌ Error crítico no manejado: {e}")
        print("   Por favor reporta este error en felipotech.com\n")
        sys.exit(1)
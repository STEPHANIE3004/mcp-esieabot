import os
import base64
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from mcp.server.fastmcp import Context, FastMCP, Image
from mcp.server.session import ServerSession

from robot.motors import MotorController
from robot.servos import ServoController
from robot.camera import CameraController


# ─── Contexte applicatif ───────────────────────────────────────────────────────

@dataclass
class RobotContext:
    """Contexte applicatif contenant les contrôleurs du robot."""
    motors: MotorController
    servos: ServoController
    camera: CameraController


# ─── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def robot_lifespan(_server: FastMCP) -> AsyncIterator[RobotContext]:
    """Initialise le matériel au démarrage, libère à l'arrêt.

    Args:
        _server: L'instance FastMCP (préfixé par _ pour ignorer l'avertissement 'non utilisé').
    """
    motors = MotorController()
    servos = ServoController()
    camera = CameraController()
    host = os.environ.get("ESIEABOT_HOST", "local (stub)")
    print(f"🤖 Robot connecté (pigpio → {host})")
    try:
        yield RobotContext(motors=motors, servos=servos, camera=camera)
    finally:
        motors.cleanup()
        servos.cleanup()
        print("🤖 Robot déconnecté proprement")


mcp = FastMCP("esieabot", lifespan=robot_lifespan)


# ─── Exercice 1 — Ping ─────────────────────────────────────────────────────────

@mcp.tool()
def ping() -> str:
    """Vérifie que le serveur MCP de l'esieabot est en ligne."""
    return "pong — esieabot opérationnel !"


# ─── Exercice 2 — Identify ─────────────────────────────────────────────────────

@mcp.tool()
def identify(verbose: bool = False) -> str:
    """Retourne les informations d'identification du robot.

    Args:
        verbose: Si True, inclut les détails système (OS, IP, uptime).
    """
    import socket
    info = f"esieabot — {socket.gethostname()}"
    if verbose:
        import platform
        info += f"\n  OS: {platform.platform()}"
        info += f"\n  Python: {platform.python_version()}"
    return info


# ─── Exercice 4 — Tools moteurs ────────────────────────────────────────────────

@mcp.tool()
def move_forward(
    ctx: Context[ServerSession, RobotContext],
    duration: float = 1.0,
) -> str:
    """Fait avancer l'esieabot en ligne droite.

    Args:
        ctx: Contexte de la requête MCP.
        duration: Durée du déplacement en secondes (0.1 à 10.0).
    """
    if not 0.1 <= duration <= 10.0:
        return "Erreur : durée hors limites (0.1 - 10.0s)."
    motors = ctx.request_context.lifespan_context.motors
    return motors.forward(duration)


@mcp.tool()
def move_backward(
    ctx: Context[ServerSession, RobotContext],
    duration: float = 1.0,
) -> str:
    """Fait reculer l'esieabot en ligne droite.

    Args:
        ctx: Contexte de la requête MCP.
        duration: Durée du déplacement en secondes (0.1 à 10.0).
    """
    if not 0.1 <= duration <= 10.0:
        return "Erreur : durée hors limites (0.1 - 10.0s)."
    motors = ctx.request_context.lifespan_context.motors
    return motors.backward(duration)


@mcp.tool()
def turn_left(
    ctx: Context[ServerSession, RobotContext],
    duration: float = 0.5,
) -> str:
    """Fait tourner l'esieabot à gauche.

    Args:
        ctx: Contexte de la requête MCP.
        duration: Durée de la rotation en secondes (0.1 à 5.0).
    """
    if not 0.1 <= duration <= 5.0:
        return "Erreur : durée hors limites (0.1 - 5.0s)."
    motors = ctx.request_context.lifespan_context.motors
    return motors.turn_left(duration)


@mcp.tool()
def turn_right(
    ctx: Context[ServerSession, RobotContext],
    duration: float = 0.5,
) -> str:
    """Fait tourner l'esieabot à droite.

    Args:
        ctx: Contexte de la requête MCP.
        duration: Durée de la rotation en secondes (0.1 à 5.0).
    """
    if not 0.1 <= duration <= 5.0:
        return "Erreur : durée hors limites (0.1 - 5.0s)."
    motors = ctx.request_context.lifespan_context.motors
    return motors.turn_right(duration)


@mcp.tool()
def emergency_stop(ctx: Context[ServerSession, RobotContext]) -> str:
    """Arrête immédiatement tous les moteurs du robot.

    Args:
        ctx: Contexte de la requête MCP.
    """
    motors = ctx.request_context.lifespan_context.motors
    return motors.stop()


# ─── Exercice 5 — Tools servo ──────────────────────────────────────────────────

@mcp.tool()
def set_servo_angle(
    ctx: Context[ServerSession, RobotContext],
    angle: int,
) -> str:
    """Positionne le servomoteur à un angle donné.

    Args:
        ctx: Contexte de la requête MCP.
        angle: Angle en degrés, entre 0 et 180.
    """
    if not 0 <= angle <= 180:
        return "Erreur : angle hors limites (0-180°)."
    servos = ctx.request_context.lifespan_context.servos
    return servos.set_angle(angle)


@mcp.tool()
def detach_servo(ctx: Context[ServerSession, RobotContext]) -> str:
    """Désarme le servomoteur (arrête le signal PWM).

    Args:
        ctx: Contexte de la requête MCP.
    """
    servos = ctx.request_context.lifespan_context.servos
    return servos.detach()


# ─── Exercice 6 — Tool caméra ──────────────────────────────────────────────────

@mcp.tool()
async def take_photo(ctx: Context[ServerSession, RobotContext]) -> Image:
    """Prend une photo avec la caméra de l'esieabot.

    Args:
        ctx: Contexte de la requête MCP.
    """
    await ctx.info("Capture photo en cours...")

    # Récupération du contrôleur via le contexte
    camera = ctx.request_context.lifespan_context.camera

    # Exécution de la capture (renvoie le dictionnaire avec la chaîne base64)
    result = camera.capture()

    # On décode le base64 pour obtenir les octets binaires réels
    raw_image_bytes = base64.b64decode(result["base64_data"])

    return Image(
        data=raw_image_bytes,
        format="jpeg"
    )

# ─── Exercice 7 — Resources ────────────────────────────────────────────────────

@mcp.resource("robot://status")
def get_robot_status() -> str:
    """État courant de l'esieabot : température CPU, mémoire, uptime."""
    import subprocess
    from robot import ESIEABOT_HOST

    if ESIEABOT_HOST:
        def ssh(cmd):
            r = subprocess.run(
                ["ssh", f"pi@{ESIEABOT_HOST}", cmd],
                capture_output=True, text=True, timeout=10,
            )
            return r.stdout.strip() if r.returncode == 0 else "N/A"
        temp = ssh("vcgencmd measure_temp")
        mem = ssh("free -h")
        uptime = ssh("uptime -p")
    else:
        temp = mem = uptime = "(mode simulation — pas de Pi connecté)"

    return f"Température: {temp}\nUptime: {uptime}\n\nMémoire:\n{mem}"


@mcp.resource("robot://captures/{filename}")
def get_capture(filename: str) -> str:
    """Récupère les métadonnées d'une capture photo.

    Args:
        filename: Nom du fichier image.
    """
    from pathlib import Path
    filepath = Path(f"./captures/{filename}")
    if not filepath.exists():
        return f"Fichier {filename} non trouvé."
    stat = filepath.stat()
    return (
        f"Fichier: {filename}\n"
        f"Taille: {stat.st_size} octets\n"
        f"Modifié: {stat.st_mtime}"
    )


# ─── Exercice 8 — Prompt ───────────────────────────────────────────────────────

@mcp.prompt()
def patrol_mission(
    area: str = "bureau",
    photo_count: int = 3,
) -> str:
    """Génère une mission de patrouille pour l'esieabot.

    Args:
        area: Zone de patrouille (ex: bureau, couloir, salle).
        photo_count: Nombre de photos à prendre pendant la patrouille.
    """
    return (
        f"Tu contrôles un robot esieabot via les tools MCP disponibles. "
        f"Ta mission : effectuer une patrouille dans la zone '{area}'. "
        f"Avance, tourne, explore la zone en prenant {photo_count} photos "
        f"à différents points. Entre chaque déplacement, fais une pause "
        f"d'une seconde. Décris ce que tu fais à chaque étape. "
        f"Termine en faisant un résumé de la patrouille."
    )


# ─── Lancement ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
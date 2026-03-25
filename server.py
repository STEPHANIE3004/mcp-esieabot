import asyncio
import base64
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from mcp.server.fastmcp import Context, FastMCP, Image
from mcp.server.session import ServerSession

from robot.camera import CameraController
from robot.motors import MotorController
from robot.servos import ServoController


# ─── Contexte applicatif ───────────────────────────────────────────────────────

@dataclass
class RobotContext:
    """Contexte applicatif contenant les contrôleurs du robot."""
    motors: MotorController
    servos: ServoController
    camera: CameraController


# ─── Lifespan (Bonus E : Connexion pigpio partagée) ──────────────────────────

@asynccontextmanager
async def robot_lifespan(_server: FastMCP) -> AsyncIterator[RobotContext]:
    """Initialise une connexion unique au matériel et la partage entre les outils."""
    from robot import pigpio
    from robot.stub import Pi as Stub

    host = os.environ.get("ESIEABOT_HOST")

    # Création de l'instance pigpio unique
    if host:
        pi = pigpio.pi(host, 8888)
    else:
        pi = pigpio.pi()

    # Bascule en stub si le matériel est absent
    if not pi.connected:
        print("⚠️ pigpio non trouvé. Passage en mode SIMULATION (Stub global).")
        pi = Stub()
    else:
        print(f"🤖 Robot connecté physiquement (pigpio → {host or 'localhost'})")

    # On injecte la même instance 'pi' dans les contrôleurs
    motors = MotorController(pi=pi)
    servos = ServoController(pi=pi)
    camera = CameraController()  # La caméra utilise SSH, elle reste indépendante

    try:
        yield RobotContext(motors=motors, servos=servos, camera=camera)
    finally:
        motors.cleanup()
        servos.cleanup()
        if hasattr(pi, 'stop'):
            pi.stop()
        print("🤖 Robot déconnecté et connexion pigpio fermée")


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
        verbose: Si True, inclut les détails système.
    """
    import socket
    info = f"esieabot — {socket.gethostname()}"
    if verbose:
        import platform
        info += f"\n  OS: {platform.platform()}"
        info += f"\n  Python: {platform.python_version()}"
    return info


# ─── Exercice 4 — Moteurs (Bonus D : Progress reporting) ──────────────────────

@mcp.tool()
async def move_forward(
        ctx: Context[ServerSession, RobotContext],
        duration: float = 1.0,
) -> str:
    """Fait avancer l'esieabot avec suivi de progression RÉEL."""
    if not 0.1 <= duration <= 10.0:
        return "Erreur : durée hors limites."

    motors = ctx.request_context.lifespan_context.motors
    await ctx.info(f"Déclenchement des moteurs pour {duration}s...")

    # 1. On allume les moteurs SANS attendre (on n'utilise pas forward() car il bloque)
    motors.pi.write(motors.left_fwd, 1)
    motors.pi.write(motors.right_fwd, 1)

    # 2. On gère la progression et l'attente en MÊME TEMPS
    steps = 5
    for i in range(1, steps + 1):
        await asyncio.sleep(duration / steps) # On attend un petit peu
        await ctx.report_progress(progress=i, total=steps) # On envoie l'info à Claude

    # 3. On éteint les moteurs à la fin
    motors.stop()

    return f"Avancé avec succès pendant {duration}s"

@mcp.tool()
def move_backward(
        ctx: Context[ServerSession, RobotContext],
        duration: float = 1.0,
) -> str:
    """Fait reculer l'esieabot en ligne droite.

    Args:
        ctx: Contexte de la requête MCP.
        duration: Durée du déplacement (0.1 à 10.0s).
    """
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
        duration: Durée (0.1 à 5.0s).
    """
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
        duration: Durée (0.1 à 5.0s).
    """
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
        angle: Angle en degrés (0-180).
    """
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
    camera = ctx.request_context.lifespan_context.camera
    result = camera.capture()
    raw_image_bytes = base64.b64decode(result["base64_data"])

    return Image(data=raw_image_bytes, format="jpeg")


# ─── Bonus C : Liste dynamique des captures (Transformé en Tool) ──────────────

@mcp.tool()
def list_captures() -> str:
    """Liste tous les fichiers images disponibles dans le dossier captures.

    Cet outil permet de parcourir le catalogue des photos stockées sur le robot.
    """
    from pathlib import Path
    # On s'assure que le chemin est relatif à la racine du projet
    path = Path("./captures")

    if not path.exists() or not any(path.iterdir()):
        return "Aucune capture disponible pour le moment dans le dossier ./captures."

    files = list(path.glob("*.jpg"))
    if not files:
        return "Le dossier existe mais ne contient aucun fichier .jpg."

    listing = f"📸 {len(files)} capture(s) trouvée(s) :\n"
    for f in files:
        size_kb = round(f.stat().st_size / 1024, 1)
        # On garde le nom du fichier pour que l'utilisateur puisse le demander après
        listing += f"- {f.name} ({size_kb} KB)\n"

    return listing


@mcp.tool()
async def get_capture(filename: str) -> Image:
    """Récupère et affiche une photo spécifique stockée dans le dossier captures.

    Args:
        filename: Le nom exact du fichier (ex: capture1.jpg).
    """
    from pathlib import Path
    filepath = Path(f"./captures/{filename}")

    if not filepath.exists():
        raise ValueError(f"Le fichier {filename} n'existe pas dans le dossier captures.")

    # Lecture du fichier binaire
    with open(filepath, "rb") as f:
        image_bytes = f.read()

    # Retourne l'image au format MCP pour que Claude l'affiche
    return Image(data=image_bytes, format="jpeg")


@mcp.resource("robot://status")
def get_robot_status() -> str:
    """État courant de l'esieabot : température, mémoire, uptime."""
    import subprocess
    from robot import ESIEABOT_HOST

    if ESIEABOT_HOST:
        def ssh(cmd):
            r = subprocess.run(
                ["ssh", f"pi@{ESIEABOT_HOST}", cmd],
                capture_output=True, text=True, timeout=5,
            )
            return r.stdout.strip() if r.returncode == 0 else "N/A"

        temp = ssh("vcgencmd measure_temp")
        mem = ssh("free -h")
        uptime = ssh("uptime -p")
    else:
        temp = mem = uptime = "(Mode simulation — Hors ligne)"

    return f"🌡️ Température: {temp}\n⏱️ Uptime: {uptime}\n\n🧠 Mémoire:\n{mem}"


# ─── Exercice 8 — Prompt ───────────────────────────────────────────────────────

@mcp.prompt()
def patrol_mission(area: str = "bureau", photo_count: int = 3) -> str:
    """Génère une mission de patrouille pour l'esieabot."""
    return (
        f"Contrôle l'esieabot pour une patrouille dans '{area}'. "
        f"Prends {photo_count} photos à différents endroits. "
        f"Utilise la progression pour attendre les déplacements."
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
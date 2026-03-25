import subprocess
import base64
from pathlib import Path
from datetime import datetime

from robot import ESIEABOT_HOST


class CameraController:
    """Contrôleur de la caméra de l'esieabot via SSH (Architecture B).

    Exécute la capture photo à distance sur le Pi via SSH,
    puis rapatrie l'image encodée en base64.
    """

    def __init__(
            self,
            host: str | None = None,
            ssh_user: str = "pi",
            capture_dir: str = "/tmp/esieabot_captures",
    ):
        self.host = host or ESIEABOT_HOST
        self.ssh_user = ssh_user
        self.remote_dir = capture_dir
        self.local_dir = Path("./captures")
        self.local_dir.mkdir(parents=True, exist_ok=True)

        # GESTION DU MODE SIMULATION
        if not self.host:
            print("⚠️ Aucun hôte caméra. Passage en mode SIMULATION (Photo locale).")
        else:
            print(f"✅ Caméra configurée pour l'hôte : {self.host}")

    def _ssh_run(self, command: str) -> str:
        """Exécute une commande sur le Pi via SSH."""
        if not self.host:
            return ""

        result = subprocess.run(
            ["ssh", f"{self.ssh_user}@{self.host}", command],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            raise RuntimeError(f"SSH error: {result.stderr.strip()}")
        return result.stdout.strip()

    def capture(self, filename: str | None = None) -> dict[str, str]:
        """Prend une photo sur le Pi via SSH et rapatrie les données.

        Args:
            filename: Nom du fichier (optionnel, auto-généré si absent).

        Returns:
            Dictionnaire avec 'path' et 'base64_data'.
        """
        # --- MODE SIMULATION (STUB) ---
        if not self.host:
            try:
                # On tente de lire l'image de debug
                with open("debug_photo.jpg", "rb") as f:
                    dummy = base64.b64encode(f.read()).decode("utf-8")
                return {"path": "local://debug_photo.jpg", "base64_data": dummy}
            except FileNotFoundError:
                # Si l'image est absente, on renvoie un placeholder vide encodé
                # pour éviter de faire planter Claude
                error_placeholder = base64.b64encode(b"IMAGE_MISSING").decode("utf-8")
                return {"path": "error", "base64_data": error_placeholder}

        # --- MODE RÉEL (SSH) ---
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"capture_{timestamp}.jpg"

        remote_path = f"{self.remote_dir}/{filename}"

        # 1. Créer le répertoire sur le Pi
        self._ssh_run(f"mkdir -p {self.remote_dir}")

        # 2. Prendre la photo
        self._ssh_run(
            f"libcamera-still -o {remote_path} "
            f"--width 640 --height 480 -t 1000 --nopreview"
        )

        # 3. Récupérer l'image en base64
        b64_data = self._ssh_run(f"base64 -w0 {remote_path}")

        return {"path": remote_path, "base64_data": b64_data}
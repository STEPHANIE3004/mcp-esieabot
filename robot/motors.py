from robot import pigpio, ESIEABOT_HOST
from .stub import Pi as Stub
import time


class MotorController:
    """Contrôleur des moteurs de l'esieabot via pigpiod.

    Supporte la connexion partagée (Bonus E) et le mode simulation (Stub).
    """

    def __init__(
            self,
            pi: pigpio.pi | None = None,
            left_fwd: int = 24,
            left_bwd: int = 23,
            right_fwd: int = 7,
            right_bwd: int = 8,
    ):
        # 1. Gestion de la connexion (Priorité au pi partagé du lifespan)
        if pi is not None:
            self.pi = pi
        elif ESIEABOT_HOST:
            self.pi = pigpio.pi(ESIEABOT_HOST, 8888)
        else:
            self.pi = pigpio.pi()

        # 2. Bascule en mode simulation si la connexion a échoué
        if not self.pi.connected:
            if not isinstance(self.pi, Stub):  # Évite les messages en boucle
                print("⚠️ pigpio non trouvé. Passage en mode SIMULATION (Motors Stub).")
                self.pi = Stub()

        self.left_fwd = left_fwd
        self.left_bwd = left_bwd
        self.right_fwd = right_fwd
        self.right_bwd = right_bwd

        # 3. Configuration des GPIO
        for gpio in [self.left_fwd, self.left_bwd, self.right_fwd, self.right_bwd]:
            self.pi.set_mode(gpio, pigpio.OUTPUT)
            self.pi.write(gpio, 0)

    def forward(self, duration: float = 1.0) -> str:
        """Fait avancer le robot pendant `duration` secondes."""
        self.pi.write(self.left_fwd, 1)
        self.pi.write(self.right_fwd, 1)
        self.pi.write(self.left_bwd, 0)
        self.pi.write(self.right_bwd, 0)
        time.sleep(duration)
        self.stop()
        return f"Avancé pendant {duration}s"

    def backward(self, duration: float = 1.0) -> str:
        """Fait reculer le robot pendant `duration` secondes."""
        self.pi.write(self.left_bwd, 1)
        self.pi.write(self.right_bwd, 1)
        self.pi.write(self.left_fwd, 0)
        self.pi.write(self.right_fwd, 0)
        time.sleep(duration)
        self.stop()
        return f"Reculé pendant {duration}s"

    def turn_left(self, duration: float = 0.5) -> str:
        """Fait tourner le robot à gauche (rotation sur place)."""
        self.pi.write(self.right_fwd, 1)
        self.pi.write(self.left_bwd, 1)
        self.pi.write(self.left_fwd, 0)
        self.pi.write(self.right_bwd, 0)
        time.sleep(duration)
        self.stop()
        return f"Tourné à gauche pendant {duration}s"

    def turn_right(self, duration: float = 0.5) -> str:
        """Fait tourner le robot à droite (rotation sur place)."""
        self.pi.write(self.left_fwd, 1)
        self.pi.write(self.right_bwd, 1)
        self.pi.write(self.right_fwd, 0)
        self.pi.write(self.left_bwd, 0)
        time.sleep(duration)
        self.stop()
        return f"Tourné à droite pendant {duration}s"

    def stop(self) -> str:
        """Arrête tous les moteurs immédiatement."""
        for gpio in [self.left_fwd, self.left_bwd, self.right_fwd, self.right_bwd]:
            self.pi.write(gpio, 0)
        return "Moteurs arrêtés"

    def cleanup(self):
        """Arrête les moteurs sans fermer la connexion pi (géré par le serveur)."""
        self.stop()
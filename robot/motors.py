from robot import pigpio, ESIEABOT_HOST
import time


class MotorController:
    """Contrôleur des moteurs de l'esieabot via pigpiod.

    Selon l'environnement :
    - Sur le Pi : connexion locale à pigpiod
    - Sur le PC avec ESIEABOT_HOST : connexion distante au pigpiod du Pi
    - Sur le PC sans ESIEABOT_HOST : stub (simulation console)
    """

    def __init__(
        self,
        pi: pigpio.pi | None = None,
        left_fwd: int = 24,
        left_bwd: int = 23,
        right_fwd: int = 7,
        right_bwd: int = 8,
    ):
        if pi is not None:
            self.pi = pi
        elif ESIEABOT_HOST:
            self.pi = pigpio.pi(ESIEABOT_HOST, 8888)
        else:
            self.pi = pigpio.pi()

        if not self.pi.connected:
            raise RuntimeError(
                "Impossible de se connecter à pigpiod"
                + (f" sur {ESIEABOT_HOST}:8888" if ESIEABOT_HOST else "")
            )

        self.left_fwd = left_fwd
        self.left_bwd = left_bwd
        self.right_fwd = right_fwd
        self.right_bwd = right_bwd

        for gpio in [self.left_fwd, self.left_bwd,
                     self.right_fwd, self.right_bwd]:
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
        """Fait tourner le robot à gauche."""
        self.pi.write(self.right_fwd, 1)
        self.pi.write(self.left_bwd, 1)
        self.pi.write(self.left_fwd, 0)
        self.pi.write(self.right_bwd, 0)
        time.sleep(duration)
        self.stop()
        return f"Tourné à gauche pendant {duration}s"

    def turn_right(self, duration: float = 0.5) -> str:
        """Fait tourner le robot à droite."""
        self.pi.write(self.left_fwd, 1)
        self.pi.write(self.right_bwd, 1)
        self.pi.write(self.right_fwd, 0)
        self.pi.write(self.left_bwd, 0)
        time.sleep(duration)
        self.stop()
        return f"Tourné à droite pendant {duration}s"

    def stop(self) -> str:
        """Arrête tous les moteurs immédiatement."""
        for gpio in [self.left_fwd, self.left_bwd,
                     self.right_fwd, self.right_bwd]:
            self.pi.write(gpio, 0)
        return "Moteurs arrêtés"

    def cleanup(self):
        """Libère les ressources pigpio."""
        self.stop()
        self.pi.stop()
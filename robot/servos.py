from robot import pigpio, ESIEABOT_HOST
from .stub import Pi as Stub


class ServoController:
    """Contrôleur de servomoteur via pigpiod.

    Supporte la connexion partagée et le mode simulation.
    """

    def __init__(
            self,
            pi: pigpio.pi | None = None,
            gpio: int = 16,
            min_pulse: int = 500,
            max_pulse: int = 2500,
    ):
        # 1. Gestion de la connexion partagée
        if pi is not None:
            self.pi = pi
        elif ESIEABOT_HOST:
            self.pi = pigpio.pi(ESIEABOT_HOST, 8888)
        else:
            self.pi = pigpio.pi()

        # 2. Gestion du mode simulation
        if not self.pi.connected:
            if not isinstance(self.pi, Stub):
                print("⚠️ pigpio non trouvé. Passage en mode SIMULATION (Servo Stub).")
                self.pi = Stub()

        self.gpio = gpio
        self.min_pulse = min_pulse
        self.max_pulse = max_pulse

        # Configuration du GPIO en sortie
        self.pi.set_mode(self.gpio, pigpio.OUTPUT)

    def set_angle(self, angle: int) -> str:
        """Positionne le servomoteur à un angle donné (0-180°)."""
        if not 0 <= angle <= 180:
            return "Erreur : angle hors limites (0-180°)"

        pulse = self.min_pulse + (angle / 180) * (self.max_pulse - self.min_pulse)
        self.pi.set_servo_pulsewidth(self.gpio, int(pulse))

        return f"Servo positionné à {angle}° (pulse={int(pulse)}µs)"

    def detach(self) -> str:
        """Désarme le servomoteur (arrête le signal PWM)."""
        self.pi.set_servo_pulsewidth(self.gpio, 0)
        return "Servomoteur désarmé"

    def cleanup(self):
        """Désarme le servo sans fermer la connexion pi."""
        self.detach()
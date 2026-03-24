from robot import pigpio, ESIEABOT_HOST


class ServoController:
    """Contrôleur de servomoteur via pigpiod.

    Les consignes PWM vont de 500 (min) à 2500 (max).
    0 désarme le servomoteur.
    """

    def __init__(
            self,
            pi: pigpio.pi | None = None,
            gpio: int = 16,
            min_pulse: int = 500,
            max_pulse: int = 2500,
    ):
        if pi is not None:
            self.pi = pi
        elif ESIEABOT_HOST:
            self.pi = pigpio.pi(ESIEABOT_HOST, 8888)
        else:
            self.pi = pigpio.pi()

        if not self.pi.connected:
            raise RuntimeError("Impossible de se connecter à pigpiod")

        self.gpio = gpio
        self.min_pulse = min_pulse
        self.max_pulse = max_pulse

        # Configuration du GPIO en sortie
        self.pi.set_mode(self.gpio, pigpio.OUTPUT)

    def set_angle(self, angle: int) -> str:
        """Positionne le servomoteur à un angle donné (0-180°).

        Args:
            angle: Angle en degrés, entre 0 et 180.
        """
        # 1. Validation de l'angle
        if not 0 <= angle <= 180:
            return "Erreur : angle hors limites (0-180°)"

        # 2. Formule de conversion angle → pulse width
        # pulse = 500 + (angle / 180) * (2500 - 500)
        pulse = self.min_pulse + (angle / 180) * (self.max_pulse - self.min_pulse)

        # 3. Action physique (ou via stub)
        self.pi.set_servo_pulsewidth(self.gpio, int(pulse))

        # 4. Retour obligatoire d'une chaîne de caractères (évite l'erreur Pydantic)
        return f"Servo positionné à {angle}° (pulse={int(pulse)}µs)"

    def detach(self) -> str:
        """Désarme le servomoteur (arrête le signal PWM)."""
        self.pi.set_servo_pulsewidth(self.gpio, 0)
        return "Servomoteur désarmé"

    def cleanup(self):
        """Libère les ressources."""
        self.detach()
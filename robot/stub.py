"""Stub pigpio pour développement local (sans Raspberry Pi).

Simule les appels pigpio en affichant les commandes dans la console.
Utilisé automatiquement quand pigpio n'est pas disponible et qu'aucun
hôte distant n'est configuré.
"""

OUTPUT = 1
INPUT = 0


class Pi:
    """Fausse connexion pigpiod qui log les appels GPIO."""

    def __init__(self, host=None, port=None):
        self.connected = True
        self._gpio_states: dict[int, int] = {}
        self._servo_states: dict[int, int] = {}
        target = f"{host}:{port}" if host else "local"
        print(f"[STUB] pigpio connecté (mode simulation — cible: {target})")

    @staticmethod
    def set_mode(gpio: int, mode: int) -> None:
        """Simule le changement de mode d'un GPIO."""
        direction = "OUTPUT" if mode == OUTPUT else "INPUT"
        print(f"[STUB] GPIO {gpio} → {direction}")

    def write(self, gpio: int, level: int) -> None:
        """Simule l'écriture sur un GPIO."""
        self._gpio_states[gpio] = level
        state = "HIGH" if level else "LOW"
        print(f"[STUB] GPIO {gpio} = {state}")

    def read(self, gpio: int) -> int:
        """Simule la lecture d'un GPIO."""
        return self._gpio_states.get(gpio, 0)

    def set_servo_pulsewidth(self, gpio: int, pulsewidth: int) -> None:
        """Simule le contrôle d'un servomoteur."""
        self._servo_states[gpio] = pulsewidth
        if pulsewidth == 0:
            print(f"[STUB] Servo GPIO {gpio} : désarmé")
        else:
            print(f"[STUB] Servo GPIO {gpio} : pulse = {pulsewidth}µs")

    @staticmethod
    def set_pwm_dutycycle(gpio: int, dutycycle: int) -> None:
        """Simule le contrôle PWM."""
        print(f"[STUB] PWM GPIO {gpio} : dutycycle = {dutycycle}/255")

    @staticmethod
    def stop() -> None:
        """Simule la déconnexion."""
        print("[STUB] pigpio déconnecté")
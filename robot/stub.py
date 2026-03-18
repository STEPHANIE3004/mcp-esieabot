"""Stub pigpio pour développement local (sans Raspberry Pi).

Simule les appels pigpio en affichant les commandes dans la console.
Utilisé automatiquement quand pigpio n'est pas disponible et qu'aucun
hôte distant n'est configuré.
"""

OUTPUT = 1
INPUT = 0


class pi:
    """Fausse connexion pigpiod qui log les appels GPIO."""

    def __init__(self, host=None, port=None):
        self.connected = True
        self._gpio_states: dict[int, int] = {}
        self._servo_states: dict[int, int] = {}
        target = f"{host}:{port}" if host else "local"
        print(f"[STUB] pigpio connecté (mode simulation — cible: {target})")

    def set_mode(self, gpio: int, mode: int) -> None:
        direction = "OUTPUT" if mode == OUTPUT else "INPUT"
        print(f"[STUB] GPIO {gpio} → {direction}")

    def write(self, gpio: int, level: int) -> None:
        self._gpio_states[gpio] = level
        state = "HIGH" if level else "LOW"
        print(f"[STUB] GPIO {gpio} = {state}")

    def read(self, gpio: int) -> int:
        return self._gpio_states.get(gpio, 0)

    def set_servo_pulsewidth(self, gpio: int, pulsewidth: int) -> None:
        self._servo_states[gpio] = pulsewidth
        if pulsewidth == 0:
            print(f"[STUB] Servo GPIO {gpio} : désarmé")
        else:
            print(f"[STUB] Servo GPIO {gpio} : pulse = {pulsewidth}µs")

    def set_PWM_dutycycle(self, gpio: int, dutycycle: int) -> None:
        print(f"[STUB] PWM GPIO {gpio} : dutycycle = {dutycycle}/255")

    def stop(self) -> None:
        print("[STUB] pigpio déconnecté")

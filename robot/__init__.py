"""Package robot — charge pigpio réel ou le stub selon l'environnement.

Modes de fonctionnement (détection automatique) :

1. Sur le Pi (pigpio installé, pas de ESIEABOT_HOST) :
   → pigpio.pi() se connecte au pigpiod local

2. Sur le PC avec ESIEABOT_HOST défini (Architecture B) :
   → pigpio.pi(host=<IP>, port=8888) se connecte au pigpiod distant

3. Sur le PC sans ESIEABOT_HOST (développement pur) :
   → Le stub simule les appels GPIO dans la console
"""

import os

# Adresse IP de l'esieabot (définie par variable d'environnement)
ESIEABOT_HOST: str | None = os.environ.get("ESIEABOT_HOST")

try:
    import pigpio  # Tente de charger le vrai package pigpio
except ImportError:
    # Si on est sur PC et que pigpio n'est pas installé, on bascule sur le stub
    from robot import stub as pigpio_stub

    # On crée un alias pour que 'pigpio.pi' fonctionne partout
    # même si on utilise la simulation
    pigpio = pigpio_stub

    # On s'assure que la classe 'pi' du stub est accessible via 'pigpio.pi'
    if hasattr(pigpio_stub, 'Pi'):
        setattr(pigpio, 'pi', pigpio_stub.Pi)

    print("⚠️  pigpio (réel) non disponible — mode simulation activé")

# Exportation des variables pour les autres fichiers du dossier robot/
__all__ = ["pigpio", "ESIEABOT_HOST"]
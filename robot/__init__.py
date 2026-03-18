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
    import pigpio  # Disponible uniquement sur Raspberry Pi (ou pip install pigpio)
except ImportError:
    if ESIEABOT_HOST:
        # Architecture B : on a besoin du vrai pigpio pour la connexion remote.
        # Si pigpio n'est pas installé sur le PC, on peut l'installer :
        #   pip install pigpio
        # (seul le client Python est nécessaire, pas le démon pigpiod)
        raise ImportError(
            "Architecture B détectée (ESIEABOT_HOST est défini) mais le "
            "package pigpio n'est pas installé.\n"
            "Installez-le avec : poetry add pigpio"
        )
    # Aucun hôte distant → mode simulation (stub)
    from robot import stub as pigpio  # type: ignore[no-redef]
    print("⚠️  pigpio non disponible — mode simulation activé")

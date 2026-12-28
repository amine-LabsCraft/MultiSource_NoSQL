"""Point d'entrée du projet MultiMarket."""
import argparse
import logging
import subprocess
import sys

from analyses import exporter
from collecte import initialiser, passage, surveiller
from commun import BASE, CANAUX, RACINE, connexion
from simulation import historique


def historique_initial(db):
    collection = db.commandes
    initialiser(collection)
    # Réamorcer uniquement les canaux incomplets. Les identifiants sont stables.
    for canal in CANAUX:
        motif = f"^MM-2025-{canal.upper()}-"
        if collection.count_documents({"order_id": {"$regex": motif}}) < 500:
            historique(canal)
    print("Collecte", dict(passage(collection)))
    for canal in CANAUX:
        compte = collection.count_documents({"canal": canal})
        print(f"{canal} | {compte} commandes")
        if compte < 500:
            raise RuntimeError(f"Source incomplète ({canal}), consulter data/rejets")
    exporter(db)


def direct(db):
    """Un seul Ctrl+C arrête les trois simulateurs, puis termine la collecte."""
    initialiser(db.commandes)
    processus = []
    try:
        for source in CANAUX.values():
            processus.append(subprocess.Popen([sys.executable, str(RACINE / (source + ".py"))]))
        surveiller(db.commandes)
    except KeyboardInterrupt:
        print("Fin du flux. Collecte des dernières commandes.")
    finally:
        for processus_source in processus:
            if processus_source.poll() is None:
                processus_source.terminate()
            processus_source.wait()
    print(dict(passage(db.commandes)))
    exporter(db)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["initialiser", "direct", "actualiser"])
    with connexion() as client:
        db = client[BASE]
        action = p.parse_args().action
        if action == "initialiser":
            historique_initial(db)
        elif action == "direct":
            direct(db)
        else:
            print(dict(surveiller(db.commandes, unique=True)))
            exporter(db)

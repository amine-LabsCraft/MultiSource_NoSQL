"""Point d'entrée du projet MultiMarket."""
import argparse
import json
import logging
import subprocess
import sys

from analyses import exporter
from collecte import initialiser, passage, surveiller, valider
from commun import BASE, CANAUX, RACINE, connexion
from simulation import commande_historique, historique, identifiants_historiques


def restaurer_archives(collection, data, canal, manquants):
    """Réutiliser les originaux du clone sans déplacer ni réécrire les archives."""
    source = CANAUX[canal]
    documents = []
    for identifiant in manquants:
        nom = identifiant + ".json"
        archive = data / "archive" / source / nom
        if not archive.is_file() or (data / "sources" / source / nom).exists():
            continue
        attendu = commande_historique(canal, identifiant)
        # read_text uniformise les fins de ligne LF et CRLF d'un clone Git.
        try:
            texte = archive.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if texte == json.dumps(attendu, ensure_ascii=False, indent=2):
            documents.append(valider(attendu, canal))
    if documents:
        collection.insert_many(documents)
        print(f"{canal} | {len(documents)} commandes restaurées depuis les archives")
    return {doc["order_id"] for doc in documents}


def historique_initial(db, racine=RACINE, *, nombre=500):
    collection = db.commandes
    initialiser(collection)
    data = racine / "data"
    # En cas de reprise, ne pas régénérer les documents déjà intégrés. Une
    # commande en direct ne doit jamais masquer un trou dans le lot de 2025.
    lots = {canal: identifiants_historiques(canal, nombre) for canal in CANAUX}
    for canal, attendus in lots.items():
        presents = set(collection.distinct("order_id", {"order_id": {"$in": attendus}}))
        presents.update(restaurer_archives(collection, data, canal, set(attendus) - presents))
        if len(presents) < nombre:
            historique(canal, nombre, data=data, deja_presents=presents)
    print("Collecte", dict(passage(collection, data)))
    for canal, attendus in lots.items():
        compte = collection.count_documents({"canal": canal, "order_id": {"$in": attendus}})
        print(f"{canal} | {compte}/{nombre} commandes historiques")
        if compte != nombre:
            raise RuntimeError(f"Lot historique incomplet ({canal}), vérifier data/sources et data/rejets")
    exporter(db, racine)


def direct(db, suivi=None):
    """Un seul Ctrl+C arrête les trois simulateurs, puis termine la collecte."""
    initialiser(db.commandes)
    processus = []
    try:
        for source in CANAUX.values():
            processus.append(subprocess.Popen([sys.executable, str(RACINE / (source + ".py"))]))
        surveiller(db.commandes, suivi=suivi)
    except KeyboardInterrupt:
        print("Fin du flux. Collecte des dernières commandes.")
    finally:
        for processus_source in processus:
            if processus_source.poll() is None:
                processus_source.terminate()
            processus_source.wait()
    print(dict(passage(db.commandes, suivi=suivi)))
    exporter(db)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["initialiser", "direct", "actualiser", "interface"])
    p.add_argument("--port", type=int, default=8765, help="port de l’interface locale")
    p.add_argument("--sans-navigateur", action="store_true", help="ne pas ouvrir de nouvel onglet")
    p.add_argument("--visualiser", action="store_true", help="ouvrir le suivi du flux en mode direct")
    args = p.parse_args()
    if args.visualiser and args.action != "direct":
        p.error("--visualiser s’utilise avec direct")
    with connexion() as client:
        db = client[BASE]
        action = args.action
        if action == "interface":
            from interface import lancer_interface
            lancer_interface(db, args.port, not args.sans_navigateur)
        elif action == "initialiser":
            historique_initial(db)
        elif args.visualiser:
            import webbrowser
            from suivi import visualiser

            with visualiser() as suivi:
                print("Suivi du flux local", suivi.url, flush=True)
                webbrowser.open(suivi.url)
                direct(db, suivi)
        elif action == "direct":
            direct(db)
        else:
            print(dict(surveiller(db.commandes, unique=True)))
            exporter(db)

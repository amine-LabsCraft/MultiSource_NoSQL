"""Flux courant à cadence réelle et amorçage historique reproductible."""
import argparse
import json
import random
import time
from datetime import datetime, timedelta
from uuid import uuid4

from commun import CANAUX, DATA, ZONE

# Prix en dirhams. Les articles les moins chers sont achetés plus souvent.
CATALOGUE = [
    ("Câble USB-C", 69.90), ("Souris sans fil", 149), ("Écouteurs", 249),
    ("Chargeur rapide", 189), ("Clé USB 64 Go", 85), ("Coque mobile", 79.50),
    ("Clavier compact", 329), ("Batterie externe", 299), ("Carte mémoire", 129),
    ("Sac à dos", 349), ("Support PC", 199), ("Casque audio", 559),
    ("Enceinte Bluetooth", 499), ("Montre connectée", 849), ("Laptop", 8500),
    ("Routeur Wi-Fi", 449), ("Disque SSD", 799), ("Tablette", 2590),
    ("Smartphone", 3990), ("Écran 24 pouces", 1650),
]
VILLES = ["Casablanca", "Khouribga", "Rabat", "Tanger", "Fès", "Marrakech", "Agadir"]
RUES = ["rue des Oliviers", "avenue Hassan II", "rue du Parc", "avenue Zerktouni"]


def commande(canal, rng, date, identifiant):
    poids = [22, 19, 16, 15, 12, 11, 10, 10, 9, 8, 7, 7, 6, 5, 2, 4, 4, 2, 3, 2]
    if canal == "mobile":
        poids[5], poids[18] = 22, 6
    if canal == "web":
        poids[14], poids[19] = 5, 5
    lignes = []
    for _ in range(rng.choices([1, 2, 3, 4], [40, 35, 18, 7])[0]):
        i = rng.choices(range(len(CATALOGUE)), poids)[0]
        poids[i] = 0
        nom, prix = CATALOGUE[i]
        qte = 1 if prix >= 800 else rng.choices([1, 2, 3, 4], [60, 24, 12, 4])[0]
        lignes.append({"produit_id": f"P{i + 1:03d}", "nom": nom, "quantite": qte,
                       "prix_unitaire": prix})
    annulation = {"web": .09, "mobile": .13, "boutique": .04}[canal]
    doc = {"order_id": identifiant, "client_id": f"C{rng.randint(1, 750):04d}",
           "produits": lignes, "date_commande": date.isoformat(timespec="seconds"),
           "canal": canal, "statut_commande": "annulée" if rng.random() < annulation else "payée"}
    if canal != "boutique":
        doc["livraison"] = {"adresse": f"{rng.randint(1, 160)} {rng.choice(RUES)}",
                            "ville": rng.choice(VILLES)}
    return doc


def deposer(doc, data=DATA):
    source = data / "sources" / CANAUX[doc["canal"]]
    source.mkdir(parents=True, exist_ok=True)
    cible = source / (doc["order_id"] + ".json")
    # Le collecteur voit le fichier uniquement après la fermeture de l'écriture.
    temporaire = source / (uuid4().hex + ".part")
    temporaire.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    temporaire.replace(cible)
    return cible


def identifiants_historiques(canal, nombre=500, annee=2025):
    return [f"MM-{annee}-{canal.upper()}-{i:05d}" for i in range(1, nombre + 1)]


def commande_historique(canal, identifiant, annee=2025):
    debut = datetime(annee, 1, 1, tzinfo=ZONE)
    jours = (debut.replace(year=annee + 1) - debut).days
    rng = random.Random(identifiant)
    date = debut + timedelta(days=rng.randrange(jours), hours=rng.randint(9, 20),
                             minutes=rng.randrange(60), seconds=rng.randrange(60))
    return commande(canal, rng, date, identifiant)


def historique(canal, nombre=500, annee=2025, data=DATA, *, deja_presents=()):
    nouveaux = 0
    for identifiant in identifiants_historiques(canal, nombre, annee):
        if identifiant in deja_presents:
            continue
        if (data / "sources" / CANAUX[canal] / (identifiant + ".json")).exists():
            continue
        deposer(commande_historique(canal, identifiant, annee), data)
        nouveaux += 1
    print(f"{canal} | {nouveaux} nouveaux fichiers déposés pour {annee}", flush=True)


def flux(canal, nombre=None, data=DATA, *, arret=None):
    rng = random.Random()
    i = 0
    while nombre is None or i < nombre:
        if arret is not None and arret.is_set():
            return
        doc = commande(canal, rng, datetime.now(ZONE), f"MM-{canal}-{uuid4().hex}")
        chemin = deposer(doc, data)
        print(f"{doc['date_commande']} | {chemin.name}", flush=True)
        i += 1
        if nombre is None or i < nombre:
            delai = rng.uniform(2, 5)
            if arret is None:
                time.sleep(delai)
            elif arret.wait(delai):
                return


def lancer(canal):
    p = argparse.ArgumentParser(description=f"Simulateur MultiMarket ({canal})")
    p.add_argument("--nombre", type=int, help="limite facultative du flux")
    p.add_argument("--historique", type=int, metavar="ANNEE", help="lot immédiat, 500 par défaut")
    args = p.parse_args()
    if args.nombre is not None and args.nombre < 1:
        p.error("--nombre doit être positif")
    try:
        if args.historique:
            historique(canal, args.nombre or 500, args.historique)
        else:
            flux(canal, args.nombre)
    except KeyboardInterrupt:
        print("Simulation arrêtée.")

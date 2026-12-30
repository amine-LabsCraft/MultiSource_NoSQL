"""Collecte continue des fichiers JSON avec reprise sur incident et quarantaine."""
import argparse
import json
import logging
import time
from collections import Counter
from datetime import datetime
from decimal import Decimal, DecimalException
from uuid import uuid4

from bson import Decimal128
from bson.errors import InvalidDocument
from pymongo.errors import DocumentTooLarge, DuplicateKeyError, PyMongoError

from commun import BASE, CANAUX, DATA, ZONE, connexion

LOG = logging.getLogger("collecte")


def chaine(doc, cle):
    if not isinstance(doc, dict) or not isinstance(doc.get(cle), str) or not doc[cle].strip():
        raise ValueError(f"Champ texte manquant ou vide ({cle})")
    return doc[cle].strip()


def valider(doc, canal):
    """Conserver les champs métier du sujet et encoder les montants en Decimal128."""
    resultat = {k: chaine(doc, k) for k in ("order_id", "client_id", "canal", "statut_commande")}
    if resultat["canal"] != canal or canal not in CANAUX:
        raise ValueError("Canal incompatible avec le dossier")
    if resultat["statut_commande"] not in ("payée", "annulée"):
        raise ValueError("Statut non reconnu")
    valeur = chaine(doc, "date_commande")
    if len(valeur) < 19 or valeur[10] != "T":
        raise ValueError("Date et heure ISO 8601 requises")
    date = datetime.fromisoformat(valeur)
    if date.tzinfo is None:
        date = date.replace(tzinfo=ZONE)
    resultat["date_commande"] = date.astimezone(ZONE).replace(microsecond=date.microsecond // 1000 * 1000)
    if canal == "boutique":
        if "livraison" in doc:
            raise ValueError("Adresse interdite pour la boutique")
    else:
        resultat["livraison"] = {k: chaine(doc.get("livraison"), k) for k in ("adresse", "ville")}
    if not isinstance(doc.get("produits"), list) or not doc["produits"]:
        raise ValueError("Liste des produits vide ou manquante")
    resultat["produits"] = []
    for ligne in doc["produits"]:
        article = {k: chaine(ligne, k) for k in ("produit_id", "nom")}
        qte, prix = ligne.get("quantite"), ligne.get("prix_unitaire")
        if type(qte) is not int or not 1 <= qte <= 2147483647:
            raise ValueError("Quantité entière positive requise")
        if type(prix) not in (Decimal, float, int):
            raise ValueError("Prix numérique requis")
        montant = Decimal(str(prix))
        if not montant.is_finite() or montant <= 0 or montant != montant.quantize(Decimal("0.01")):
            raise ValueError("Prix positif à deux décimales maximum requis")
        article.update(quantite=qte, prix_unitaire=Decimal128(montant.quantize(Decimal("0.01"))))
        resultat["produits"].append(article)
    return resultat


def initialiser(collection):
    collection.create_index("order_id", unique=True)
    collection.create_index([("statut_commande", 1), ("date_commande", 1), ("canal", 1)])


def deplacer(fichier, dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    cible = dossier / fichier.name
    if cible.exists():
        cible = dossier / f"{fichier.stem}-{uuid4().hex}.json"
    fichier.rename(cible)
    return cible


def traiter(fichier, canal, collection, data=DATA):
    try:
        doc = valider(json.loads(fichier.read_text(encoding="utf-8-sig"), parse_float=Decimal,
                                 parse_constant=refuser_constante, object_pairs_hook=objet_unique), canal)
        try:
            collection.insert_one(doc.copy())
            etat = "insérées"
        except DuplicateKeyError:
            existant = collection.find_one({"order_id": doc["order_id"]}, {"_id": 0})
            if existant != doc:
                raise ValueError("Identifiant déjà utilisé avec un contenu différent")
            etat = "doublons"
    except (ValueError, OverflowError, DecimalException, RecursionError, InvalidDocument,
            DocumentTooLarge) as erreur:
        cible = deplacer(fichier, data / "rejets" / CANAUX[canal])
        cible.with_suffix(".txt").write_text(str(erreur), encoding="utf-8")
        LOG.warning("%s | %s", cible.name, erreur)
        return "rejets"
    # Un incident de connexion ou de disque laisse le JSON en attente de reprise.
    deplacer(fichier, data / "archive" / CANAUX[canal])
    return etat


def refuser_constante(valeur):
    raise ValueError(f"Nombre JSON interdit ({valeur})")


def objet_unique(paires):
    """Éviter qu'une seconde clé JSON remplace silencieusement la première."""
    objet = {}
    for cle, valeur in paires:
        if cle in objet:
            raise ValueError(f"Clé JSON répétée ({cle!a})")
        objet[cle] = valeur
    return objet


def passage(collection, data=DATA, *, suivi=None):
    bilan = Counter()
    for canal, source in CANAUX.items():
        dossier = data / "sources" / source
        dossier.mkdir(exist_ok=True, parents=True)
        for fichier in sorted(dossier.glob("*.json")):
            if not fichier.is_file():
                continue
            if suivi is not None:
                suivi.depot(fichier, canal)
            try:
                etat = traiter(fichier, canal, collection, data)
            except OSError as erreur:
                LOG.error("Fichier à réessayer | %s", erreur)
                etat = "en attente"
            bilan[etat] += 1
            if suivi is not None:
                suivi.resultat(fichier, etat)
    return bilan


def surveiller(collection, intervalle=2, unique=False, data=DATA, arret=None, *, suivi=None):
    if not 0 < intervalle <= 10:
        raise ValueError("L'intervalle doit être positif et au plus égal à 10 secondes")
    pret = False
    while True:
        debut = time.monotonic()
        try:
            if not pret:
                initialiser(collection)
                pret = True
            bilan = passage(collection, data, suivi=suivi)
            if suivi is not None:
                suivi.incident = ""
            if bilan or unique:
                LOG.info("Bilan | %s", dict(bilan))
            if unique:
                return bilan
        except (OSError, PyMongoError) as erreur:
            if unique:
                raise
            LOG.error("Nouvel essai au prochain passage | %s", erreur)
            if suivi is not None:
                suivi.incident = "Collecte interrompue. Nouvelle tentative au prochain passage."
        attente = max(0, intervalle - (time.monotonic() - debut))
        if arret is None:
            time.sleep(attente)
        elif arret.wait(attente):
            return


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--une-fois", action="store_true", help="vider les sources puis quitter")
    p.add_argument("--intervalle", type=float, default=2, help="secondes entre passages (max. 10)")
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")
    try:
        with connexion() as client:
            surveiller(client[BASE].commandes, args.intervalle, args.une_fois)
    except KeyboardInterrupt:
        LOG.info("Arrêt du collecteur")

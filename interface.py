"""Console locale de MultiMarket. Seuls les simulateurs peuvent écrire des commandes."""
import json
import logging
import re
from datetime import datetime
from threading import Event, Lock, Thread
from time import perf_counter

from bson import Decimal128, ObjectId, json_util
from pymongo.errors import PyMongoError

from analyses import MONTANT, RAPPORTS, ANNULEE
from collecte import initialiser, objet_unique, passage, refuser_constante
from commun import CANAUX, DATA, ZONE
from simulation import flux
from suivi import visualiser

COLLECTIONS = {"commandes", *("v_" + nom for nom in RAPPORTS)}
ETAPES = {"$match", "$group", "$project", "$sort", "$limit", "$skip", "$count", "$unwind",
          "$set", "$unset", "$addFields", "$sortByCount", "$bucket", "$sample"}
DELAI_MS = 4000
MAX_LIGNES = 100


def verifier_objet(obj, niveau=0):
    """Interdire le JavaScript côté serveur même dans une expression imbriquée."""
    if niveau > 25:
        raise ValueError("Requête trop imbriquée.")
    if isinstance(obj, dict):
        if {"$where", "$function", "$accumulator", "$out", "$merge", "$code"} & obj.keys():
            raise ValueError("Écriture ou exécution de code interdite dans la console.")
        if set(obj) == {"$date"} and isinstance(obj["$date"], str):
            d = datetime.fromisoformat(obj["$date"])
            return d if d.tzinfo else d.replace(tzinfo=ZONE)
        if set(obj) == {"$oid"} and isinstance(obj["$oid"], str) and ObjectId.is_valid(obj["$oid"]):
            return ObjectId(obj["$oid"])
        return {k: verifier_objet(v, niveau + 1) for k, v in obj.items()}
    if isinstance(obj, list):
        return [verifier_objet(v, niveau + 1) for v in obj]
    return obj


def requete(db, texte):
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("Saisissez une requête ou choisissez un exemple.")
    debut = perf_counter()
    texte = texte.strip().removesuffix(";").strip()
    appel = re.fullmatch(r"db\.(\w+)\.(find|findOne|countDocuments|aggregate)\((.*?)\)"
                         r"(?:\.limit\(([0-9]{1,3})\))?", texte, re.S)
    maximum = MAX_LIGNES + 1
    if appel:
        nom, operation, args, limite = appel.groups()
        if limite:
            if operation != "find" or not 1 <= int(limite) <= MAX_LIGNES:
                raise ValueError("Utilisez .limit(1) à .limit(100) après find.")
            maximum = int(limite)
        args = args.strip() or ("[]" if operation == "aggregate" else "{}")
    elif texte.startswith(("{", "[")):
        nom, operation, args = "commandes", "aggregate" if texte.startswith("[") else "find", texte
    else:
        raise ValueError("Utilisez find, findOne, countDocuments ou aggregate avec un argument JSON.")
    if nom not in COLLECTIONS:
        raise ValueError("Choisissez commandes ou une des quatre vues du projet.")
    try:
        obj = verifier_objet(json.loads(args, object_pairs_hook=objet_unique, parse_constant=refuser_constante))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON incorrect à la ligne {exc.lineno}, colonne {exc.colno}. "
                         "Utilisez des guillemets doubles autour des clés.") from exc
    coll = db[nom]
    if operation == "aggregate":
        if not isinstance(obj, list) or len(obj) > 25:
            raise ValueError("aggregate attend une liste de 25 étapes au maximum.")
        for etape in obj:
            if not isinstance(etape, dict) or len(etape) != 1 or not set(etape) <= ETAPES:
                raise ValueError("Étape non autorisée. Utilisez une agrégation en lecture seule.")
        curseur = coll.aggregate(obj + [{"$limit": MAX_LIGNES + 1}], maxTimeMS=DELAI_MS, allowDiskUse=False)
    else:
        if not isinstance(obj, dict):
            raise ValueError("Le filtre doit être un objet JSON.")
        if operation == "countDocuments":
            lignes = [{"nombre": coll.count_documents(obj, maxTimeMS=DELAI_MS)}]
            curseur = None
        else:
            limite = 1 if operation == "findOne" else maximum
            curseur = coll.find(obj).max_time_ms(DELAI_MS).limit(limite)
    tronque = False
    if curseur is not None:
        lignes = []
        taille = 0
        with curseur:
            for doc in curseur:
                taille += len(json_util.dumps(doc))
                if len(lignes) >= MAX_LIGNES or taille > 2_000_000:
                    tronque = True
                    break
                lignes.append(doc)
    return dict(lignes=lignes, tronque=tronque, duree=round(1000 * (perf_counter() - debut)))


def explorer(db, options):
    filtre = {}
    for cle, choix in (("canal", CANAUX), ("statut_commande", ("payée", "annulée"))):
        if options.get(cle):
            if not isinstance(options[cle], str) or options[cle] not in choix:
                raise ValueError("Filtre invalide.")
            filtre[cle] = options[cle]
    recherche = options.get("recherche", "")
    page = options.get("page", 0)
    if type(page) is not int or not 0 <= page <= 1_000_000 or not isinstance(recherche, str) or len(recherche) > 100:
        raise ValueError("Page ou recherche invalide.")
    if recherche.strip():
        motif = {"$regex": re.escape(recherche.strip()), "$options": "i"}
        filtre["$or"] = [{k: motif} for k in ("order_id", "client_id", "produits.nom")]
    groupes = {"$group": {"_id": "$canal", "total": {"$sum": 1}, "annulees": {"$sum": ANNULEE},
                          "ca": {"$sum": {"$cond": [ANNULEE, 0, MONTANT]}}}}
    facettes = {"canaux": [groupes], "lignes": [
        {"$sort": {"date_commande": -1, "_id": -1}}, {"$skip": page * 10}, {"$limit": 10},
        {"$addFields": {"montant_panier": MONTANT}}]}
    resultat = next(db.commandes.aggregate([{"$match": filtre}, {"$facet": facettes}], maxTimeMS=DELAI_MS))
    for doc in resultat["lignes"]:
        doc["date_commande"] = doc["date_commande"].astimezone(ZONE).isoformat()
        doc["montant_panier"] = float(str(doc["montant_panier"]))
    for canal in resultat["canaux"]:
        if isinstance(canal["ca"], Decimal128):
            canal["ca"] = float(canal["ca"].to_decimal())
    return resultat


class Interface:
    def __init__(self, db, data=DATA):
        self.db, self.data = db, data
        self.verrou = Lock()
        self.sources = {}
        self.activer = Event()
        self.fin = Event()
        self.quitter = Event()
        self.erreurs = {}
        self.collecteur = Thread(target=self.collecter, daemon=True)

    def collecter(self):
        # Sans activation explicite, ouvrir l'interface n'écrit rien dans la base.
        while True:
            dernier = self.fin.is_set()
            try:
                passage(self.db.commandes, self.data, suivi=self.suivi)
                self.suivi.incident = ""
            except (OSError, PyMongoError):
                self.suivi.incident = "Collecte interrompue, les fichiers seront repris au prochain passage."
            if dernier:
                return
            self.fin.wait(2)

    def produire(self, canal, nombre, arret):
        try:
            flux(canal, nombre, self.data, arret=arret)
        except OSError:
            logging.exception("Échec du générateur %s", canal)
            self.erreurs[canal] = "Impossible de déposer le fichier. Vérifiez le dossier de la source."

    def etat(self):
        with self.verrou:
            return dict(actifs=[c for c, (t, _) in self.sources.items() if t.is_alive()],
                        collecte=self.activer.is_set(), erreurs=self.erreurs.copy())

    def commander(self, options):
        canal, action, nombre = (options.get(k) for k in ("canal", "action", "nombre"))
        if canal not in (*CANAUX, "tous") or action not in ("demarrer", "arreter"):
            raise ValueError("Commande de génération invalide.")
        if nombre is not None and (type(nombre) is not int or not 1 <= nombre <= 500):
            raise ValueError("Le nombre doit être compris entre 1 et 500 par canal.")
        with self.verrou:
            if self.fin.is_set():
                raise ValueError("Interface arrêtée.")
            if action == "demarrer" and not self.activer.is_set():
                initialiser(self.db.commandes)
                self.collecteur.start()
                self.activer.set()
            for c in CANAUX if canal == "tous" else [canal]:
                if c in self.sources:
                    thread, arret = self.sources[c]
                    if action == "arreter":
                        arret.set()
                        thread.join(timeout=1)
                    if thread.is_alive():
                        continue
                if action == "demarrer":
                    self.erreurs.pop(c, None)
                    arret = Event()
                    t = Thread(target=self.produire, args=(c, nombre, arret), daemon=True)
                    self.sources[c] = t, arret
                    t.start()
        return self.etat()

    def fermer(self):
        with self.verrou:
            for thread, arret in self.sources.values():
                arret.set()
                thread.join(timeout=3)
            self.fin.set()
        if self.activer.is_set():
            self.collecteur.join()

    def api(self, chemin, options):
        if chemin == "/api/explorer":
            return explorer(self.db, options)
        if chemin == "/api/requete":
            return requete(self.db, options.get("texte"))
        if chemin == "/api/generateurs":
            return self.commander(options)
        if chemin == "/api/etat":
            return self.etat()
        if chemin == "/api/quitter":
            self.quitter.set()
            return {"fermeture": True}
        raise ValueError("Opération inconnue.")


def lancer_interface(db, port=8765, navigateur=True):
    import webbrowser
    app = Interface(db)
    try:
        with visualiser(application=app, port=port) as suivi:
            print("MultiMarket", suivi.url, flush=True)
            if navigateur:
                webbrowser.open(suivi.url)
            try:
                app.quitter.wait()
            except KeyboardInterrupt:
                print("Arrêt des générateurs et de l’interface.")
    finally:
        app.fermer()

"""Tests sur une base et des répertoires temporaires, sans modifier multi_market."""
import json
import random
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from pymongo.errors import AutoReconnect

from analyses import RAPPORTS, installer_vues
from collecte import initialiser, passage, surveiller, traiter, valider
from commun import CANAUX, ZONE, connexion
from interface import Interface, explorer, requete
from projet import historique_initial
from simulation import commande, commande_historique, deposer, flux, historique
from suivi import visualiser
from verifier import controle


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        client = connexion()
        self.addCleanup(client.close)
        nom = "mm_test_" + uuid4().hex
        self.db = client[nom]
        self.db.create_collection("commandes")
        self.addCleanup(client.drop_database, nom)
        self.col = self.db.commandes
        initialiser(self.col)
        self.doc = commande("web", random.Random(3), datetime.now(ZONE), "t1")

    def test_validation_des_canaux(self):
        for canal in CANAUX:
            d = commande(canal, random.Random(42), datetime.now(ZONE), canal)
            self.assertEqual("livraison" in valider(d, canal), canal != "boutique")
            d.pop("livraison", None)
            if canal == "boutique":
                d["livraison"] = {}
            with self.assertRaises(ValueError):
                valider(d, canal)
        for valeur in (0, -1, True, 1.5, "1"):
            self.doc["produits"][0]["quantite"] = valeur
            with self.assertRaises(ValueError):
                valider(self.doc, "web")
        with self.assertRaises(ValueError):
            surveiller(self.col, 11, True, self.data)

    def test_reprise_et_rejets(self):
        f = deposer(self.doc, self.data)
        (f.parent / "corrompu.json").write_text("{", encoding="utf-8")
        (f.parent / "en_cours.part").write_text("{}", encoding="utf-8")
        self.assertEqual(passage(self.col, self.data), {"insérées": 1, "rejets": 1})
        deposer(self.doc, self.data)
        self.assertEqual(passage(self.col, self.data), {"doublons": 1})
        deposer(dict(self.doc, client_id="conflit"), self.data)
        self.assertEqual(passage(self.col, self.data), {"rejets": 1})
        self.assertEqual(self.col.count_documents({}), 1)
        self.assertEqual(len(list((self.data / "archive").rglob("*.json"))), 2)
        self.assertEqual(len(list((self.data / "rejets").rglob("*.txt"))), 2)
        self.assertTrue((f.parent / "en_cours.part").exists())

    def test_panne_mongo(self):
        f = deposer(self.doc, self.data)
        col = Mock()
        col.insert_one.side_effect = AutoReconnect("incident simulé")
        with self.assertRaises(AutoReconnect):
            traiter(f, "web", col, self.data)
        self.assertTrue(f.is_file())
        self.assertEqual(passage(self.col, self.data), {"insérées": 1})

    def test_cles_repetees(self):
        f = deposer(self.doc, self.data)
        contenu = f.read_text(encoding="utf-8")
        f.write_text(contenu.replace('"quantite":', '"quantite": 99, "quantite":', 1),
                     encoding="utf-8")
        self.assertEqual(passage(self.col, self.data), {"rejets": 1})
        self.assertEqual(self.col.count_documents({}), 0)
        motif = next((self.data / "rejets").rglob("*.txt"))
        self.assertIn("quantite", motif.read_text(encoding="utf-8"))

    def test_reprise_historique_partielle(self):
        data = self.data / "data"
        historique("web", 1, data=data)
        # Une deuxième commande du même canal ne remplace pas la référence manquante.
        deposer(self.doc, data)
        self.assertEqual(passage(self.col, data), {"insérées": 2})
        for _ in range(2):
            historique_initial(self.db, self.data, nombre=2)
            self.assertEqual(self.col.count_documents({}), 7)
            self.assertEqual(len(list((data / "archive").rglob("*.json"))), 7)
            self.assertIsNotNone(self.col.find_one({"order_id": "MM-2025-WEB-00002"}))

    def test_restauration_clone(self):
        archives = self.data / "data" / "archive"
        for canal, source in CANAUX.items():
            dossier = archives / source
            dossier.mkdir(parents=True)
            identifiant = f"MM-2025-{canal.upper()}-00001"
            doc = commande_historique(canal, identifiant)
            (dossier / f"{identifiant}.json").write_text(
                json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8", newline="\r\n")
        originaux = {f: f.read_bytes() for f in archives.rglob("*.json")}
        historique_initial(self.db, self.data, nombre=1)
        self.assertEqual(self.col.count_documents({}), 3)
        self.assertEqual({f: f.read_bytes() for f in archives.rglob("*.json")}, originaux)
        # Une archive divergente et un fichier sans lien restent intacts.
        autre = archives / "site_web" / "inconnu.json"
        autre.write_bytes(b"{}")
        modifie = archives / "site_web" / "MM-2025-WEB-00002.json"
        modifie.write_bytes(b'{"champ":"original"}')
        historique_initial(self.db, self.data, nombre=2)
        self.assertEqual(self.col.count_documents({}), 6)
        self.assertEqual(autre.read_bytes(), b"{}")
        self.assertEqual(modifie.read_bytes(), b'{"champ":"original"}')
        self.assertEqual(len(list(archives.rglob("*.json"))), 8)

    def test_controle_faits_powerbi(self):
        historique_initial(self.db, self.data, nombre=2)
        controle(self.db, self.data, minimum=2)
        fichier = self.data / "resultats" / "modele.json"
        original = fichier.read_text(encoding="utf-8")
        for table, colonne in (("activite", "ca_mad"), ("articles", "quantite")):
            with self.subTest(table=table):
                chiffres = json.loads(original)
                chiffres[table][0][colonne] += 1
                fichier.write_text(json.dumps(chiffres), encoding="utf-8")
                with self.assertRaisesRegex(AssertionError, table):
                    controle(self.db, self.data, minimum=2)

    def test_rapports(self):
        self.doc.update(date_commande="2025-01-31T23:30:00+00:00", statut_commande="payée",
                        produits=[{"produit_id": "A", "nom": "A", "quantite": 3, "prix_unitaire": 1.1},
                                  {"produit_id": "B", "nom": "B", "quantite": 1, "prix_unitaire": 2}])
        deposer(self.doc, self.data)
        deposer(dict(self.doc, order_id="t2", statut_commande="annulée"), self.data)
        deposer(dict(self.doc, order_id="t3", produits=self.doc["produits"][1:]), self.data)
        passage(self.col, self.data)
        installer_vues(self.db)
        r = {k: list(self.db["v_" + k].find()) for k in RAPPORTS}
        self.assertEqual(r["ca_mensuel"][0]["mois"], "2025-02")
        self.assertEqual(r["ca_mensuel"][0]["ca_mad"].to_decimal(), Decimal("7.30"))
        self.assertEqual(r["panier_moyen"][0]["panier_mad"].to_decimal(), Decimal("3.65"))
        self.assertEqual(r["annulations"][0]["taux_pct"], 33.33)
        self.assertEqual([d["quantite"] for d in r["top_produits"]], [3, 2])

    def test_console_mongo(self):
        self.col.insert_one(valider(self.doc, "web"))
        self.col.insert_one(valider(dict(self.doc, order_id="t2", statut_commande="annulée"), "web"))
        installer_vues(self.db)
        self.assertEqual(requete(self.db, 'db.commandes.countDocuments({})')["lignes"], [{"nombre": 2}])
        self.assertEqual(len(requete(self.db, 'db.commandes.find({}).limit(1)')["lignes"]), 1)
        self.assertEqual(requete(self.db, '{"order_id":"t1"}')["lignes"][0]["order_id"], "t1")
        self.assertEqual(requete(self.db, '[{"$count":"n"}]')["lignes"], [{"n": 2}])
        for nom in RAPPORTS:
            self.assertIn("lignes", requete(self.db, f"db.v_{nom}.find()"))
        self.assertEqual(explorer(self.db, {"recherche": "T2"})["canaux"][0]["ca"], 0)
        for interdit in ('db.commandes.deleteMany({})', 'db.autre.find({})', '{"$where":"true"}',
                         '[{"$out":"test"}]', '[{"$merge":"test"}]', '[{"$lookup":{}}]',
                         '[{"$project":{"x":{"$function":{}}}}]', 'db.commandes.find({}).limit(501)'):
            with self.subTest(interdit=interdit), self.assertRaises(ValueError):
                requete(self.db, interdit)
        self.assertEqual(self.col.count_documents({}), 2)

    def test_interface_locale(self):
        app = Interface(self.db, self.data)
        self.addCleanup(app.fermer)
        with visualiser(self.data, application=app) as suivi:
            def appel(route, corps, origine):
                req = Request(suivi.url + "api/" + route, json.dumps(corps).encode(),
                              {"Content-Type": "application/json", "Origin": origine, "X-MultiMarket": "1"})
                with urlopen(req, timeout=5) as rep:
                    return json.load(rep)

            origine = suivi.url.rstrip("/")
            lancement = {"action": "demarrer", "canal": "tous", "nombre": 1}
            with self.assertRaises(HTTPError) as erreur:
                appel("generateurs", lancement, "https://example.org")
            self.assertEqual(erreur.exception.code, 403)
            self.assertFalse(appel("etat", {}, origine)["collecte"])
            self.assertEqual(appel("explorer", {}, origine)["lignes"], [])
            appel("generateurs", lancement, origine)
            limite = time.monotonic() + 7
            while self.col.count_documents({}) < 3 and time.monotonic() < limite:
                time.sleep(.1)
            self.assertEqual(self.col.count_documents({}), 3)
            self.assertEqual(len(appel("explorer", {}, origine)["canaux"]), 3)
            appel("generateurs", {"action": "demarrer", "canal": "web"}, origine)
            self.assertEqual(appel("etat", {}, origine)["actifs"], ["web"])
            self.assertEqual(appel("generateurs", {"action": "arreter", "canal": "tous"}, origine)["actifs"], [])
            self.assertTrue(appel("quitter", {}, origine)["fermeture"])

    def test_visualisation(self):
        with visualiser(self.data) as suivi:
            def lire():
                with urlopen(suivi.url + "flux.json", timeout=3) as reponse:
                    return json.load(reponse)

            with urlopen(suivi.url, timeout=3) as page:
                self.assertIn(b'data-mode="direct"', page.read())
            with self.assertRaises(HTTPError) as erreur:
                urlopen(suivi.url + "commun.py", timeout=3)
            self.assertEqual(erreur.exception.code, 404)
            f = deposer(self.doc, self.data)
            f.with_suffix(".part").write_bytes(b"{}")
            limite = time.monotonic() + 4
            while not lire()["lignes"] and time.monotonic() < limite:
                time.sleep(.1)
            ligne = lire()["lignes"][0]
            self.assertEqual(ligne["etat"], "en attente")
            self.assertEqual(json.loads(ligne["texte"]), self.doc)
            col = Mock()
            col.insert_one.side_effect = AutoReconnect("incident simulé")
            with self.assertRaises(AutoReconnect):
                passage(col, self.data, suivi=suivi)
            self.assertEqual(lire()["bilan"], {})
            passage(self.col, self.data, suivi=suivi)
            deposer(self.doc, self.data)
            (f.parent / "invalide.json").write_bytes(b"{")
            passage(self.col, self.data, suivi=suivi)
            fin = lire()
            self.assertEqual(fin["canaux"], {"web": 3})
            self.assertEqual(fin["bilan"], {"insérées": 1, "doublons": 1, "rejets": 1})
            self.assertEqual(self.col.count_documents({}), 1)

    def test_flux_reel(self):
        arret = threading.Event()
        with ThreadPoolExecutor(max_workers=4) as pool:
            veille = pool.submit(surveiller, self.col, 2, False, self.data, arret)
            try:
                sources = [pool.submit(flux, c, 3, self.data) for c in CANAUX]
                for source in sources:
                    source.result(timeout=20)
                limite = time.monotonic() + 10
                while self.col.count_documents({}) < 9 and time.monotonic() < limite:
                    time.sleep(.1)
            finally:
                arret.set()
                veille.result(timeout=10)
        for canal in CANAUX:
            self.assertEqual(self.col.count_documents({"canal": canal}), 3)
        self.assertEqual(len(list((self.data / "archive").rglob("*.json"))), 9)


if __name__ == "__main__":
    unittest.main(verbosity=2)

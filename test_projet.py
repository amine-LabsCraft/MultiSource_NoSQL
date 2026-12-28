"""Tests sur une base et des répertoires temporaires, sans modifier multi_market."""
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
from uuid import uuid4

from pymongo.errors import AutoReconnect

from analyses import RAPPORTS, installer_vues
from collecte import initialiser, passage, surveiller, traiter, valider
from commun import CANAUX, ZONE, connexion
from simulation import commande, deposer, flux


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

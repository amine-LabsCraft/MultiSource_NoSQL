"""Recalcul indépendant depuis les archives. Lecture seule de MongoDB."""
import json
from collections import Counter
from datetime import datetime
from decimal import Decimal

from analyses import RAPPORTS
from commun import BASE, CANAUX, DATA, RACINE, ZONE, connexion


def controle(db):
    total, annulees, quantites, ventes, mensuel = (Counter() for _ in range(5))
    archives = {}
    for f in (DATA / "archive").glob("*/*.json"):
        d = json.loads(f.read_text(encoding="utf-8-sig"), parse_float=Decimal)
        identifiant, canal = d["order_id"], d["canal"]
        assert CANAUX[canal] == f.parent.name and ("livraison" in d) == (canal != "boutique")
        if identifiant in archives:
            assert d == archives[identifiant], identifiant
            continue
        archives[identifiant] = d
        total[canal] += 1
        if d["statut_commande"] == "annulée":
            annulees[canal] += 1
            continue
        date = datetime.fromisoformat(d["date_commande"])
        if date.tzinfo is None:
            date = date.replace(tzinfo=ZONE)
        mois = date.astimezone(ZONE).strftime("%Y-%m")
        for p in d["produits"]:
            montant = Decimal(p["prix_unitaire"]) * p["quantite"]
            ventes[canal] += montant
            mensuel[mois, canal] += montant
            quantites[p["produit_id"]] += p["quantite"]
    assert min(total[c] for c in CANAUX) >= 500
    assert len(archives) == db.commandes.count_documents({})
    assert set(archives) == set(db.commandes.distinct("order_id"))
    for nom, pipeline in RAPPORTS.items():
        lignes = list(db["v_" + nom].find())
        assert lignes == list(db.commandes.aggregate(pipeline)), nom
        fichier = RACINE / "reporting" / "Charts" / f"{nom}.json"
        export = json.loads(fichier.read_text(encoding="utf-8"))
        assert export == json.loads(json.dumps(lignes, default=lambda v: float(v.to_decimal()))), fichier
        if nom == "ca_mensuel":
            assert {(r["mois"], r["canal"]): r["ca_mad"].to_decimal() for r in lignes} == mensuel
        elif nom == "top_produits":
            assert [(r["produit_id"], r["quantite"]) for r in lignes] == sorted(
                quantites.items(), key=lambda x: (-x[1], x[0]))[:10]
        elif nom == "annulations":
            assert len(lignes) == len(total)
            for r in lignes:
                c = r["canal"]
                assert r["commandes"] == total[c] and r["annulees"] == annulees[c]
                assert abs(r["taux_pct"] - 100 * annulees[c] / total[c]) <= .005001
        elif nom == "panier_moyen":
            assert len(lignes) == len(ventes)
            for r in lignes:
                c = r["canal"]
                assert r["ca_mad"].to_decimal() == ventes[c]
                assert r["payees"] == total[c] - annulees[c]
                assert r["panier_mad"].to_decimal() == round(ventes[c] / r["payees"], 2)
        print(f"OK | {nom} | {len(lignes)} lignes")
    print(f"{total.total()} commandes, {annulees.total()} annulées, {quantites.total()} unités")
    print(f"CA total {ventes.total():.2f} MAD")


if __name__ == "__main__":
    with connexion() as client:
        controle(client[BASE])

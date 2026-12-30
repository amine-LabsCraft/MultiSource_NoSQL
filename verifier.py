"""Recalcul indépendant depuis les archives. Lecture seule de MongoDB."""
import json
from collections import Counter
from datetime import datetime
from decimal import Decimal

from analyses import RAPPORTS
from collecte import valider
from commun import BASE, CANAUX, RACINE, ZONE, connexion


def controler_modele(fichier, activite, articles):
    """Contrôler le grain et les chiffres des deux tables lues par Power BI."""
    modele = json.loads(fichier.read_text(encoding="utf-8"), parse_float=Decimal)
    for table, cles, attendu in [
        ("activite", ("mois", "canal"), activite),
        ("articles", ("mois", "canal", "produit_id"), articles),
    ]:
        lignes = modele[table]
        assert len(lignes) == len(attendu), f"{table} | nombre de lignes inattendu"
        observe = {tuple(ligne[c] for c in cles): ligne for ligne in lignes}
        assert observe.keys() == attendu.keys(), f"{table} | clé manquante ou répétée"
        for cle, ligne in attendu.items():
            assert observe[cle] == ligne, f"{table} | {cle} | {observe[cle]} au lieu de {ligne}"
        print(f"OK | {table} | {len(lignes)} lignes")


def controle(db, racine=RACINE, *, minimum=500):
    if not __debug__:
        raise RuntimeError("Exécuter les contrôles sans l'option Python -O")
    total, annulees, quantites, ventes, mensuel = (Counter() for _ in range(5))
    archives = {}
    activite, articles = {}, {}
    for f in (racine / "data" / "archive").glob("*/*.json"):
        d = json.loads(f.read_text(encoding="utf-8-sig"), parse_float=Decimal)
        identifiant, canal = d["order_id"].strip(), d["canal"].strip()
        assert CANAUX[canal] == f.parent.name and ("livraison" in d) == (canal != "boutique")
        if identifiant in archives:
            # Comme le collecteur, tolérer deux représentations du même document
            # (par exemple deux dates ISO explicitant le même instant).
            assert valider(d, canal) == valider(archives[identifiant], canal), identifiant
            continue
        archives[identifiant] = d
        total[canal] += 1
        date = datetime.fromisoformat(d["date_commande"].strip())
        if date.tzinfo is None:
            date = date.replace(tzinfo=ZONE)
        mois = date.astimezone(ZONE).strftime("%Y-%m")
        ligne = activite.setdefault((mois, canal), {
            "mois": mois, "canal": canal, "commandes": 0, "annulees": 0, "ca_mad": 0})
        ligne["commandes"] += 1
        if d["statut_commande"].strip() == "annulée":
            ligne["annulees"] += 1
            annulees[canal] += 1
            continue
        for p in d["produits"]:
            produit = p["produit_id"].strip()
            montant = Decimal(p["prix_unitaire"]) * p["quantite"]
            ligne["ca_mad"] += montant
            article = articles.setdefault((mois, canal, produit), {
                "mois": mois, "canal": canal, "produit_id": produit,
                "nom": p["nom"].strip(), "quantite": 0})
            assert article["nom"] == p["nom"].strip(), f"Nom incohérent pour {produit}"
            article["quantite"] += p["quantite"]
            ventes[canal] += montant
            mensuel[mois, canal] += montant
            quantites[produit] += p["quantite"]
    assert min(total[c] for c in CANAUX) >= minimum, "Nombre de commandes par canal insuffisant"
    assert len(archives) == db.commandes.count_documents({})
    assert set(archives) == set(db.commandes.distinct("order_id"))
    for nom, pipeline in RAPPORTS.items():
        lignes = list(db["v_" + nom].find())
        assert lignes == list(db.commandes.aggregate(pipeline)), nom
        fichier = racine / "reporting" / "Charts" / f"{nom}.json"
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
    controler_modele(racine / "resultats" / "modele.json", activite, articles)
    print(f"{total.total()} commandes, {annulees.total()} annulées, {quantites.total()} unités")
    print(f"CA total {ventes.total():.2f} MAD")


if __name__ == "__main__":
    with connexion() as client:
        controle(client[BASE])

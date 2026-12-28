"""Quatre rapports MongoDB et exports locaux pour les outils de visualisation."""
import csv
import json

from bson import Decimal128

from commun import BASE, RACINE, ZONE, connexion

PAYEES = {"$match": {"statut_commande": "payée"}}
MOIS = {"$dateToString": {"format": "%Y-%m", "date": "$date_commande", "timezone": ZONE.key}}
MONTANT = {"$sum": {"$map": {
    "input": "$produits", "as": "p",
    "in": {"$multiply": ["$$p.quantite", "$$p.prix_unitaire"]},
}}}
ANNULEE = {"$cond": [{"$eq": ["$statut_commande", "annulée"]}, 1, 0]}

# Une ligne par commande pour les montants et les taux. Seules les ventes
# par produit nécessitent de déplier le tableau produits.
RAPPORTS = {
    "ca_mensuel": [
        PAYEES,
        {"$project": {"mois": MOIS, "canal": 1, "montant": MONTANT}},
        {"$group": {"_id": {"mois": "$mois", "canal": "$canal"},
                    "ca_mad": {"$sum": "$montant"}}},
        {"$project": {"_id": 0, "mois": "$_id.mois", "canal": "$_id.canal", "ca_mad": 1}},
        {"$sort": {"mois": 1, "canal": 1}},
    ],
    "top_produits": [
        PAYEES,
        {"$unwind": "$produits"},
        {"$group": {"_id": "$produits.produit_id", "nom": {"$first": "$produits.nom"},
                    "quantite": {"$sum": "$produits.quantite"}}},
        {"$sort": {"quantite": -1, "_id": 1}},
        {"$limit": 10},
        {"$project": {"_id": 0, "produit_id": "$_id", "nom": 1, "quantite": 1}},
    ],
    "annulations": [
        {"$group": {"_id": "$canal", "commandes": {"$sum": 1}, "annulees": {"$sum": ANNULEE}}},
        {"$project": {"_id": 0, "canal": "$_id", "commandes": 1, "annulees": 1,
                      "taux_pct": {"$round": [{"$multiply": [
                          {"$divide": ["$annulees", "$commandes"]}, 100]}, 2]}}},
        {"$sort": {"canal": 1}},
    ],
    "panier_moyen": [
        PAYEES,
        {"$project": {"canal": 1, "montant": MONTANT}},
        {"$group": {"_id": "$canal", "payees": {"$sum": 1}, "ca_mad": {"$sum": "$montant"},
                    "moyenne": {"$avg": "$montant"}}},
        {"$project": {"_id": 0, "canal": "$_id", "payees": 1, "ca_mad": 1,
                      "panier_mad": {"$round": ["$moyenne", 2]}}},
        {"$sort": {"canal": 1}},
    ],
}

# Les deux tables de faits conservent le détail nécessaire aux filtres locaux.
# Un seul $facet évite de mélanger plusieurs états du flux dans les exports.
FAITS = {
    "activite": [
        {"$group": {"_id": {"mois": MOIS, "canal": "$canal"},
                    "commandes": {"$sum": 1}, "annulees": {"$sum": ANNULEE},
                    "ca_mad": {"$sum": {"$cond": [
                        {"$eq": ["$statut_commande", "payée"]}, MONTANT, 0]}}}},
        {"$project": {"_id": 0, "mois": "$_id.mois", "canal": "$_id.canal",
                      "commandes": 1, "annulees": 1, "ca_mad": 1}},
        {"$sort": {"mois": 1, "canal": 1}},
    ],
    "articles": [
        PAYEES,
        {"$unwind": "$produits"},
        {"$group": {"_id": {"mois": MOIS, "canal": "$canal", "id": "$produits.produit_id"},
                    "nom": {"$first": "$produits.nom"}, "quantite": {"$sum": "$produits.quantite"}}},
        {"$project": {"_id": 0, "mois": "$_id.mois", "canal": "$_id.canal",
                      "produit_id": "$_id.id", "nom": 1, "quantite": 1}},
        {"$sort": {"mois": 1, "canal": 1, "produit_id": 1}},
    ],
}


def installer_vues(db):
    """Créer les vues manquantes, sans modifier un objet qui existe déjà."""
    existants = set(db.list_collection_names())
    for nom, pipeline in RAPPORTS.items():
        vue = "v_" + nom
        if vue not in existants:
            db.command("create", vue, viewOn="commandes", pipeline=pipeline)


def nombre(valeur):
    if isinstance(valeur, Decimal128):
        return float(valeur.to_decimal())
    raise TypeError(type(valeur).__name__)


def ecrire_json(fichier, objet):
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps(objet, ensure_ascii=False, indent=2, default=nombre), encoding="utf-8")


def exporter(db, racine=RACINE):
    installer_vues(db)
    resultats = next(db.commandes.aggregate([{"$facet": {**RAPPORTS, **FAITS}}]))
    rapports = racine / "resultats"
    for nom, pipeline in RAPPORTS.items():
        lignes = resultats[nom]
        ecrire_json(racine / "pipelines" / f"{nom}.json", pipeline)
        ecrire_json(racine / "reporting" / "Charts" / f"{nom}.json", lignes)
        rapports.mkdir(exist_ok=True)
        with (rapports / f"{nom}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            if lignes:
                writer = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=";")
                writer.writeheader()
                for ligne in lignes:
                    writer.writerow({k: str(v).replace(".", ",") if isinstance(v, (Decimal128, float))
                                     else v for k, v in ligne.items()})
        print(f"{nom} | {len(lignes)} lignes")
    faits = {k: resultats[k] for k in FAITS}
    ecrire_json(rapports / "modele.json", faits)
    modele = racine / "reporting" / "modele.html"
    if modele.is_file():
        # Les noms de produits proviennent des données. Interdire la fermeture d'une balise script.
        donnees = json.dumps(faits, ensure_ascii=False, default=nombre).replace("<", r"\u003c")
        contenu = modele.read_text(encoding="utf-8").replace("__DONNEES__", donnees)
        (racine / "Tableau_de_bord.html").write_text(contenu, encoding="utf-8")
    return resultats


if __name__ == "__main__":
    with connexion() as client:
        exporter(client[BASE])

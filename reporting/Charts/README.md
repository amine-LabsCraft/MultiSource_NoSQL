# Tableau de bord MongoDB Atlas Charts

Le serveur du projet fonctionne sur 127.0.0.1. Le modèle [MultiMarket.charts](MultiMarket.charts) a été construit localement avec quatre graphiques, selon la structure d’un [exemple MongoDB](https://github.com/mongodb/atlas-billing). Les jeux de données proviennent des agrégations locales. Aucun déploiement Atlas n’a été réalisé. La compatibilité du fichier avec l’importateur Atlas reste à vérifier.

## Importer les quatre sources

Dans un projet Atlas de démonstration autorisé, créer quatre collections vides dans la base multi_market. Avec Compass connecté à ce projet, importer chaque tableau JSON de ce dossier dans la collection du même nom. Ces exports agrégés ne comportent ni adresses ni identifiants de clients. Éviter d’ajouter un deuxième exemplaire du même lot dans une collection déjà remplie.

| Fichier | Collection | Nombre de lignes du lot initial |
|---|---|---:|
| ca_mensuel.json | ca_mensuel | 36 |
| top_produits.json | top_produits | 10 |
| annulations.json | annulations | 3 |
| panier_moyen.json | panier_moyen | 3 |

Dans Atlas Charts, ouvrir **Dashboards > Add Dashboard > Import Dashboard**. Sélectionner MultiMarket.charts, puis associer chaque source de destination à la collection correspondante. Vérifier le graphique de novembre, qui doit afficher 170 969,90 MAD pour les trois canaux réunis.

## Configuration des graphiques

Si la version d’Atlas exige un fichier exporté par son interface, créer un tableau de bord avec les réglages ci-dessous. Les données sont déjà agrégées. Le taux est exprimé en points de pourcentage, sans multiplication supplémentaire par 100.

| Titre et source | Type | Axe X | Axe Y | Réglage |
|---|---|---|---|---|
| CA mensuel · ca_mensuel | Stacked Column | mois | SUM(ca_mad) | Série canal, mois croissant |
| Top 10 · top_produits | Bar | SUM(quantite) | nom | Quantité décroissante |
| Annulations · annulations | Column | canal | SUM(taux_pct) | Ajouter le suffixe % |
| Panier moyen · panier_moyen | Bar | SUM(panier_mad) | canal | Deux décimales, MAD |

Pour un déploiement qui dispose déjà de commandes au format BSON du projet, les quatre pipelines du dossier [pipelines](../../pipelines/) peuvent aussi alimenter quatre vues liées à la collection de commandes à la place des instantanés.

[Documentation des sources Atlas Charts](https://www.mongodb.com/docs/charts/manage-data-sources/) · [Procédure d’import et d’export](https://www.mongodb.com/docs/charts/dashboards/dashboard-import-export/)

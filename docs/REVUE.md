# Revue technique de MultiMarket

**Résultat du contrôle** — Les 1 500 archives de 2025, importées dans une base MongoDB temporaire, donnent 1 364 commandes payées, 136 annulations, 4 129 unités et 1 655 505,60 MAD de chiffre d’affaires. Le recalcul indépendant depuis les fichiers retrouve les quatre rapports et les 679 lignes des deux tables de faits. La revue a laissé les données de démonstration intactes.

## Quatre défauts corrigés

| Risque observé | Correction apportée | Cas vérifié |
|---|---|---|
| Un lot historique partiel provoquait la régénération de commandes déjà intégrées. Le total du canal pouvait aussi masquer une référence historique manquante. | [projet.py](../projet.py) vérifie les identifiants attendus, canal par canal. [simulation.py](../simulation.py) saute les références présentes. | Avec une commande historique et une commande hors lot sur le web, la reprise ajoute uniquement les références manquantes. Un second lancement laisse le nombre de fichiers archivés inchangé. |
| Sur un clone contenant les archives mais sans base de données, l’initialisation pouvait doubler les fichiers archivés. | [projet.py](../projet.py) restaure les références du lot dont le fichier est identique à la génération attendue, en acceptant les fins de ligne LF et CRLF. Les fichiers différents sont préservés. | Deux initialisations successives sur une copie des 1 500 archives ont conservé les 1 500 noms et contenus à l’octet près. La base temporaire contenait 1 500 commandes après chaque passage. |
| Dans un objet JSON comportant deux clés `quantite`, la dernière valeur remplaçait la première sans avertissement. | [collecte.py](../collecte.py) refuse les clés répétées, y compris dans les objets imbriqués. Le fichier rejoint les rejets avec un motif. | Une deuxième clé dans la même ligne de produit entraîne un rejet et aucune insertion. |
| Les quatre rapports pouvaient être justes alors que le fichier utilisé par Power BI contenait une erreur. | [verifier.py](../verifier.py) recalcule les deux tables de faits depuis les archives et compare les clés ainsi que chaque valeur avec [modele.json](../resultats/modele.json). | Le contrôle détecte une modification de 1 MAD sur une ligne d’activité et d’une unité sur une ligne d’article. |

## Ce que les contrôles établissent

Les [neuf tests d’intégration](../test_projet.py) ont réussi sur des bases temporaires. En complément des quatre cas ci-dessus, les cinq autres tests couvrent les règles de livraison et de quantité, les rejets et reprises, la panne simulée, les agrégations avec changement de mois au Maroc et le fonctionnement simultané des trois sources avec neuf commandes.

| Données de 2025 | Lignes | Contrôle effectué |
|---|---:|---|
| Chiffre d’affaires | 36 | Montants des commandes payées, par mois et canal |
| Produits | 10 | Somme des unités et classement par produit |
| Annulations | 3 | Nombre et taux sur toutes les commandes de chaque canal |
| Panier moyen | 3 | Total des ventes divisé par le nombre de commandes payées |
| Activite | 36 | Commandes, annulations et CA par couple mois et canal |
| Articles | 643 | Nom et quantité par combinaison de mois, canal et produit |

Les cinq relations du [modèle Power BI](../reporting/PowerBI/MultiMarket.SemanticModel/definition/relationships.tmdl) permettent de filtrer les deux tables par mois et par canal. La dimension des produits filtre uniquement les unités. Les [mesures DAX](../reporting/PowerBI/MultiMarket.SemanticModel/definition/tables/Activite.tmdl) calculent les ratios sur les totaux filtrés.

## Améliorations réalisées lors de la seconde passe

- **Lecture du [tableau HTML](../Tableau_de_bord.html).** Le premier exercice s’affichait encore quand de nouvelles commandes arrivaient l’année suivante. Désormais, l’ouverture et la réinitialisation sélectionnent la dernière année disponible. Chaque courbe s’interrompt pendant les mois sans données. Les flèches gauche et droite permettent de consulter les valeurs au clavier, et un tableau donne le détail mensuel.
- **Portabilité de Power BI.** Le chemin du fichier source dépendait du poste d’origine. La commande `python powerbi.py` prépare une [copie du projet](../powerbi.py) liée au fichier local. Il suffit d’ouvrir le PBIP obtenu et de cliquer sur **Actualiser**. Le PBIX d’origine conserve ses données intégrées.
- **Documentation.** La [vue d’ensemble](architecture/multimarket.svg) réunit sur une image les flux, l’entrepôt et les restitutions. L’[exemple chiffré](architecture/03-mongodb.svg) montre pourquoi le panier moyen compte une seule commande de 554 MAD tandis que le classement des produits retient quatre unités.

## Limites à connaître

Le [modèle Charts](../reporting/Charts/MultiMarket.charts) référence quatre sources dont les champs sont présents dans les exports. L’import et l’affichage dans un compte Atlas restent à valider. Le test de flux de neuf commandes vérifie le fonctionnement simultané des trois canaux. Il ne mesure ni la capacité maximale du système ni le délai de traitement sous forte charge.

## Reproduire les vérifications

Lancer les tests depuis la racine du projet avec MongoDB local disponible. La deuxième commande lit la base du projet et les fichiers du dernier export. L’exécuter une fois la collecte arrêtée et les résultats actualisés.

```powershell
python -B -m unittest -v test_projet
python -B verifier.py
```

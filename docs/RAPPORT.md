# MultiMarket | Des commandes aux indicateurs

Réalisé par **Amine AIT ALI**, **Ikram EL-MOUHTARIF** et **Hafsa CHAFFII**

Informatique et Ingénierie de Données, 2e année

Université Sultan Moulay Slimane · École Nationale des Sciences Appliquées de Khouribga

Module Data Warehouse et Big Data Warehouse · Professeur Mostafa SAADI

### Question étudiée

Comment comparer les ventes d’un site web, d’une application et d’une boutique lorsque chaque canal dépose ses propres fichiers JSON ? MultiMarket réunit les commandes dans MongoDB, conserve la trace des fichiers d’origine et applique les mêmes règles de calcul aux trois canaux.

![De la simulation des commandes aux rapports de vente](architecture/multimarket.png)

### Résultat principal

Sur les 1 500 commandes simulées de 2025, 1 364 sont payées. Le web réalise le chiffre d’affaires le plus élevé, soit 615 702,40 dirhams marocains (MAD), alors que la boutique enregistre 41 commandes payées de plus. La composition des paniers explique cet écart dans le jeu simulé.

> Les chiffres décrivent une simulation reproductible. Les prix, les produits et les comportements d’achat ont été définis pour l’exercice.

## 1. Pourquoi conserver une commande entière ?

Un entrepôt de données regroupe l’historique de plusieurs sources pour répondre à des questions communes. Ici, les trois systèmes partagent une unité d’observation, la commande. Une vente possède un identifiant, un client, une date, un canal, un statut et une liste de produits. Une livraison existe uniquement pour les achats web et mobile.

### Deux rythmes de production

| Canal | Programme | Dossier sous data/sources/ | Livraison |
|---|---|---|---|
| Web | site_web.py | site_web/ | Requise |
| Mobile | application_mobile.py | application_mobile/ | Requise |
| Boutique | boutique_physique.py | boutique_physique/ | Absente |

Le lot historique contient 500 commandes par canal réparties sur douze mois. Chaque identifiant sert de graine au générateur pseudo-aléatoire. Avec la même version du simulateur, une commande manquante peut donc être recréée à l’identique. En direct, les trois programmes fonctionnent en parallèle et déposent chacun un nouveau fichier toutes les 2 à 5 secondes après le premier dépôt.

### Du fichier JSON au document MongoDB

JSON est le format texte échangé par les programmes. MongoDB est une base NoSQL orientée documents. Elle stocke les commandes en BSON, un format binaire qui permet de distinguer un nombre décimal d’une date. Le tableau de produits reste imbriqué dans la commande. Le statut et la date sont ainsi conservés une seule fois pour tout le panier.

La commande web MM-2025-WEB-00001, passée le 20 février pour une livraison à Fès, illustre trois niveaux de lecture. Son tableau contient deux lignes de produits.

| Produit | Quantité | Prix unitaire | Sous-total |
|---|---:|---:|---:|
| Clé USB 64 Go | 3 | 85,00 MAD | 255,00 MAD |
| Batterie externe | 1 | 299,00 MAD | 299,00 MAD |
| Ensemble | 4 | — | 554,00 MAD |

> Une commande, deux lignes, quatre unités. Pour calculer le panier moyen, cette vente ajoute 554 MAD au numérateur et une seule commande au dénominateur.

## 2. Comment éviter de compter deux fois ?

Le processus ETL désigne les étapes d’extraction, de transformation et de chargement. Le collecteur parcourt les trois répertoires toutes les deux secondes par défaut. Le simulateur ferme d’abord le fichier temporaire .part, puis le renomme en .json. Le collecteur ne lit ainsi que les fichiers prêts.

![Choix entre insertion, archivage, rejet et nouvel essai](architecture/02-collecte.svg)

### Valider avant d’insérer

Le collecteur vérifie la structure JSON, les clés répétées, le canal du dossier, la livraison et les valeurs des produits. Une quantité doit être entière et positive. Un prix positif comporte au maximum deux décimales. Il est enregistré en Decimal128. Une date sans décalage est interprétée dans le fuseau Africa/Casablanca.

### Reprendre après une interruption

L’index unique sur order_id empêche une seconde insertion. Si l’arrêt intervient après l’écriture dans MongoDB et avant le déplacement du fichier, le collecteur compare le document reçu et celui déjà enregistré. Un contenu identique est archivé. Un contenu différent est isolé avec son motif dans data/rejets/.

> Cette propriété s’appelle l’idempotence. Rejouer le même achat laisse les indicateurs inchangés. L’insertion et le déplacement du fichier restent deux opérations distinctes.

## 3. Quelles ventes entrent dans chaque calcul ?

Une agrégation MongoDB transforme des documents par étapes. Chaque étape transmet son résultat à la suivante. Le choix du niveau de détail, appelé grain, est déterminant. Déplier toutes les lignes de produits avant de compter les commandes donnerait 2 665 lignes pour seulement 1 364 paniers payés.

![Une commande alimente quatre vues avec des règles de sélection différentes](architecture/03-mongodb.svg)

### Lire un pipeline

Pour le chiffre d’affaires, `$match` conserve les ventes payées. Dans `$project`, `$map` multiplie chaque quantité par son prix unitaire et `$sum` additionne les lignes du panier. Le calcul détermine le mois en heure marocaine. `$group` additionne ensuite les paniers par mois et canal, puis `$sort` ordonne les résultats.

Pour le top 10, `$unwind` transforme chaque élément du tableau en ligne. Le regroupement additionne les quantités par identifiant produit. Un second critère de tri sur cet identifiant départage les égalités avant `$limit`.

### Les dénominateurs comptent

Les annulations représentent 136 ÷ 1 500, soit 9,07 %. Pour obtenir le panier moyen de 1 213,71 MAD, on divise 1 655 505,60 MAD par les 1 364 commandes payées. La moyenne simple des trois paniers moyens atteindrait 1 216,27 MAD, car elle accorderait le même poids à chaque canal malgré des volumes de vente différents.

## 4. Pourquoi le web arrive-t-il en tête ?

Le web enregistre 444 commandes payées contre 485 en boutique. Son panier moyen est pourtant supérieur de 270,73 MAD. À l’échelle de l’année, cet écart de valeur par panier compense l’écart de volume.

| Canal | Payées | Annulées | Taux | CA en MAD | Panier en MAD |
|---|---:|---:|---:|---:|---:|
| Web | 444 | 56 | 11,20 % | 615 702,40 | 1 386,72 |
| Mobile | 435 | 65 | 13,00 % | 498 550,40 | 1 146,09 |
| Boutique | 485 | 15 | 3,00 % | 541 252,80 | 1 115,99 |
| Ensemble | 1 364 | 136 | 9,07 % | 1 655 505,60 | 1 213,71 |

### Un seul produit change le classement

Le recomptage des lignes payées montre que le web vend 20 ordinateurs portables à 8 500 MAD, contre 8 en boutique. Les douze unités supplémentaires représentent 102 000 MAD. Si l’on retire ce produit des deux chiffres d’affaires, la boutique passe devant le web de 27 550,40 MAD.

| Périmètre | Web | Boutique | Écart web moins boutique |
|---|---:|---:|---:|
| Toutes les ventes | 615 702,40 | 541 252,80 | +74 449,60 |
| Ordinateurs portables | 170 000,00 | 68 000,00 | +102 000,00 |
| Autres produits | 445 702,40 | 473 252,80 | −27 550,40 |

Pour reproduire cette comparaison, sélectionner les commandes payées, déplier les produits puis conserver la référence P015 (Laptop). Additionner par canal les quantités multipliées par les prix unitaires. Soustraire ces montants aux chiffres d’affaires annuels.

Le classement par quantité donne une autre lecture. Le câble USB-C arrive en tête avec 484 unités. Les dix produits les plus vendus représentent 3 184 des 4 129 unités, soit 77,11 % du volume.

### Le pic de novembre et le creux d’avril

Le chiffre d’affaires passe de 87 780,20 MAD en avril à 170 969,90 MAD en novembre. Les trois canaux contribuent au pic de novembre. Le web atteint en revanche son propre maximum en mai avec 78 906,80 MAD.

> Le simulateur donne davantage de poids aux ordinateurs portables sur le web et fixe des probabilités d’annulation différentes selon le canal. Une seule année simulée ne permet pas d’établir une saisonnalité commerciale.

## 5. Comment les filtres changent-ils les résultats ?

Les vues MongoDB recalculent les résultats à la lecture. Lors d’un export, analyses.py utilise `$facet` pour exécuter plusieurs calculs sur les mêmes documents d’entrée. Les fichiers locaux contiennent les résultats de cette exécution. Ils restent inchangés jusqu’à la prochaine actualisation.

![Les filtres de période et de canal atteignent deux tables de faits dans Power BI](architecture/04-powerbi.svg)

### Deux tables de faits et trois dimensions

Une table de faits conserve des mesures à un grain défini. Activite possède une ligne par mois et canal. Articles détaille les quantités payées par mois, canal et produit. Les dimensions servent à sélectionner des groupes. Canaux et Periodes filtrent les deux tables. Produits filtre uniquement Articles.

Le modèle utilise les 643 lignes de ventes par produit pour recalculer le top 10 après filtrage. Un classement annuel limité aux dix premiers produits aurait écarté les références qui arrivent en tête sur un seul mois.

### Vérifier un segment dans Power BI

Sélectionner web puis 2025-01. DAX, le langage de calcul de Power BI, recalcule les mesures après filtrage. Le relevé donne 41 commandes, dont 36 payées, 103 unités vendues et 61 322,30 MAD encaissés. Le panier moyen atteint donc 1 703,40 MAD.

> Le PBIX embarque les chiffres initiaux. Sur un autre poste, exécuter `python powerbi.py` pour créer une copie du projet PBIP liée aux exports locaux. Ouvrir cette copie et sélectionner Actualiser dans Power BI Desktop.

## 6. Lire la tendance sans inventer de ventes

Le tableau HTML regroupe les deux tables de faits dans un seul fichier consultable hors ligne. Le graphique suit les montants mensuels. Le classement à droite utilise les unités vendues. Le tableau inférieur rapproche les annulations des montants réellement encaissés.

![Tableau de bord interactif de MultiMarket](tableau-de-bord.png)

### Distinguer un zéro d’une absence de données

Une période où toutes les commandes sont annulées affiche un chiffre d’affaires nul et un panier moyen indéfini. Une période sans commande est indiquée par un tiret dans le détail mensuel. La courbe s’interrompt pour éviter de suggérer une évolution entre des observations séparées.

L’année la plus récente s’ouvre par défaut. Pour le lot de référence, sélectionner 2025. Utiliser la touche Tab pour atteindre la courbe, puis les flèches gauche et droite pour lire les montants. Le détail mensuel dépliable présente les mêmes valeurs dans un tableau.

### Périmètre de la démonstration Atlas Charts

Le dossier reporting/Charts contient le modèle et quatre sources agrégées, sans identifiants de clients ni adresses de livraison. Leur import manuel et le rendu des graphiques dans un projet Atlas restent à valider. La démonstration locale utilise le PBIX et le tableau HTML.

## 7. Vérifier, reproduire et situer les limites

### Contrôles réalisés

Les neuf tests d’intégration ont réussi dans des bases temporaires. Ils couvrent les trois flux simultanés, les règles de validation, les clés JSON répétées, la reprise après panne simulée, les doublons et les rejets, les agrégations, l’historique partiel, la restauration depuis les archives du dépôt et l’altération des tables de faits.

| Risque observé | Correction et vérification |
|---|---|
| Un fichier répète une clé JSON | Le collecteur refuse la commande ambiguë, y compris dans une ligne de produit. |
| Une commande manque dans le lot | La reprise recherche les identifiants attendus de 2025, indépendamment des ventes en direct. |
| Un export contient un montant erroné | Le contrôle recalcule les 36 lignes Activite et les 643 lignes Articles à partir des archives. |
| Le graphique masque un mois absent | Les essais dans Chrome couvrent une année incomplète, des annulations, le clavier et la réinitialisation. |

### Reproduire la démonstration

Avec MongoDB local en écoute sur 127.0.0.1 au port 27017, ouvrir PowerShell dans le dossier du projet. Les commandes suivantes installent les dépendances, préparent le lot et contrôlent les résultats.

```powershell
python -m pip install -r requirements.txt
python projet.py initialiser
python verifier.py
python -m unittest -v test_projet
```

Lancer ensuite `python projet.py direct` pour observer les dépôts. Appuyer sur Ctrl+C pour arrêter les simulateurs et terminer la collecte. Les chiffres cumulés incluent désormais les nouvelles commandes. Conserver le filtre 2025 pour retrouver la période historique si les ajouts sont d’une autre année.

### Limites et prolongements

Ce prototype démontre la cohérence des calculs sur un serveur local. Il ne mesure ni le débit maximal ni la haute disponibilité. Un déploiement à plus grande échelle demanderait de tester les retards de collecte, de surveiller les rejets, de dimensionner les agrégations et de définir le traitement des changements de statut après l’achat.

> Références du projet · Énoncé Big Data Warehouse NoSQL, scripts de simulation, de collecte et d’analyse, archives JSON, résultats CSV, modèle Power BI et relevé resultats/controle_dax.json.

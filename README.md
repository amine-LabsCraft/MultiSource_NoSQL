# MultiMarket · Du panier aux indicateurs

Comment comparer les ventes d’un site web, d’une application mobile et d’une boutique quand chaque canal dépose ses propres fichiers ? MultiMarket suit chaque commande depuis le **JSON** jusqu’aux indicateurs de **MongoDB** et de **Power BI**. Le projet utilise des données simulées et fonctionne en local.

[Aperçu Power BI](#apercu-power-bi) · [Tableau de bord web](#apercu-web) · [Interface MongoDB](#interface) · [Génération et streaming](#streaming) · [Rapport du projet](output/pdf/Rapport-MultiMarket-ENSA.pdf) · [Support de présentation](output/pdf/MultiMarket.pdf)

[![Vue complète de MultiMarket. Trois simulateurs déposent des fichiers JSON. Le collecteur enregistre les commandes dans MongoDB. Les ventes portent sur les 1 364 commandes payées et le taux d’annulation sur l’ensemble des 1 500 commandes. Le reporting local est séparé de l’import manuel dans Atlas.](docs/architecture/multimarket.svg)](docs/architecture/multimarket.svg)

**Le projet en une image** · [Agrandir le SVG](docs/architecture/multimarket.svg) · [Télécharger le PNG haute résolution](docs/architecture/multimarket.png) · [Lire la documentation hors ligne](README.html)

[Résultats](#resultats) · [Tableaux de bord](#tableaux-de-bord) · [Démarrage](#demarrage) · [Interface](#interface) · [Streaming](#streaming) · [Simulation](#simulation) · [Collecte](#collecte) · [MongoDB](#mongodb) · [Reporting](#reporting) · [Tests](#tests) · [Dépannage](#depannage) · [Auteur](#auteur)

<a id="resultats"></a>
## Que révèlent les ventes de 2025 ?

**La boutique encaisse le plus de commandes, le web réalise le plus de chiffre d’affaires.** Le panier moyen du web atteint 1 386,72 MAD, soit 270,73 MAD de plus qu’en boutique. Les trois canaux ont reçu 500 commandes chacun. La différence vient donc du taux d’annulation et de la valeur des achats.

| Canal | Payées | Annulées | Taux d’annulation | CA en MAD | Panier en MAD |
|---|---:|---:|---:|---:|---:|
| Web | 444 | 56 | 11,20 % | 615 702,40 | 1 386,72 |
| Mobile | 435 | 65 | 13,00 % | 498 550,40 | 1 146,09 |
| Boutique | 485 | 15 | 3,00 % | 541 252,80 | 1 115,99 |
| **Ensemble** | **1 364** | **136** | **9,07 %** | **1 655 505,60** | **1 213,71** |

Le web vend 20 ordinateurs portables à 8 500 MAD, contre 8 en boutique. Ces douze ventes supplémentaires représentent **102 000 MAD**, plus que l’écart de chiffre d’affaires entre les deux canaux. Sans ce produit, la boutique passerait devant le web de 27 550,40 MAD.

Le câble USB-C arrive en tête avec **484 unités** sur 4 129 vendues. Novembre est le meilleur mois du lot avec **170 969,90 MAD**. Les prix et les probabilités d’achat proviennent du [simulateur](simulation.py). Ces résultats décrivent le scénario de démonstration.

<details>
<summary><b>Pourquoi le panier global vaut-il 1 213,71 MAD ?</b></summary>

Chaque commande payée a le même poids dans la moyenne. On divise le CA total par le nombre total de commandes payées, soit `1 655 505,60 ÷ 1 364 = 1 213,71 MAD` après arrondi. Faire la moyenne des trois paniers donnerait autant de poids au mobile avec 435 ventes qu’à la boutique avec 485 ventes.

</details>

<a id="tableaux-de-bord"></a>
## Les ventes de 2025 dans Power BI et sur le web

Les deux tableaux de bord présentent les mêmes 1 500 commandes, tous canaux confondus. Cliquer sur une capture pour l’agrandir.

<a id="apercu-power-bi"></a>
### Power BI Desktop

Le graphique des annulations montre l’écart entre le mobile (**13 %**) et la boutique (**3 %**). Les filtres **Canal** et **Mois** permettent de comparer les ventes et le classement des produits sur une même période.

[![Tableau de bord Power BI de MultiMarket en 2025 avec les ventes mensuelles, les dix produits les plus vendus, les taux d’annulation et le panier moyen par canal.](docs/tableau-power-bi.png)](docs/tableau-power-bi.png)

[Télécharger le rapport Power BI](reporting/PowerBI/MultiMarket.pbix) · [Configurer le modèle](#powerbi)

<a id="apercu-web"></a>
### Tableau de bord web

Le repère sur **novembre** affiche les montants des trois canaux pour le meilleur mois de l’année. Le classement à droite reste annuel, avec **484 câbles USB-C** vendus.

[![Interface web du tableau de bord avec les filtres de 2025, le détail des ventes de novembre par canal et le classement annuel des produits.](docs/tableau-de-bord.png)](docs/tableau-de-bord.png)

[Télécharger le tableau HTML interactif](Tableau_de_bord.html) · [Voir les trois onglets de l’interface MongoDB](#interface)

<a id="demarrage"></a>
## Démarrer selon son objectif

**Présentation en un clic sous Windows.** Sur un poste déjà configuré, extraire le projet complet et double-cliquer sur [Lancer_MultiMarket.bat](Lancer_MultiMarket.bat). Il vérifie MongoDB, ouvre l’interface locale, le rapport Power BI et le [RunBook interactif](RunBook.html). Les générateurs restent à démarrer depuis l’interface. Le [RunBook imprimable](RunBook.pdf) contient le déroulé de six minutes et le dépannage.

**Pour arrêter la démonstration**, double-cliquer sur [Arreter_MultiMarket.bat](Arreter_MultiMarket.bat), même si l’onglet est fermé. Le serveur arrête les générateurs, effectue un dernier passage de collecte si elle était active et libère le port. MongoDB reste en marche et les commandes sont conservées.

### Commandes PowerShell

Depuis le dossier du projet, choisir la commande voulue. Les scripts [Run.ps1](Run.ps1) et [Stop.ps1](Stop.ps1) fonctionnent aussi avec une interface lancée par le fichier BAT.

| Action | Commande |
|---|---|
| Lancer l’interface, Power BI et le RunBook | `.\Run.ps1` |
| Vérifier les prérequis sans démarrer de service | `.\Run.ps1 -Verifier` |
| Afficher le port et les générateurs actifs | `.\Stop.ps1 -Etat` |
| Arrêter la démonstration | `.\Stop.ps1` |
| Demander aussi la fermeture du rapport MultiMarket dans Power BI | `.\Stop.ps1 -FermerPowerBI` |

Le script recherche l’interface sur les ports locaux 8765 à 8769. Pour cibler une instance précise ou un port personnalisé, utiliser par exemple `.\Stop.ps1 -Port 8766`. Pour un flux lancé indépendamment avec `python projet.py direct`, utiliser **Ctrl+C** dans son terminal.

| Objectif | Marche à suivre |
|---|---|
| Explorer MongoDB, piloter les générateurs et tester des requêtes | Lancer `python projet.py interface` puis ouvrir [l’interface locale](#interface). |
| Voir une commande passer du générateur au collecteur | Télécharger [Flux.html](Flux.html), puis l’ouvrir dans un navigateur. La démo fonctionne hors ligne. |
| Explorer les données sans installation | Télécharger ou extraire [Tableau_de_bord.html](Tableau_de_bord.html), puis ouvrir ce fichier dans un navigateur. |
| Présenter le projet | Ouvrir le [rapport](output/pdf/Rapport-MultiMarket-ENSA.pdf) ou le [support de quatre pages](output/pdf/MultiMarket.pdf). |
| Reproduire le traitement | Démarrer MongoDB, puis exécuter les commandes ci-dessous. |
| Modifier le modèle Power BI | Préparer une [copie locale du projet](#powerbi) avec le chemin de cette machine. |

### Charger le lot historique

Sur le **PC d’origine**, la base contient déjà les 1 500 commandes et leurs fichiers sont archivés. Sur un autre PC, l’initialisation restaure le lot à partir des archives du dépôt.

La démonstration a été testée avec Python 3.12 et MongoDB 8.3.4. Le serveur doit répondre sur `mongodb://127.0.0.1:27017/`. Depuis la racine du projet, dans PowerShell, exécuter les commandes suivantes.

```powershell
python -m pip install -r requirements.txt
python projet.py initialiser
python verifier.py
```

Sur une installation neuve, le contrôle doit retrouver **1 500 commandes, 136 annulations, 4 129 unités et 1 655 505,60 MAD**. L’initialisation réutilise les fichiers historiques conformes de `data/archive/` et vérifie les identifiants attendus pour chacun des trois lots de 2025. Une nouvelle commande en direct ne peut pas masquer une commande historique manquante.

<a id="interface"></a>
## Piloter MultiMarket depuis le navigateur

Après le [chargement initial](#demarrage), lancer la commande suivante depuis le dossier du projet.

```powershell
python projet.py interface
```

Le navigateur ouvre `http://127.0.0.1:8765/` sur ce poste. Si le port est occupé, choisir un autre port avec `python projet.py interface --port 8766`. Le serveur écoute uniquement sur la boucle locale. Ouvrir la page ne démarre aucun générateur.

[Données](#vue-donnees) · [Générateurs](#vue-generateurs) · [Requêtes](#vue-requetes)

Cliquer sur une capture pour l’agrandir. Les trois écrans proviennent d’une session de test sur une copie du lot de 2025.

<a id="vue-donnees"></a>
### Données · Explorer les commandes

L’onglet affiche les **1 500 commandes** du lot initial. Filtrer sur **Web** et rechercher `MM-2025-WEB-00001` pour retrouver le panier de 554 MAD. Un clic sur la ligne ouvre le document MongoDB.

[![Onglet Données avec 1 500 commandes, 1 364 paiements, la répartition du chiffre d’affaires par canal et la liste des commandes.](docs/interface/donnees.png)](docs/interface/donnees.png)

<a id="vue-generateurs"></a>
### Générateurs · Suivre les insertions en direct

Choisir **un fichier par canal**, puis **Tout démarrer**. Sur la capture, les trois générateurs ont terminé et le journal confirme **trois insertions**. Le collecteur reste actif. Chaque source peut aussi fonctionner seule ou en continu.

[![Onglet Générateurs avec les commandes de démarrage du web, du mobile et de la boutique, le trajet des fichiers JSON et le journal des trois insertions.](docs/interface/generateurs.png)](docs/interface/generateurs.png)

<a id="vue-requetes"></a>
### Requêtes · Interroger MongoDB

Sélectionner **Commandes par canal**, puis appuyer sur **Ctrl + Entrée**. Avant toute nouvelle génération, la requête retrouve **500 commandes par canal**. Les résultats sont consultables en tableau ou en JSON et peuvent être téléchargés.

[![Onglet Requêtes avec une agrégation MongoDB par canal et son résultat de 500 commandes pour la boutique, le web et le mobile.](docs/interface/requetes.png)](docs/interface/requetes.png)

**Exemples à exécuter séparément**

```javascript
db.commandes.find({"canal": "web", "statut_commande": "payée"}).limit(5)
db.commandes.countDocuments({"statut_commande": "annulée"})
db.v_top_produits.find({})
db.commandes.aggregate([{"$group": {"_id": "$canal", "nombre": {"$sum": 1}}}])
```

La console accepte aussi `findOne`, un filtre JSON seul ou une liste d’étapes d’agrégation. Elle se limite à la lecture de `commandes` et des quatre vues. Les résultats sont limités à 100 documents, environ 2 Mo de JSON et 4 secondes de calcul côté MongoDB. Aucun JavaScript n’est évalué.

**Le démarrage d’un générateur écrit dans MongoDB.** La collecte des fichiers en attente démarre avec la première source et reste active après **Tout arrêter**. Fermer l’onglet laisse le serveur en marche. Utiliser **Arrêter le serveur local** ou `.\Stop.ps1` puis `python projet.py actualiser` pour mettre à jour les exports. Éviter de lancer en même temps un deuxième collecteur sur les mêmes dossiers.

<a id="streaming"></a>
## Visualiser la génération et le streaming

[![Animation du flux de fichiers. Les trois sources déposent leurs commandes en JSON. Le collecteur les vérifie toutes les deux secondes avant insertion dans MongoDB ou mise à l’écart.](docs/architecture/streaming.svg)](docs/architecture/streaming.svg)

**Pour une démonstration sans installation**, ouvrir [Flux.html](Flux.html) en local. Sur GitHub, utiliser le bouton de téléchargement du fichier. Les trois canaux rejouent huit commandes chacun à partir des archives de 2025. La démo simule les insertions et ne modifie ni les fichiers ni MongoDB.

1. Filtrer le journal sur **Mobile**, puis sélectionner un fichier pour lire le JSON. Les compteurs restent ceux des trois canaux.
2. Suivre son passage de **En attente** à **Insérée**. Une commande annulée reste un document valide. Un rejet signale un problème de données.
3. Utiliser **Pause** pour examiner le panier ou **Rejouer** pour repartir du début. La vitesse peut être multipliée par deux ou quatre.

### Suivre les fichiers réellement générés

Avec MongoDB démarré et les dépendances installées, lancer le mode direct depuis la racine du projet.

```powershell
python projet.py direct --visualiser
```

1. Le navigateur ouvre une page locale. Si nécessaire, recopier l’adresse `http://127.0.0.1:…` affichée dans le terminal. **Figer la vue** suspend seulement l’affichage. Les générateurs et le collecteur continuent.
2. Dans le terminal, appuyer sur **Ctrl+C**. Le programme arrête les trois simulateurs, traite les derniers fichiers et régénère les exports.
3. Recharger le tableau HTML ou utiliser **Accueil > Actualiser** dans Power BI. Le tableau HTML sélectionne l’année la plus récente. Choisir **2025** pour revenir à la période de référence si le flux a été lancé une autre année.

Les compteurs sont propres à la session. Le journal conserve les 60 derniers dépôts et affiche les 4 premiers Ko de chaque fichier. Le [suivi local](suivi.py) observe les dossiers et reçoit le résultat de chaque traitement du collecteur. Il distingue les insertions, les doublons et les rejets. Une panne de connexion laisse les fichiers en attente.

> Le mode direct ajoute des commandes datées du jour à la base. Fermer l’onglet laisse le flux actif. Utiliser **Ctrl+C** dans le terminal pour l’arrêter. La commande `python projet.py direct` reste disponible sans interface.

<a id="simulation"></a>
## 1 · Produire les commandes

<p align="center"><img src="docs/readme/banniere.svg" alt="Animation. Les commandes des canaux Web, Mobile et Boutique rejoignent MongoDB, puis un graphique du chiffre d’affaires de 2025 par canal." width="100%"></p>

Le [programme principal](projet.py) lance les trois sources. On peut aussi démarrer chaque script dans son propre terminal avec un seul collecteur commun.

| Script | Répertoire de dépôt | Champ `livraison` |
|---|---|---|
| [site_web.py](site_web.py) | `data/sources/site_web/` | Adresse et ville obligatoires |
| [application_mobile.py](application_mobile.py) | `data/sources/application_mobile/` | Adresse et ville obligatoires |
| [boutique_physique.py](boutique_physique.py) | `data/sources/boutique_physique/` | Absent pour un achat sur place |

Chaque source crée **un fichier par commande**. En direct, elle attend entre 2 et 5 secondes entre deux dépôts. La commande `python site_web.py --nombre 5` limite le flux web à cinq fichiers. L’option `--historique 2025` génère un lot reproductible de 500 commandes sans attendre entre les dépôts.

[![Détail des flux entre les scripts Python, MongoDB, les fichiers CSV, les tables de faits et Atlas Charts.](docs/architecture/01-architecture.svg)](docs/architecture/01-architecture.svg)

<a id="collecte"></a>
## 2 · Valider, charger et reprendre après incident

Le [collecteur](collecte.py) met en œuvre un traitement **ETL**. Il extrait les fichiers prêts, transforme les champs pour leur donner des types cohérents, puis charge les documents dans MongoDB.

- **Extraction.** Chaque simulateur ferme son fichier `.part` avant de le renommer en `.json`. Le collecteur ne lit que les fichiers terminés.
- **Transformation.** Le collecteur vérifie les clés JSON, le canal, les produits, la livraison et le statut. Il convertit les dates en dates BSON et les prix en `Decimal128` pour préserver les centimes. Une date sans fuseau désigne l’heure de Casablanca.
- **Chargement.** L’index unique sur `order_id` protège la collection des doubles insertions. Les fichiers traités restent disponibles dans `data/archive/` pour les contrôles.

[![Un doublon identique est archivé. Un contenu différent sous le même identifiant ou un JSON invalide est isolé. Après une panne, la collecte reprend depuis la source.](docs/architecture/02-collecte.svg)](docs/architecture/02-collecte.svg)

**Que se passe-t-il après une coupure ?** Si le processus s’arrête après l’insertion mais avant l’archivage, il retrouve le même fichier au redémarrage. Le collecteur compare le contenu normalisé au document existant. Un fichier identique peut être rejoué sans modifier les totaux. C’est le principe de l’**idempotence**.

Pour lancer la collecte seule, utiliser `python collecte.py`. Le contrôle des dossiers a lieu toutes les 2 secondes par défaut. `--intervalle 5` règle la cadence à 5 secondes, avec un maximum de 10 secondes. `--une-fois` traite les fichiers en attente puis quitte.

<a id="mongodb"></a>
## 3 · Passer du document aux indicateurs

Dans MongoDB, une commande est un **document** qui regroupe les informations du client, du canal et de la vente. Son tableau `produits` contient une ligne par référence. Ce choix garde les articles et leur prix de vente dans le même document.

[![La commande web MM-2025-WEB-00001 contient trois clés USB et une batterie pour 554 MAD. Elle alimente les quatre vues avec des unités de comptage différentes.](docs/architecture/03-mongodb.svg)](docs/architecture/03-mongodb.svg)

La commande `MM-2025-WEB-00001` rapporte **554 MAD** au web en février, soit `3 × 85 + 1 × 299`. Elle compte pour **une commande** dans le calcul du panier, **deux références** et **quatre unités** dans l’analyse produit. Déplier toutes les lignes avant de calculer le panier compterait cette commande deux fois.

| Vue et pipeline | Population | Calcul |
|---|---|---|
| [v_ca_mensuel](pipelines/ca_mensuel.json) | Commandes payées | Additionner quantité × prix unitaire par commande, puis regrouper par mois local et canal. |
| [v_top_produits](pipelines/top_produits.json) | Articles payés | Déplier `produits` avec `$unwind`, additionner les unités par référence et retenir les dix premières. |
| [v_annulations](pipelines/annulations.json) | Toutes les commandes | Diviser les annulations par le nombre total de commandes du canal, puis multiplier par 100. |
| [v_panier_moyen](pipelines/panier_moyen.json) | Commandes payées | Calculer la moyenne des montants par commande pour chaque canal. |

<details>
<summary><b>Reproduire le contrôle de janvier dans MongoDB Compass</b></summary>

Dans **multi_market > commandes > Aggregations**, passer en mode texte et coller le pipeline suivant. Il utilise la même définition du mois que les rapports.

```json
[
  {"$match": {"canal": "web", "statut_commande": "payée"}},
  {"$project": {
    "mois": {"$dateToString": {"date": "$date_commande", "format": "%Y-%m", "timezone": "Africa/Casablanca"}},
    "unites": {"$sum": "$produits.quantite"},
    "montant": {"$sum": {"$map": {
      "input": "$produits", "as": "p",
      "in": {"$multiply": ["$$p.quantite", "$$p.prix_unitaire"]}
    }}}
  }},
  {"$match": {"mois": "2025-01"}},
  {"$group": {
    "_id": "$mois", "payees": {"$sum": 1},
    "unites": {"$sum": "$unites"}, "ca_mad": {"$sum": "$montant"}
  }}
]
```

Le résultat doit correspondre au [contrôle Power BI](#defi).

</details>

Les **vues MongoDB** se recalculent à la lecture. Pour obtenir des instantanés, [analyses.py](analyses.py) utilise `$facet` pour calculer les quatre rapports et les deux tables de faits à partir du même flux de documents. À flux arrêté, `python projet.py actualiser` traite les fichiers en attente puis régénère les [résultats](resultats/), le tableau HTML et les sources Charts.

<a id="reporting"></a>
## 4 · Explorer les résultats

### Tableau hors ligne

Le [tableau HTML](Tableau_de_bord.html) s’ouvre sans serveur web. Filtrer l’année, le mois et le canal, puis sélectionner le graphique et utiliser **←** et **→** pour parcourir les valeurs. Le **Détail mensuel en MAD** les affiche aussi sous forme de tableau. Une interruption de courbe signale un mois sans commande. Un mois avec uniquement des annulations affiche un chiffre d’affaires de zéro.

### MongoDB Atlas Charts

Le [modèle Charts](reporting/Charts/MultiMarket.charts) et les quatre fichiers JSON agrégés sont prêts pour un essai d’import. Le [guide Atlas](reporting/Charts/README.md) décrit les collections et les axes de chaque graphique. Les données restent locales. L’import dans Atlas n’a pas été validé.

<a id="powerbi"></a>
### Power BI Desktop

Pour consulter les résultats enregistrés, ouvrir [MultiMarket.pbix](reporting/PowerBI/MultiMarket.pbix). Pour travailler sur une **copie modifiable du projet** après un changement de PC ou de dossier, exécuter la commande suivante depuis la racine.

```powershell
python powerbi.py
```

Ouvrir `output/PowerBI-local/MultiMarket.pbip` puis cliquer sur **Actualiser**. Le [script](powerbi.py) ajuste le paramètre `Fichier` vers le [modèle JSON](resultats/modele.json) de cette installation et exclut les caches. Il conserve le [projet d’origine](reporting/PowerBI/MultiMarket.pbip). Pour créer une autre copie, utiliser `python powerbi.py --sortie output/PowerBI-local-2`.

Dans un PBIX déjà ouvert sur un autre PC, changer le paramètre **Fichier** via **Accueil > Transformer les données > Modifier les paramètres**, indiquer le chemin absolu de `resultats/modele.json` puis actualiser.

[![Le filtre du mois et celui du canal s’appliquent aux deux tables de faits. Le filtre produit concerne uniquement les unités vendues de la table Articles.](docs/architecture/04-powerbi.svg)](docs/architecture/04-powerbi.svg)

Le **grain** décrit ce que représente une ligne. Les deux tables ont des grains différents, ce qui évite de répéter le montant d’une commande pour chaque produit.

| Table de faits | Une ligne par | Lot de 2025 | Mesures |
|---|---|---:|---|
| `Activite` | Mois et canal | 36 lignes | Ventes, chiffre d’affaires, annulations et panier moyen |
| `Articles` | Mois, canal et produit vendu | 643 lignes | Unités vendues et classement des 20 produits |

Les [cinq relations](reporting/PowerBI/MultiMarket.SemanticModel/definition/relationships.tmdl) propagent les filtres des dimensions vers les faits. Le canal et le mois filtrent les deux tables. La dimension produit filtre uniquement les articles. Les [mesures DAX](reporting/PowerBI/MultiMarket.SemanticModel/definition/tables/Activite.tmdl) recalculent les ratios après filtrage.

<a id="defi"></a>
### Retrouver les mêmes chiffres dans les trois outils

Choisir le canal **web** et janvier 2025 dans le tableau HTML et dans Power BI. Comparer le résultat à la requête MongoDB de la partie 3.

<details>
<summary><b>Voir le résultat attendu</b></summary>

Sur 41 commandes reçues, **36 sont payées** et 5 sont annulées. Les clients ont acheté **103 unités**, pour **61 322,30 MAD**. Le [relevé DAX](resultats/controle_dax.json) contient aussi les totaux annuels, le top 10 et un exemple sans données.

</details>

<a id="tests"></a>
## Vérifier la qualité des données

```powershell
python -m unittest -v test_projet
python verifier.py
```

Les [douze tests d’intégration](test_projet.py) créent leurs propres bases temporaires. Ils couvrent la console de lecture, le pilotage des générateurs, le suivi visuel des dépôts, le flux parallèle, la reprise partielle, les erreurs JSON, les doublons, les conflits, une panne simulée de connexion, la frontière entre deux mois et l’altération des tables de faits.

Le [contrôle indépendant](verifier.py) relit les archives en local, recalcule les chiffres et les compare aux identifiants de la base, aux quatre vues, aux pipelines, aux exports Charts et aux deux tables de faits. L’exécuter après actualisation, à flux arrêté.

**Pour approfondir** · [Revue critique et corrections](docs/REVUE.md) · [Rapport détaillé en Markdown](docs/RAPPORT.md)

<details>
<summary><b>Comment mettre à jour cette documentation ?</b></summary>

Modifier `README.md`, les [schémas](docs/architecture/), les [captures de l’interface](docs/interface/) ou le [modèle de la vue du flux](reporting/flux.html). Ces commandes reconstruisent `README.html` et `Flux.html`. Le guide HTML incorpore les SVG et les captures PNG pour la consultation hors ligne. Cette dépendance est réservée à la documentation.

```powershell
python -m pip install markdown-it-py
python outils/documentation.py
```

</details>

<a id="depannage"></a>
## Dépannage

| Symptôme | Vérification |
|---|---|
| MongoDB ne répond pas | Vérifier le service MongoDB et le port 27017. Les paramètres sont dans [commun.py](commun.py). |
| Une commande manque | Examiner `data/sources/`, puis le fichier de motif `.txt` dans `data/rejets/`. Corriger le JSON avant de le redéposer dans le dossier du bon canal. |
| Les chiffres restent anciens | Arrêter le flux, lancer `python projet.py actualiser`, puis actualiser le PBIX ou recharger le HTML. |
| Les totaux diffèrent du lot de référence | Vérifier les filtres et la présence de nouvelles commandes. Le mode direct conserve l’historique et ajoute ses propres ventes. |
| Power BI ne trouve pas le JSON | [Préparer une copie locale](#powerbi) ou corriger le paramètre `Fichier` du PBIX. |

<a id="auteur"></a>
## Une dernière requête

Les commandes ont toutes leur `order_id`. Il restait à signer le projet.

<p align="center"><img src="docs/readme/signature.svg" alt="Terminal animé. La requête db.auteurs.findOne renvoie Amine Ait Ali, son compte GitHub, son portfolio et la licence MIT." width="100%"></p>

<p align="center">
<a href="https://github.com/amine-LabsCraft"><img src="docs/readme/bouton-github.svg" alt="Voir le GitHub d’Amine Ait Ali" height="48"></a>
<a href="https://amine-aitali-5752.netlify.app"><img src="docs/readme/bouton-portfolio.svg" alt="Voir le portfolio d’Amine Ait Ali" height="48"></a>
<a href="LICENSE"><img src="docs/readme/bouton-licence.svg" alt="Lire la licence MIT du projet" height="48"></a>
</p>

Projet réalisé par **Amine Ait Ali**, en études de data engineering, et publié sous [licence MIT](LICENSE). Vous pouvez l’utiliser, le modifier et le partager en conservant la notice de copyright.

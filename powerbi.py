"""Préparer une copie du projet Power BI qui lit les exports de ce dossier."""
import argparse
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

RACINE = Path(__file__).resolve().parent
PROJET = Path("reporting/PowerBI")
PARAMETRES = Path("MultiMarket.SemanticModel/definition/expressions.tmdl")


def preparer(destination, racine=RACINE):
    source = racine / PROJET
    modele = (racine / "resultats/modele.json").resolve()
    donnees = json.loads(modele.read_text(encoding="utf-8"))
    if not all(isinstance(donnees.get(cle), list) for cle in ("activite", "articles")):
        raise ValueError("Tables de faits absentes. Exécuter python projet.py actualiser.")
    destination = Path(destination).resolve()
    if destination.is_relative_to(source.resolve()):
        raise ValueError("Choisir une destination hors du projet Power BI d’origine.")
    if destination.exists():
        raise FileExistsError("Ce dossier existe déjà. Ouvrir sa copie ou choisir un autre nom avec --sortie.")

    # En langage M, une séquence #( peut commencer une séquence d'échappement.
    chemin = str(modele).replace('#(', '#(#)(').replace('"', '""')
    expressions = (source / PARAMETRES).read_text(encoding="utf-8-sig")
    contenu, n = re.subn(
        r'(?m)^(expression Fichier\s*=\s*)"(?:[^"\n]|"")*"',
        lambda m: m[1] + '"' + chemin + '"', expressions)
    if n != 1:
        raise ValueError("Le modèle doit définir un seul paramètre Fichier.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        copie = Path(tmp) / "projet"
        shutil.copytree(source, copie, ignore=shutil.ignore_patterns(".pbi", "*.pbix"))
        (copie / PARAMETRES).write_text(contenu, encoding="utf-8")
        copie.rename(destination)
    return destination / "MultiMarket.pbip"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sortie", type=Path, default=RACINE / "output/PowerBI-local",
                   help="Nouveau dossier de destination (par défaut output/PowerBI-local)")
    try:
        chemin = preparer(p.parse_args().sortie)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    print(f"Ouvrir {chemin} dans Power BI Desktop et cliquer sur Actualiser.")

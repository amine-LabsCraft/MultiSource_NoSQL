"""Préparer la démonstration Windows sans lancer les générateurs ni réinitialiser les données."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import build_opener, ProxyHandler, Request

RACINE = Path(__file__).resolve().parent
RAPPORT = RACINE / "reporting" / "PowerBI" / "MultiMarket.pbix"
GUIDE = RACINE / "RunBook.html"
PORTS = range(8765, 8770)
HTTP = build_opener(ProxyHandler({}))


def adresse(port):
    return f"http://127.0.0.1:{port}"


def etat_interface(port):
    """Reconnaître MultiMarket avant de réutiliser le port, sans envoyer de commande."""
    url = adresse(port)
    try:
        with HTTP.open(url + "/", timeout=1) as reponse:
            if reponse.url != url + "/" or "MultiMarket · MongoDB" not in reponse.read(2048).decode():
                return None
        req = Request(url + "/api/etat", data=b"{}", headers={
            "Content-Type": "application/json", "Origin": url, "X-MultiMarket": "1"})
        with HTTP.open(req, timeout=2) as reponse:
            etat = json.load(reponse)
        if isinstance(etat, dict) and isinstance(etat.get("actifs"), list) and "collecte" in etat:
            return etat
    except (OSError, ValueError, URLError):
        pass
    return None


def choisir_port():
    libre = None
    for port in PORTS:
        with socket.socket() as sonde:
            sonde.settimeout(.3)
            if sonde.connect_ex(("127.0.0.1", port)) != 0:
                if libre is None:
                    libre = port
                continue
        etat = etat_interface(port)
        if etat is not None:
            return port, etat
    if libre is None:
        raise RuntimeError("Les ports 8765 à 8769 sont occupés. Consultez le RunBook.")
    return libre, None


def assurer_mongo(verification):
    from pymongo.errors import PyMongoError
    from commun import BASE, connexion

    with connexion() as client:
        try:
            client.admin.command("ping")
        except PyMongoError:
            if verification:
                raise RuntimeError("MongoDB ne répond pas sur le port 27017.")
            print("Démarrage du service Windows MongoDB…", flush=True)
            sc = str(Path(os.environ["SystemRoot"]) / "System32" / "sc.exe")
            code = subprocess.run([sc, "start", "MongoDB"], capture_output=True).returncode
            if code == 5:
                # Élever seulement la commande de démarrage du service.
                resultat = ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", sc, "start MongoDB", None, 0)
                if resultat <= 32:
                    raise RuntimeError("Démarrage de MongoDB non autorisé. Utilisez le mode hors ligne.")
            elif code not in (0, 1056):
                raise RuntimeError(f"Service MongoDB indisponible (code Windows {code}).")
            for _ in range(5):
                try:
                    client.admin.command("ping")
                    break
                except PyMongoError:
                    time.sleep(.5)
            else:
                raise RuntimeError("MongoDB ne répond pas après la tentative de démarrage.")
        db = client[BASE]
        n = db.commandes.count_documents({}, maxTimeMS=5000)
        print(f"MongoDB connecté · {n} commandes dans {BASE}.commandes")
        if not n:
            print("Base vide. Pour charger les archives, suivez le RunBook.")
        return n


def lancer_serveur(port):
    dossier = RACINE / ".travail"
    dossier.mkdir(exist_ok=True)
    journal = dossier / "lancement.log"
    with journal.open("ab") as sortie:
        processus = subprocess.Popen(
            [sys.executable, "-B", "-u", "projet.py", "interface", "--port", str(port),
             "--sans-navigateur"], cwd=RACINE, stdin=subprocess.DEVNULL, stdout=sortie,
            stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(80):
        if processus.poll() is not None:
            break
        time.sleep(.25)
        with socket.socket() as sonde:
            sonde.settimeout(.3)
            if sonde.connect_ex(("127.0.0.1", port)) == 0 and etat_interface(port) is not None:
                return
    raise RuntimeError("Interface inaccessible. Consultez .travail/lancement.log.")


def power_bi():
    """Vérifier l'association du PBIX, y compris pour la version Microsoft Store."""
    if not RAPPORT.is_file():
        raise RuntimeError("Fichier MultiMarket.pbix introuvable.")
    nom = ctypes.create_unicode_buffer(1024)
    taille = ctypes.c_ulong(len(nom))
    for champ in (4, 21, 2):
        taille.value = len(nom)
        code = ctypes.windll.shlwapi.AssocQueryStringW(0, champ, ".pbix", "open", nom, ctypes.byref(taille))
        if code == 0 and "powerbi" in nom.value.lower().replace(" ", ""):
            return
    raise RuntimeError("Associez les fichiers .pbix à Power BI Desktop dans Windows.")


def rapport_ouvert():
    commande = ("$p = Get-Process -Name PBIDesktop -ErrorAction SilentlyContinue | "
                "Where-Object { $_.MainWindowTitle -match '^MultiMarket(?:\\.pbix)?(?:\\s+-|$)' }; "
                "if ($p) { exit 0 } else { exit 1 }")
    try:
        return subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", commande],
                              capture_output=True, timeout=6, creationflags=subprocess.CREATE_NO_WINDOW).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verifier", action="store_true", help="diagnostic sans démarrage ni ouverture")
    verification = parser.parse_args().verifier
    erreurs = []

    def signaler(message):
        erreurs.append(str(message))
        print("Attention ·", message)

    def ouvrir(fichier, secours=None):
        try:
            os.startfile(str(fichier))
        except OSError as erreur:
            signaler(erreur)
            if secours:
                ouvrir(secours)

    print("MultiMarket · Préparation de la démonstration", flush=True)
    port = None
    try:
        from pymongo.errors import PyMongoError
        try:
            if not assurer_mongo(verification):
                signaler("Aucune commande disponible pour la démonstration.")
        except PyMongoError as erreur:
            raise RuntimeError("Lecture de MongoDB impossible. Vérifiez le service local.") from erreur
        cible, etat = choisir_port()
        if etat is not None:
            print("Interface déjà ouverte.", flush=True)
            if etat["actifs"]:
                signaler("Générateurs déjà en marche : " + ", ".join(etat["actifs"]))
        elif not verification:
            lancer_serveur(cible)
        port = cible
        print("Interface ·", adresse(port), flush=True)
    except (ImportError, KeyError) as erreur:
        signaler(f"Dépendances Python manquantes ({erreur}). Consultez le RunBook.")
    except (OSError, RuntimeError) as erreur:
        signaler(erreur)

    try:
        power_bi()
        print("Power BI Desktop · MultiMarket.pbix", flush=True)
        if not verification and not rapport_ouvert():
            ouvrir(RAPPORT, RACINE / "Tableau_de_bord.html")
    except (OSError, RuntimeError) as erreur:
        signaler(erreur)
        if not verification:
            ouvrir(RACINE / "Tableau_de_bord.html")

    if not GUIDE.is_file():
        signaler("RunBook.html introuvable.")
    elif not verification:
        if port == PORTS.start:
            ouvrir(GUIDE)
        else:
            ouvrir(GUIDE.as_uri() + "#" + (str(port) if port else "hors-ligne"), GUIDE)
    if not verification:
        ouvrir(adresse(port) + "/" if port else RACINE / "Flux.html")
    if verification:
        print("Diagnostic terminé.")
    elif port:
        print("Le serveur reste actif après fermeture de cette fenêtre.")
    else:
        print("Démonstration hors ligne. Voir la rubrique dépannage du RunBook.")
    return int(bool(erreurs))


if __name__ == "__main__":
    sys.exit(main())

"""Observation locale du flux et accès optionnel à l’interface de pilotage."""
import json
from collections import Counter, deque
from contextlib import contextmanager
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, Thread

from bson import json_util
from pymongo.errors import ExecutionTimeout, OperationFailure, PyMongoError

from commun import CANAUX, DATA, RACINE, ZONE


class Suivi:
    def __init__(self):
        self.verrou = Lock()
        self.attente = {}
        self.journal = deque(maxlen=60)
        self.canaux = Counter()
        self.bilan = Counter()
        self.incident = ""

    def depot(self, fichier, canal):
        # Le balayage visuel et le collecteur peuvent voir le même dépôt.
        with self.verrou:
            if fichier in self.attente:
                return
            try:
                with fichier.open("rb") as source:
                    extrait = source.read(4097)
            except OSError:
                return
            texte = extrait[:4096].decode("utf-8-sig", errors="replace")
            self.canaux[canal] += 1
            ligne = dict(id=sum(self.canaux.values()), canal=canal, nom=fichier.name,
                         heure=datetime.now(ZONE).strftime("%H:%M:%S"), etat="en attente",
                         texte=texte + ("…" if len(extrait) > 4096 else ""))
            self.attente[fichier] = ligne
            self.journal.appendleft(ligne)

    def resultat(self, fichier, etat):
        with self.verrou:
            if etat != "en attente":
                ligne = self.attente.pop(fichier, None)
                if ligne:
                    ligne["etat"] = etat
                    self.bilan[etat] += 1

    def instantane(self):
        with self.verrou:
            return json.dumps(dict(canaux=self.canaux, bilan=self.bilan, incident=self.incident,
                                   lignes=list(self.journal)), ensure_ascii=True).encode()


@contextmanager
def visualiser(data=DATA, *, application=None, port=0):
    suivi = Suivi()
    page = (RACINE / "Flux.html").read_bytes().replace(b'data-mode="demo"', b'data-mode="direct"', 1)
    accueil = page
    if application is not None:
        application.suivi = suivi
        accueil = (RACINE / "reporting/interface.html").read_bytes()

    class Serveur(ThreadingHTTPServer):
        def service_actions(self):
            # Voir aussi les fichiers produits entre deux passages du collecteur.
            for canal, source in CANAUX.items():
                try:
                    for fichier in (data / "sources" / source).glob("*.json"):
                        if fichier.is_file():
                            suivi.depot(fichier, canal)
                except OSError:
                    continue

    class Page(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.headers.get("Host") != self.server.adresse:
                self.send_error(403)
                return
            if self.path == "/":
                contenu, mime = accueil, "text/html"
            elif self.path == "/interface.js" and application is not None:
                contenu, mime = (RACINE / "reporting/interface.js").read_bytes(), "text/javascript"
            elif self.path == "/flux" and application is not None:
                contenu, mime = page, "text/html"
            elif self.path == "/flux.json":
                contenu, mime = suivi.instantane(), "application/json"
            elif self.path == "/favicon.ico":
                self.repondre(b"", "image/x-icon", 204)
                return
            else:
                self.send_error(404)
                return
            self.repondre(contenu, mime)

        def do_POST(self):
            if application is None or self.headers.get("Host") != self.server.adresse or (
                    self.headers.get("Origin") != "http://" + self.server.adresse or
                    self.headers.get("X-MultiMarket") != "1" or
                    self.headers.get_content_type() != "application/json"):
                self.send_error(403)
                return
            try:
                taille = int(self.headers.get("Content-Length", -1))
                if not 0 < taille <= 32768:
                    raise ValueError("Requête limitée à 32 Ko.")
                options = json.loads(self.rfile.read(taille))
                if not isinstance(options, dict):
                    raise ValueError("Objet JSON attendu.")
                resultat = application.api(self.path, options)
                self.repondre(json_util.dumps(resultat).encode(), "application/json")
                return
            except ExecutionTimeout:
                message = "Délai dépassé. Réduisez le périmètre de la requête."
            except OperationFailure as exc:
                message = (exc.details or {}).get("errmsg", "Opération MongoDB refusée.")[:400]
            except PyMongoError:
                message = "MongoDB ne répond pas. Vérifiez le service local sur le port 27017."
            except (ValueError, TypeError, RecursionError, OverflowError) as exc:
                message = str(exc)[:400]
            self.repondre(json.dumps({"erreur": message}).encode(), "application/json", 400)

        def repondre(self, contenu, mime, statut=200):
            self.send_response(statut)
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'")
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(contenu)))
            self.end_headers()
            self.wfile.write(contenu)

    with Serveur(("127.0.0.1", port), Page) as serveur:
        serveur.adresse = "127.0.0.1:" + str(serveur.server_port)
        suivi.url = "http://" + serveur.adresse + "/"
        thread = Thread(target=serveur.serve_forever, args=(0.35,), daemon=True)
        thread.start()
        try:
            yield suivi
        finally:
            serveur.shutdown()
            thread.join()

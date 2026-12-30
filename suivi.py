"""Observation locale du flux de fichiers, sans écriture depuis le navigateur."""
import json
from collections import Counter, deque
from contextlib import contextmanager
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, Thread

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
def visualiser(data=DATA):
    suivi = Suivi()
    page = (RACINE / "Flux.html").read_bytes().replace(b'data-mode="demo"', b'data-mode="direct"', 1)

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
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.headers.get("Host") != self.server.adresse:
                self.send_error(403)
                return
            if self.path == "/":
                contenu, mime = page, "text/html"
            elif self.path == "/flux.json":
                contenu, mime = suivi.instantane(), "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(contenu)))
            self.end_headers()
            self.wfile.write(contenu)

    with Serveur(("127.0.0.1", 0), Page) as serveur:
        serveur.adresse = "127.0.0.1:" + str(serveur.server_port)
        suivi.url = "http://" + serveur.adresse + "/"
        thread = Thread(target=serveur.serve_forever, args=(0.35,), daemon=True)
        thread.start()
        try:
            yield suivi
        finally:
            serveur.shutdown()
            thread.join()

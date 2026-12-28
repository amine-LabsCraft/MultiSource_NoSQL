"""Paramètres communs à l'entrepôt local MultiMarket."""
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent
DATA = RACINE / "data"
CANAUX = {"web": "site_web", "mobile": "application_mobile", "boutique": "boutique_physique"}
ZONE = ZoneInfo("Africa/Casablanca")
URI = "mongodb://127.0.0.1:27017/"
BASE = "multi_market"


def connexion():
    from pymongo import MongoClient
    return MongoClient(URI, appname="MultiMarket", serverSelectionTimeoutMS=3500,
                       tz_aware=True, tzinfo=ZONE)

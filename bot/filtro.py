"""Temas que El Portal no cubre."""
import re
FUERTE = re.compile(r"\b(muert[eoa]s?|muere[n]?|mur(ió|ieron)|falle\w+|asesin\w+|homicid\w+|ejecutad\w+|cad[áa]ver\w*|"
    r"balaz\w+|balea\w+|bala[s]?|secuestr\w+|violaci[óo]n|feminicid\w+|suicid\w+|ahogad\w+|accidente\w*|choque|"
    r"volcadura|detenid\w+|robo|asalto\w*|violencia|arma[sd]?\w*)\b", re.I)

def es_fuerte(texto):
    return bool(FUERTE.search(texto))

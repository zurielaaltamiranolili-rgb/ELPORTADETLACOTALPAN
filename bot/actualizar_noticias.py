#!/usr/bin/env python3
"""Bot de noticias de El Portal de Tlacotalpan: busca noticias de la región (Bing News RSS),
las combina con las anteriores y escribe noticias.json. Solo guarda título, resumen corto,
imagen y enlace a la fuente original."""
import json, re, html, os, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
from filtro import es_fuerte

# El orden es la prioridad: primero Tlacotalpan y después la región.
REGION = ["Cosamaloapan", "Alvarado", "Lerdo de Tejada", "Saltabarranca", "Santiago Tuxtla", "San Andrés Tuxtla",
          "Ángel R. Cabada", "Amatitlán", "Ixmatlahuacan", "Acula", "Tlalixcoyan", "José Azueta", "Isla Veracruz",
          "Chacaltianguis", "Tuxtilla", "Otatitlán", "Carlos A. Carrillo", "Tres Valles", "Tierra Blanca Veracruz",
          "Tuxtepec", "Cuenca del Papaloapan", "Sotavento Veracruz"]
CONSULTAS = ["Tlacotalpan", "Tlacotalpan ayuntamiento", "Tlacotalpan son jarocho"]
_ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "localidades.txt")
def consultas():
  extra = []
  if os.path.exists(_ruta):  # una localidad por línea
    # 20 localidades por turno de 3 horas, para no saturar el buscador
    _loc = [l.strip() for l in open(_ruta, encoding="utf-8") if l.strip() and not l.startswith("#")]
    _turno = int(datetime.now().timestamp() // 10800) * 20
    extra = [f"{_loc[(_turno + i) % len(_loc)]} Tlacotalpan" for i in range(min(20, len(_loc)))]
  return CONSULTAS + extra + REGION
MAX = 40
SALIDA = os.path.join(os.path.dirname(__file__), "..", "noticias.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; ElPortalBot/1.0)"}
CATS = [("Cultura", r"fiesta|candelaria|son jarocho|música|cultura|museo|festival|tradici"),
        ("Deportes", r"futbol|fútbol|béisbol|beisbol|torneo|deport"),
        ("Seguridad", r"policía|seguridad|protección civil"),
        ("Comunidad", r"vecinos|comunidad|escuela|salud|obra|ayuntamiento|alcald")]

def get(url, limite=400000):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return r.read(limite)

def url_real(link):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
    return q.get("url", [link])[0]

def categoria(texto):
    for nombre, patron in CATS:
        if re.search(patron, texto.lower()):
            return nombre
    return "Región"

def parsear(xml):
    out = []
    for it in ET.fromstring(xml).iter("item"):
        d = {"titulo": "", "resumen": "", "fuente": "", "imagen": "", "link": "", "fecha": ""}
        for ch in it:
            t = ch.tag.split("}")[-1].lower()
            v = (ch.text or "").strip()
            if t == "title": d["titulo"] = html.unescape(v)
            elif t == "link": d["link"] = v
            elif t == "description": d["resumen"] = html.unescape(re.sub("<[^>]+>", "", v))[:220]
            elif t == "pubdate":
                try: d["fecha"] = parsedate_to_datetime(v).astimezone(timezone.utc).isoformat()
                except Exception: pass
            elif t == "source": d["fuente"] = v
            elif t == "image": d["imagen"] = v
        if d["titulo"] and d["link"]:
            u = url_real(d["link"])
            if d["imagen"].startswith("//"): d["imagen"] = "https:" + d["imagen"]
            out.append({"titulo": d["titulo"], "resumen": d["resumen"], "fuente": d["fuente"] or urllib.parse.urlparse(u).netloc,
                        "fecha": d["fecha"], "categoria": categoria(d["titulo"] + " " + d["resumen"]), "url": u, "imagen": d["imagen"]})
    return out

def noticias_de(q):
    """Bing primero; si no responde con un RSS válido o viene vacío, Google Noticias."""
    t = urllib.parse.quote(q)
    for url in ("https://www.bing.com/news/search?format=rss&mkt=es-MX&q=" + t,
                "https://news.google.com/rss/search?hl=es-419&gl=MX&ceid=MX:es-419&q=" + t + "%20when:3d"):
        try:
            lista = parsear(get(url, 2000000))
            if "Tlacotalpan" in q:  # hay localidades con nombres comunes: exige la mención
                lista = [n for n in lista if "tlacotalpan" in (n["titulo"] + " " + n["resumen"]).lower()]
            if lista: return lista
        except Exception as e:
            print("Sin lectura de", urllib.parse.urlparse(url).netloc, "para", q, "-", type(e).__name__)
    return []

def og_imagen(url):
    try:
        h = get(url, 250000).decode("utf-8", "ignore")
        m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', h) or \
            re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image', h)
        return html.unescape(m.group(1)) if m else ""
    except Exception:
        return ""

def main():
    try: previas = json.load(open(SALIDA, encoding="utf-8")).get("noticias", [])
    except Exception: previas = []
    todas = [n for n in previas if n["url"] != "#"]
    for q in consultas():
        todas += noticias_de(q)
    vistos, unicas = set(), []
    for n in sorted(todas, key=lambda x: x["fecha"], reverse=True):
        clave = re.sub(r"\W+", "", n["titulo"].lower())[:60]
        if n["url"] in vistos or clave in vistos: continue
        vistos |= {n["url"], clave}; unicas.append(n)
    unicas = [n for n in unicas if not es_fuerte(n["titulo"] + " " + n["resumen"])][:MAX]
    for n in [x for x in unicas if not x["imagen"]][:15]:
        n["imagen"] = og_imagen(n["url"])
    if not unicas: print("Sin resultados; no se modifica el archivo."); return
    json.dump({"actualizado": datetime.now(timezone.utc).isoformat(), "noticias": unicas},
              open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(unicas), "noticias guardadas")

if __name__ == "__main__":
    main()

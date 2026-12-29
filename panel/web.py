"""Sitio público de El Portal (diseño editorial) y su subida a GitHub."""
import base64, hashlib, io, json, os, sys, textwrap
from datetime import datetime
from html import escape as e
import requests
from PIL import Image, ImageDraw

CSS = """:root{--o:#47563A;--s:#6B7A57;--i:#F3E9D6;--f:#1F2A1C;--p:#FBF8F0;--l:#D8D3C3}*{box-sizing:border-box}
body{margin:0;background:var(--p);color:var(--f);font:16px 'DM Sans',sans-serif}a{color:inherit;text-decoration:none}img{display:block;width:100%;object-fit:cover}
h1,h2,h3,.m{font-family:Newsreader,Georgia,serif;font-weight:600;letter-spacing:-.02em;line-height:1.05}.w{max-width:1200px;margin:auto;padding:0 20px}
.top,footer{background:var(--f);color:var(--i)}.top{font-size:14px;padding:10px 0}header{text-align:center;padding:22px 0 0}header .m{font-size:clamp(2.6rem,8vw,4.6rem)}
header small,.e{display:block;text-transform:uppercase;letter-spacing:.17em;font-size:12px;font-weight:700;color:var(--o)}
nav{border-block:1px solid var(--l);margin-top:18px;display:flex;justify-content:center;gap:28px}nav a{padding:14px 0;font-weight:600;font-size:14px}
.h{display:grid;grid-template-columns:2.6fr 1fr;gap:28px;margin-top:26px}.lead img{max-height:620px;object-fit:contain;background:#F3E9D6}.an img{margin-top:24px;max-height:220px;object-fit:contain}td img{display:inline;width:24px;height:24px;vertical-align:middle;margin-right:6px}
.lead h1{font-size:clamp(2rem,4vw,3rem);margin:8px 0}
.u a{display:block;border-bottom:1px solid var(--l);padding:14px 0}.u h3{margin:4px 0;font-size:1.35rem}
section{border-top:2px solid var(--f);margin-top:44px}h2{font-size:2.4rem;margin:16px 0}.g{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}
.c{border-bottom:1px solid var(--l);padding-bottom:14px}.c img{aspect-ratio:4/5;object-fit:contain;background:#F3E9D6}.c h3{font-size:1.7rem;margin:8px 0}
.ad{border:1px dashed var(--l);background:#F3E9D688;text-align:center;padding:26px;margin-top:44px}
table{width:100%;border-collapse:collapse;border:1px solid var(--l)}th{background:var(--i);color:var(--o)}td,th{padding:10px;text-align:left;border-top:1px solid var(--l)}
article{max-width:760px;margin:30px auto;line-height:1.8}article h1{font-size:clamp(2.4rem,6vw,4rem)}iframe{width:100%;aspect-ratio:16/9;border:0}
footer{margin-top:50px;padding:36px 0}@media(max-width:800px){.h,.g{grid-template-columns:1fr}table{font-size:13px}td,th{padding:6px 3px}}"""

def app_movil():
    """Archivos para instalar el sitio como app."""
    raiz = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    logo = Image.open(os.path.join(raiz, "logo.jpg")).convert("RGB")
    w = logo.width / 1080
    arco = logo.crop(tuple(int(v * w) for v in (230, 60, 850, 720)))
    fondo = arco.getpixel((3, 3)); out = {}
    for lado in (180, 192, 512):
        im = Image.new("RGB", (lado, lado), fondo); a = arco.copy(); a.thumbnail((int(lado * .76), int(lado * .76)))
        im.paste(a, ((lado - a.width) // 2, (lado - a.height) // 2))
        b = io.BytesIO(); im.save(b, "PNG"); out[f"app/icono-{lado}.png"] = b.getvalue()
    out["manifest.webmanifest"] = json.dumps({"name": "El Portal de Tlacotalpan", "short_name": "El Portal", "lang": "es-MX",
        "start_url": "./index.html", "scope": "./", "display": "standalone", "background_color": "#FBF8F0", "theme_color": "#1F2A1C",
        "icons": [{"src": f"app/icono-{n}.png", "sizes": f"{n}x{n}", "type": "image/png", "purpose": "any maskable"} for n in (192, 512)]})
    # primero internet; sin conexión, lo último que se vio
    out["sw.js"] = """self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('fetch',e=>{const q=e.request;if(q.method!=='GET'||new URL(q.url).origin!==location.origin)return;
e.respondWith(fetch(q).then(r=>{if(r.ok){const c=r.clone();caches.open('portal').then(k=>k.put(q,c))}return r}).catch(()=>caches.match(q)))});
"""
    return out

def instalar(r):
    return f"""<div id=inst hidden style="position:sticky;bottom:0;background:#47563A;color:#F3E9D6;padding:14px;text-align:center"><span id=txt></span> <button id=btn hidden>Instalar</button></div>
<script>if('serviceWorker' in navigator)navigator.serviceWorker.register('{r}sw.js');
const d=document,ver=t=>{{d.getElementById('txt').textContent=t;d.getElementById('inst').hidden=false}},suelta=matchMedia('(display-mode: standalone)').matches||navigator.standalone;
let p;addEventListener('beforeinstallprompt',e=>{{e.preventDefault();p=e;ver('Lleva El Portal en tu celular');const b=d.getElementById('btn');b.hidden=false;b.onclick=()=>{{p.prompt();d.getElementById('inst').hidden=true}}}});
if(!suelta&&/iphone|ipad/i.test(navigator.userAgent))ver('Para instalar: en Safari toca Compartir y luego Agregar a inicio');</script>"""

def pagina(titulo, cuerpo, r=""):
    return f"""<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{e(titulo)} | El Portal</title>
<link rel=manifest href="{r}manifest.webmanifest"><link rel=apple-touch-icon href="{r}app/icono-180.png"><link rel=icon href="{r}app/icono-192.png"><meta name=theme-color content="#1F2A1C">
<link rel=stylesheet href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;600;700&family=Newsreader:wght@400;600&display=swap"><style>{CSS}</style>
<div class=top><div class=w>Tlacotalpan, Veracruz</div></div><header><a href="{r}index.html" class=m>EL PORTAL</a><small>Periodismo con raíz</small>
<nav><a href="{r}index.html">Inicio</a><a href="{r}noticias.html">Noticias</a><a href="{r}deportes/index.html">Deportes</a></nav></header><main class=w>{cuerpo}</main>
<footer><div class=w><div class=m style=font-size:2rem>EL PORTAL</div>Una mirada regional desde Tlacotalpan, Veracruz.</div></footer>{instalar(r)}</html>"""

def tarjeta(n):
    return f"""<a class=c href="noticia/{n['id']}.html"><img src="img/{n['id']}.jpg" alt=""><h3>{e(n['titulo'])}</h3></a>"""

def jpg(ruta, lado=1350):
    im = Image.open(ruta).convert("RGB"); im.thumbnail((lado, lado)); b = io.BytesIO(); im.save(b, "JPEG", quality=85); return b.getvalue()

def portada_liga(l, letra):
    im = Image.new("RGB", (1080, 1350), "#1F2A1C"); d = ImageDraw.Draw(im)
    d.rectangle((40, 40, 1040, 1310), outline="#A7B08E", width=4)
    d.text((540, 420), l["deporte"].upper(), font=letra(70), fill="#A7B08E", anchor="mm")
    d.multiline_text((540, 700), textwrap.fill(l["nombre"].upper(), 14), font=letra(88), fill="#F3E9D6", anchor="mm", align="center", spacing=24)
    d.text((540, 1180), "EL PORTAL DEPORTES", font=letra(44), fill="#F3E9D6", anchor="mm")
    b = io.BytesIO(); im.save(b, "JPEG", quality=88); return b.getvalue()

def generar(notas, ligas, tabla, partidos, carpeta_img, jugadores, anuncios, equipos, letra):
    sitio = app_movil()
    for a in anuncios: sitio[f"anuncios/{a['id']}.jpg"] = jpg(os.path.join(carpeta_img, f"ad-{a['id']}.jpg"))
    def ads(r=""):
        return "".join(f'<a class=an href="{e(a["enlace"] or "#")}" rel=sponsored><span class=e>Publicidad</span><img src="{r}anuncios/{a["id"]}.jpg" alt="{e(a["nombre"])}"></a>' for a in anuncios)
    for l in ligas: sitio[f"deportes/{l['slug']}.jpg"] = portada_liga(l, letra)
    for n in notas:
        ruta = next((os.path.join(carpeta_img, x) for x in (n["imagen"], f"base-{n['id']}.jpg") if x and os.path.exists(os.path.join(carpeta_img, x))), None)
        if not ruta: continue
        sitio[f"img/{n['id']}.jpg"] = jpg(ruta); mas = ""
        for i, x in enumerate(sorted(x for x in os.listdir(carpeta_img) if x.startswith(f"extra-{n['id']}-"))):
            sitio[f"img/{n['id']}-{i}.jpg"] = jpg(os.path.join(carpeta_img, x)); mas += f'<img src="../img/{n["id"]}-{i}.jpg" alt="">'
        texto = "".join(f"<p>{e(p)}</p>" for p in (n["articulo"] or n["texto"]).split("\n") if p and not p.startswith("#"))
        sitio[f"noticia/{n['id']}.html"] = pagina(n["titulo"], f"""<article><h1>{e(n['titulo'])}</h1><img src="../img/{n['id']}.jpg" alt="">{texto}{mas}{ads("../")}</article>""", "../")
    con = [n for n in notas if f"noticia/{n['id']}.html" in sitio]
    historias = [n for n in con if not n["titulo"].startswith("Clima")]
    clima = next((n for n in con if n["titulo"].startswith("Clima")), None)
    cuerpo = f"""<p class=e style=margin-top:16px><a href="noticia/{clima['id']}.html">{e(clima['titulo'])}</a></p>""" if clima else ""
    if historias:
        l = historias[0]
        cuerpo += f"""<div class=h><a class=lead href="noticia/{l['id']}.html"><img src="img/{l['id']}.jpg" alt=""><div><span class=e>En portada</span><h1>{e(l['titulo'])}</h1></div></a>
<aside class=u><h2 style=margin-top:0>Últimas noticias</h2>{''.join(f'<a href="noticia/{n["id"]}.html"><span class=e>{i:02}</span><h3>{e(n["titulo"])}</h3></a>' for i, n in enumerate(historias[1:5], 1))}</aside></div>
<section><h2>En la región</h2><div class=g>{''.join(map(tarjeta, historias[1:7]))}</div></section>"""
    else: cuerpo += "<p>Pronto publicaremos las primeras historias.</p>"
    cuerpo += ads() or '<div class=ad><span class=e>Publicidad</span><p class=m style=font-size:1.6rem>Un espacio para los negocios de la región</p></div>'
    if ligas: cuerpo += '<section><h2>El Portal Deportes</h2><div class=g>' + "".join(f'<a class=c href="deportes/{l["slug"]}.html"><img src="deportes/{l["slug"]}.jpg" alt=""><span class=e>{e(l["deporte"])}</span><h3>{e(l["nombre"])}</h3></a>' for l in ligas) + "</div></section>"
    sitio["index.html"] = pagina("Tlacotalpan", cuerpo)
    sitio["noticias.html"] = pagina("Noticias", f'<h1 style=font-size:4rem>Noticias</h1><div class=g>{"".join(map(tarjeta, con))}</div>')
    sitio["deportes/index.html"] = pagina("Deportes", '<h1 style=font-size:4rem>El Portal <em>Deportes</em></h1><div class=g>' + "".join(f'<a class=c href="{l["slug"]}.html"><img src="{l["slug"]}.jpg" alt=""><span class=e>{e(l["deporte"])}</span><h3>{e(l["nombre"])}</h3></a>' for l in ligas) + "</div>", "../")
    for l in ligas:
        pos, gol = tabla(l["id"]); logo = {}
        for q in equipos(l["id"]):
            ruta = os.path.join(carpeta_img, f"logo-{q['id']}.png")
            if os.path.exists(ruta):
                sitio[f"deportes/logos/{q['id']}.png"] = open(ruta, "rb").read(); logo[q["nombre"]] = f'<img src="logos/{q["id"]}.png" alt="">'
        filas = "".join(f"<tr><td>{i}<td>{logo.get(r['e'], '')}{e(r['e'])}<td>{r['J']}<td>{r['G']}<td>{r['E']}<td>{r['P']}<td>{r['GF']-r['GC']:+}<td><b>{r['Pts']}</b>" for i, r in enumerate(pos, 1))
        juegos = "".join(f"<tr><td>J{p['jornada']}<td>{e(p['fecha'] or '')}<td>{e(p['local'])}<td><b>{'vs' if p['gl'] is None or p['gv'] is None else str(p['gl'])+' - '+str(p['gv'])}</b><td>{e(p['visitante'])}" for p in partidos(l["id"]))
        video = f'<section><h2>Transmisión</h2><iframe src="https://www.youtube.com/embed/{e(l["video"])}" allowfullscreen></iframe></section>' if l["video"] else "<section><h2>Transmisión</h2><p>No hay transmisión en este momento.</p></section>"
        plantel = "".join(f"<tr><td>{e(j['numero'] or '')}<td>{e(j['nombre'])}<td>{e(j['equipo'] or '')}<td>{e(j['posicion'] or '')}" for j in jugadores(l["id"]))
        if plantel: plantel = f"<section><h2>Jugadores</h2><table><tr><th>#<th>Nombre<th>Equipo<th>Posición{plantel}</table></section>"
        goleo = "<section><h2>Goleo</h2>" + "".join(f"<p>{e(n)}: <b>{x}</b></p>" for n, x in gol) + "</section>" if gol else ""
        sitio[f"deportes/{l['slug']}.html"] = pagina(l["nombre"], f"""<h1 style=font-size:3.5rem>{e(l['nombre'])}</h1>{video}<section><h2>Posiciones</h2><table><tr><th>#<th>Equipo<th>PJ<th>G<th>E<th>P<th>DG<th>Pts{filas}</table></section><section><h2>Partidos</h2><table>{juegos}</table></section>{goleo}{plantel}{ads("../")}""", "../")
    return sitio

def _git(repo, token):
    def pedir(metodo, ruta, **k):
        r = requests.request(metodo, f"https://api.github.com/repos/{repo}/git/{ruta}", headers={"Authorization": f"Bearer {token}"}, timeout=60, **k)
        r.raise_for_status(); return r.json()
    punta = pedir("GET", "ref/heads/main")["object"]["sha"]
    arbol = pedir("GET", f"commits/{punta}")["tree"]["sha"]
    actual = {x["path"]: x["sha"] for x in pedir("GET", f"trees/{arbol}?recursive=1")["tree"]}
    return pedir, punta, arbol, actual

def _confirmar(pedir, punta, arbol, cambios):
    if not cambios: return
    nuevo = pedir("POST", "trees", json={"base_tree": arbol, "tree": cambios})["sha"]
    c = pedir("POST", "commits", json={"message": "Actualizar sitio", "tree": nuevo, "parents": [punta]})["sha"]
    pedir("PATCH", "refs/heads/main", json={"sha": c})

def subir(sitio, repo, token):
    pedir, punta, arbol, actual = _git(repo, token); cambios = []
    for ruta, dato in sitio.items():
        dato = dato.encode() if isinstance(dato, str) else dato
        if actual.get(ruta) == hashlib.sha1(b"blob %d\0" % len(dato) + dato).hexdigest(): continue
        sha = pedir("POST", "blobs", json={"content": base64.b64encode(dato).decode(), "encoding": "base64"})["sha"]
        cambios.append({"path": ruta, "mode": "100644", "type": "blob", "sha": sha})
    _confirmar(pedir, punta, arbol, cambios)

def borrar(rutas, repo, token):
    pedir, punta, arbol, actual = _git(repo, token)
    _confirmar(pedir, punta, arbol, [{"path": r, "mode": "100644", "type": "blob", "sha": None} for r in rutas if r in actual])

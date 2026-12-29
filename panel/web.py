"""Sitio público de El Portal (diseño editorial) y su subida a GitHub."""
import base64, hashlib, io, os
from datetime import datetime
from html import escape as e
import requests
from PIL import Image

CSS = """:root{--o:#47563A;--s:#6B7A57;--i:#F3E9D6;--f:#1F2A1C;--p:#FBF8F0;--l:#D8D3C3}*{box-sizing:border-box}
body{margin:0;background:var(--p);color:var(--f);font:16px 'DM Sans',sans-serif}a{color:inherit;text-decoration:none}img{display:block;width:100%;object-fit:cover}
h1,h2,h3,.m{font-family:Newsreader,Georgia,serif;font-weight:600;letter-spacing:-.02em;line-height:1.05}.w{max-width:1200px;margin:auto;padding:0 20px}
.top,footer{background:var(--f);color:var(--i)}.top{font-size:14px;padding:10px 0}header{text-align:center;padding:22px 0 0}header .m{font-size:clamp(2.6rem,8vw,4.6rem)}
header small,.e{display:block;text-transform:uppercase;letter-spacing:.17em;font-size:12px;font-weight:700;color:var(--o)}
nav{border-block:1px solid var(--l);margin-top:18px;display:flex;justify-content:center;gap:28px}nav a{padding:14px 0;font-weight:600;font-size:14px}
.h{display:grid;grid-template-columns:2.6fr 1fr;gap:28px;margin-top:26px}.lead{position:relative;background:var(--f);color:#fff}.lead img{height:470px}
.lead div{position:absolute;inset:auto 0 0;padding:32px;background:linear-gradient(transparent,#000d)}.lead h1{font-size:clamp(2rem,5vw,4rem);margin:8px 0}.lead .e{color:var(--i)}
.u a{display:block;border-bottom:1px solid var(--l);padding:14px 0}.u h3{margin:4px 0;font-size:1.35rem}
section{border-top:2px solid var(--f);margin-top:44px}h2{font-size:2.4rem;margin:16px 0}.g{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}
.c{border-bottom:1px solid var(--l);padding-bottom:14px}.c img{aspect-ratio:1.77}.c h3{font-size:1.7rem;margin:8px 0}
.ad{border:1px dashed var(--l);background:#F3E9D688;text-align:center;padding:26px;margin-top:44px}
table{width:100%;border-collapse:collapse;border:1px solid var(--l)}th{background:var(--i);color:var(--o)}td,th{padding:10px;text-align:left;border-top:1px solid var(--l)}
article{max-width:760px;margin:30px auto;line-height:1.8}article h1{font-size:clamp(2.4rem,6vw,4rem)}iframe{width:100%;aspect-ratio:16/9;border:0}
footer{margin-top:50px;padding:36px 0}@media(max-width:800px){.h,.g{grid-template-columns:1fr}.lead img{height:300px}table{font-size:13px}td,th{padding:6px 3px}}"""

def pagina(titulo, cuerpo, r=""):
    return f"""<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{e(titulo)} | El Portal</title>
<link rel=stylesheet href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;600;700&family=Newsreader:wght@400;600&display=swap"><style>{CSS}</style>
<div class=top><div class=w>Tlacotalpan, Veracruz</div></div><header><a href="{r}index.html" class=m>EL PORTAL</a><small>Periodismo con raíz</small>
<nav><a href="{r}index.html">Inicio</a><a href="{r}noticias.html">Noticias</a><a href="{r}deportes/index.html">Deportes</a></nav></header><main class=w>{cuerpo}</main>
<footer><div class=w><div class=m style=font-size:2rem>EL PORTAL</div>Una mirada regional desde Tlacotalpan, Veracruz.</div></footer></html>"""

def tarjeta(n):
    return f"""<a class=c href="noticia/{n['id']}.html"><img src="img/{n['id']}.jpg" alt=""><h3>{e(n['titulo'])}</h3></a>"""

def generar(notas, ligas, tabla, partidos, carpeta_img, jugadores):
    sitio = {}
    for n in notas:
        ruta = next((os.path.join(carpeta_img, x) for x in (f"base-{n['id']}.jpg", f"base-{n['id']}-ia.jpg", n["imagen"]) if x and os.path.exists(os.path.join(carpeta_img, x))), None)
        if not ruta: continue
        im = Image.open(ruta).convert("RGB"); im.thumbnail((1100, 1400)); b = io.BytesIO(); im.save(b, "JPEG", quality=82); sitio[f"img/{n['id']}.jpg"] = b.getvalue()
        texto = "".join(f"<p>{e(p)}</p>" for p in n["texto"].split("\n") if p and not p.startswith("#"))
        sitio[f"noticia/{n['id']}.html"] = pagina(n["titulo"], f"""<article><h1>{e(n['titulo'])}</h1><img src="../img/{n['id']}.jpg" alt="">{texto}</article>""", "../")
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
    cuerpo += '<div class=ad><span class=e>Publicidad</span><p class=m style=font-size:1.6rem>Un espacio para los negocios de la región</p></div>'
    if ligas: cuerpo += '<section><h2>El Portal Deportes</h2><div class=g>' + "".join(f'<a class=c href="deportes/{l["slug"]}.html"><span class=e>{e(l["deporte"])}</span><h3>{e(l["nombre"])}</h3></a>' for l in ligas) + "</div></section>"
    sitio["index.html"] = pagina("Tlacotalpan", cuerpo)
    sitio["noticias.html"] = pagina("Noticias", f'<h1 style=font-size:4rem>Noticias</h1><div class=g>{"".join(map(tarjeta, con))}</div>')
    sitio["deportes/index.html"] = pagina("Deportes", '<h1 style=font-size:4rem>El Portal <em>Deportes</em></h1><div class=g>' + "".join(f'<a class=c href="{l["slug"]}.html"><span class=e>{e(l["deporte"])}</span><h3>{e(l["nombre"])}</h3></a>' for l in ligas) + "</div>", "../")
    for l in ligas:
        pos, gol = tabla(l["id"])
        filas = "".join(f"<tr><td>{i}<td>{e(r['e'])}<td>{r['J']}<td>{r['G']}<td>{r['E']}<td>{r['P']}<td>{r['GF']-r['GC']:+}<td><b>{r['Pts']}</b>" for i, r in enumerate(pos, 1))
        juegos = "".join(f"<tr><td>J{p['jornada']}<td>{e(p['fecha'] or '')}<td>{e(p['local'])}<td><b>{'vs' if p['gl'] is None or p['gv'] is None else str(p['gl'])+' - '+str(p['gv'])}</b><td>{e(p['visitante'])}" for p in partidos(l["id"]))
        video = f'<section><h2>Transmisión</h2><iframe src="https://www.youtube.com/embed/{e(l["video"])}" allowfullscreen></iframe></section>' if l["video"] else "<section><h2>Transmisión</h2><p>No hay transmisión en este momento.</p></section>"
        plantel = "".join(f"<tr><td>{e(j['numero'] or '')}<td>{e(j['nombre'])}<td>{e(j['equipo'] or '')}<td>{e(j['posicion'] or '')}" for j in jugadores(l["id"]))
        if plantel: plantel = f"<section><h2>Jugadores</h2><table><tr><th>#<th>Nombre<th>Equipo<th>Posición{plantel}</table></section>"
        goleo = "<section><h2>Goleo</h2>" + "".join(f"<p>{e(n)}: <b>{x}</b></p>" for n, x in gol) + "</section>" if gol else ""
        sitio[f"deportes/{l['slug']}.html"] = pagina(l["nombre"], f"""<h1 style=font-size:3.5rem>{e(l['nombre'])}</h1>{video}<section><h2>Posiciones</h2><table><tr><th>#<th>Equipo<th>PJ<th>G<th>E<th>P<th>DG<th>Pts{filas}</table></section><section><h2>Partidos</h2><table>{juegos}</table></section>{goleo}{plantel}""", "../")
    return sitio

def borrar(rutas, repo, token):
    h = {"Authorization": f"Bearer {token}"}
    for ruta in rutas:
        url = f"https://api.github.com/repos/{repo}/contents/{ruta}"
        viejo = requests.get(url, headers=h, timeout=30)
        if viejo.ok: requests.delete(url, headers=h, json={"message": "Quitar del sitio", "sha": viejo.json()["sha"]}, timeout=30).raise_for_status()

def subir(sitio, repo, token):
    h = {"Authorization": f"Bearer {token}"}
    for ruta, dato in sitio.items():
        dato = dato.encode() if isinstance(dato, str) else dato
        url = f"https://api.github.com/repos/{repo}/contents/{ruta}"
        viejo = requests.get(url, headers=h, timeout=30)
        cuerpo = {"message": "Actualizar sitio", "content": base64.b64encode(dato).decode()}
        if viejo.ok:
            cuerpo["sha"] = viejo.json().get("sha")
            if cuerpo["sha"] == hashlib.sha1(b"blob %d\0" % len(dato) + dato).hexdigest(): continue  # sin cambios
        requests.put(url, headers=h, json=cuerpo, timeout=60).raise_for_status()

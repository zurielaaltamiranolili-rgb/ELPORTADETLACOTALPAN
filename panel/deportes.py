"""Ligas, transmisiones, agenda, claves del equipo y publicación del sitio deportivo."""
import base64, hashlib, hmac, json, os, re, secrets
from datetime import datetime
import requests
from flask import request, session, redirect, render_template_string, send_from_directory, abort
from ui import marco

def registrar(P):
    app, E, protegido = P.app, P.E, P.protegido
    def db():
        c = P.db()
        c.executescript("""CREATE TABLE IF NOT EXISTS ligas(id INTEGER PRIMARY KEY, nombre TEXT, deporte TEXT, slug TEXT UNIQUE, video TEXT);
        CREATE TABLE IF NOT EXISTS partidos(id INTEGER PRIMARY KEY, liga INT, jornada INT, fecha TEXT, local TEXT, visitante TEXT,
          gl INT, gv INT, pen TEXT, goles TEXT, UNIQUE(liga,jornada,local,visitante));
        CREATE TABLE IF NOT EXISTS agenda(id INTEGER PRIMARY KEY, fecha TEXT, titulo TEXT, quien TEXT);
        CREATE TABLE IF NOT EXISTS usuarios(nombre TEXT PRIMARY KEY, sal BLOB, hash BLOB);""")
        return c
    def filas(sql, *a):
        with db() as c: return c.execute(sql, a).fetchall()
    def guardar(sql, *a):
        with db() as c: return c.execute(sql, a).lastrowid
    def pagina(cuerpo, **k):
        if not session.get("ok"): return redirect("/")
        return render_template_string(marco(cuerpo), aviso=session.pop("aviso", ""), **k)
    T = '<input type=hidden name=t value="{{session.t}}">'

    def tabla(lid):
        t, g = {}, {}
        for p in filas("SELECT * FROM partidos WHERE liga=?", lid):
            for e in (p["local"], p["visitante"]): t.setdefault(e, dict(e=e, J=0, G=0, E=0, P=0, GF=0, GC=0, Pts=0))
            if p["gl"] is None or p["gv"] is None: continue
            for e, f, x, lado in ((p["local"], p["gl"], p["gv"], "L"), (p["visitante"], p["gv"], p["gl"], "V")):
                r = t[e]; r["J"] += 1; r["GF"] += f; r["GC"] += x
                if f > x or (f == x and p["pen"] == lado): r["G"] += 1; r["Pts"] += 3
                elif f == x and not p["pen"]: r["E"] += 1; r["Pts"] += 1
                else: r["P"] += 1
            for nombre, n in re.findall(r"([^,:]+):\s*(\d+)", p["goles"] or ""): g[nombre.strip()] = g.get(nombre.strip(), 0) + int(n)
        return (sorted(t.values(), key=lambda r: (-r["Pts"], r["GC"] - r["GF"], -r["GF"], r["e"])),
                sorted(g.items(), key=lambda x: -x[1])[:15])

    def id_video(v):
        m = re.search(r"(?:v=|youtu\.be/|live/|embed/|^)([\w-]{11})(?:[?&/]|$)", v.strip())
        return m.group(1) if m else ""

    TABLA = """<table><tr><th>#<th>Equipo<th>J<th>G<th>E<th>P<th>GF<th>GC<th>Pts{% for r in pos %}<tr><td>{{loop.index}}<td>{{r.e}}<td>{{r.J}}<td>{{r.G}}<td>{{r.E}}<td>{{r.P}}<td>{{r.GF}}<td>{{r.GC}}<td><b>{{r.Pts}}</b>{% endfor %}</table>"""

    @app.get("/logo")
    def logo(): return send_from_directory(P.RAIZ, "logo.jpg")

    @app.get("/inicio")
    def inicio_panel():
        return pagina("""<h1>Hola, {{session.nombre}}</h1><div class=g><a class=c href=/><b>{{b}}</b>notas por revisar</a><a class=c href=/deportes><b>{{l}}</b>ligas</a><a class=c href=/agenda><b>{{a|length}}</b>eventos próximos</a></div>
          <article><h2>Agenda</h2>{% for x in a %}<p>{{x.fecha}} · {{x.titulo}} · {{x.quien}}{% else %}<p>Sin eventos.{% endfor %}</article>""",
          b=filas("SELECT COUNT(*) FROM notas WHERE estado='borrador'")[0][0], l=len(filas("SELECT 1 FROM ligas")),
          a=filas("SELECT * FROM agenda WHERE fecha>=date('now','localtime') ORDER BY fecha LIMIT 8"))

    @app.route("/deportes", methods=["GET", "POST"])
    def ligas():
        if request.method == "POST":
            protegido(); n = request.form["nombre"].strip()
            slug = re.sub(r"[^a-z0-9]+", "-", n.lower().translate(str.maketrans("áéíóúñ", "aeioun"))).strip("-")
            guardar("INSERT OR IGNORE INTO ligas(nombre,deporte,slug) VALUES(?,?,?)", n, request.form["deporte"], slug or secrets.token_hex(3))
            return redirect("/deportes")
        return pagina("""<h1>Ligas</h1><div class=g>{% for l in ligas %}<a class=c href="/liga/{{l.id}}">{{l.deporte}}<b>{{l.nombre}}</b></a>{% endfor %}</div>
          <article><h2>Nueva liga</h2><form method=post>""" + T + """<input name=nombre required placeholder="Nombre de la liga"><select name=deporte><option>Fútbol<option>Béisbol<option>Básquetbol<option>Voleibol</select><button>Crear</button></form></article>
          <form method=post action=/publicar-web>""" + T + """<button>Publicar en la web</button></form>""", ligas=filas("SELECT * FROM ligas ORDER BY deporte,nombre"))

    @app.route("/liga/<int:lid>", methods=["GET", "POST"])
    def liga(lid):
        l = filas("SELECT * FROM ligas WHERE id=?", lid) or abort(404)
        propuesta = ""
        if request.method == "POST":
            protegido(); f = request.form; a = f["a"]
            try:
                if a == "leer":
                    foto = request.files["foto"]
                    partes = P.pedir(f"https://generativelanguage.googleapis.com/v1beta/models/{E.get('MODELO_GEMINI') or 'gemini-3.1-flash-lite'}:generateContent",
                        {"x-goog-api-key": E["GEMINI_API_KEY"]}, {"contents": [{"parts": [
                        {"inline_data": {"mime_type": foto.mimetype, "data": base64.b64encode(foto.read()).decode()}},
                        {"text": "Extrae los partidos de la imagen. Una línea por partido: jornada;fecha AAAA-MM-DD;local;visitante;goles local;goles visitante;ganador de penales L o V. Deja vacío lo que no se lea. No inventes. Solo las líneas."}]}]})["candidates"][0]["content"]["parts"]
                    propuesta = "".join(x.get("text", "") for x in partes).replace("```", "").strip()
                    session["aviso"] = "Revisa cada línea contra la foto antes de guardar."
                elif a == "guardar":
                    n = 0
                    for linea in f["lineas"].splitlines():
                        c = [x.strip() for x in linea.split(";")] + [""] * 7
                        if not (c[2] and c[3]): continue
                        gl, gv = (int(x) if x.isdigit() else None for x in c[4:6])
                        guardar("""INSERT INTO partidos(liga,jornada,fecha,local,visitante,gl,gv,pen) VALUES(?,?,?,?,?,?,?,?)
                          ON CONFLICT(liga,jornada,local,visitante) DO UPDATE SET fecha=COALESCE(NULLIF(excluded.fecha,''),fecha),
                          gl=COALESCE(excluded.gl,gl), gv=COALESCE(excluded.gv,gv), pen=excluded.pen""",
                          lid, int(c[0]) if c[0].isdigit() else 1, c[1], c[2], c[3], gl, gv, c[6].upper()[:1]); n += 1
                    session["aviso"] = f"{n} partidos guardados."
                elif a == "nota":
                    pos = tabla(lid)[0]
                    res = filas("SELECT * FROM partidos WHERE liga=? AND gl IS NOT NULL ORDER BY jornada DESC LIMIT 10", lid)
                    datos = "; ".join(f"J{p['jornada']} {p['local']} {p['gl']}-{p['gv']} {p['visitante']}" for p in res) + ". Líderes: " + ", ".join(f"{r['e']} {r['Pts']} pts" for r in pos[:3])
                    nid = guardar("INSERT INTO notas(url,titulo,texto,fuente,estado) VALUES(?,?,?,?,'descartada')", "liga:" + secrets.token_hex(8), l[0]["nombre"], datos, l[0]["nombre"])
                    session["aviso"] = P.recuperar(nid, {"titulo": l[0]["nombre"], "resumen": datos, "fuente": l[0]["nombre"], "fecha": datetime.now().isoformat()}); return redirect("/")
            except Exception as e: session["aviso"] = f"No se pudo: {type(e).__name__}"
            if not propuesta: return redirect(f"/liga/{lid}")
        pos, gol = tabla(lid)
        return pagina("""<h1>{{l.nombre}}</h1><article><h2>Calendario y marcadores</h2><form method=post enctype=multipart/form-data>""" + T + """<input type=file name=foto accept="image/*"><button name=a value=leer>Leer foto con IA</button>
          <p>jornada;fecha;local;visitante;goles;goles;penales (L o V)<textarea name=lineas rows=6>{{propuesta}}</textarea><button name=a value=guardar>Sí, guardar</button><button name=a value=nota>Generar nota</button></form></article>
          <article><h2>Posiciones</h2>""" + TABLA + """</article><article><h2>Partidos</h2>{% for p in partidos %}<form method=post action="/partido/{{p.id}}">""" + T + """J{{p.jornada}} · {{p.fecha}} · {{p.local}} <input class=n name=gl value="{{'' if p.gl is none else p.gl}}"> - <input class=n name=gv value="{{'' if p.gv is none else p.gv}}"> {{p.visitante}}
          <input name=goles value="{{p.goles or ''}}" placeholder="Goleadores (opcional): Nombre:2, Nombre:1"><button>Guardar marcador</button></form><hr>{% else %}<p>Sube el calendario para empezar.{% endfor %}</article>""",
          l=l[0], pos=pos, propuesta=propuesta, partidos=filas("SELECT * FROM partidos WHERE liga=? ORDER BY jornada,fecha", lid))

    @app.post("/partido/<int:pid>")
    def partido(pid):
        protegido(); f = request.form
        gl, gv = (int(f[k]) if f[k].isdigit() else None for k in ("gl", "gv"))
        guardar("UPDATE partidos SET gl=?,gv=?,goles=? WHERE id=?", gl, gv, f["goles"], pid)
        return redirect(f"/liga/{filas('SELECT liga FROM partidos WHERE id=?', pid)[0][0]}")

    @app.route("/transmisiones", methods=["GET", "POST"])
    def transmisiones():
        if request.method == "POST":
            protegido(); v = request.form["video"]
            if v and not id_video(v): session["aviso"] = "No reconozco ese enlace o ID de YouTube."
            else: guardar("UPDATE ligas SET video=? WHERE id=?", id_video(v), request.form["id"]); session["aviso"] = publicar()
            return redirect("/transmisiones")
        return pagina("""<h1>Transmisiones</h1>{% for l in ligas %}<article><h2>{{l.nombre}}</h2><form method=post>""" + T + """<input type=hidden name=id value="{{l.id}}"><input name=video value="{{l.video or ''}}" placeholder="Enlace o ID de YouTube (vacío = sin transmisión)"><button>Guardar y actualizar la web</button></form></article>{% else %}<p>Primero crea una liga.{% endfor %}""",
          ligas=filas("SELECT * FROM ligas"))

    @app.route("/agenda", methods=["GET", "POST"])
    def agenda():
        if request.method == "POST":
            protegido(); f = request.form
            if "borrar" in f: guardar("DELETE FROM agenda WHERE id=?", f["borrar"])
            else: guardar("INSERT INTO agenda(fecha,titulo,quien) VALUES(?,?,?)", f["fecha"], f["titulo"], f["quien"])
            return redirect("/agenda")
        return pagina("""<h1>Agenda</h1><article><form method=post>""" + T + """<input type=date name=fecha required><input name=titulo required placeholder="Cobertura, partido o reunión"><input name=quien placeholder="Responsable"><button>Agregar</button></form></article>
          {% for x in a %}<article>{{x.fecha}} · <b>{{x.titulo}}</b> · {{x.quien}}<form method=post>""" + T + """<button name=borrar value="{{x.id}}">Quitar</button></form></article>{% endfor %}""", a=filas("SELECT * FROM agenda ORDER BY fecha"))

    @app.route("/equipo", methods=["GET", "POST"])
    def equipo():
        if not session.get("admin"): session["aviso"] = "Solo el administrador ve las claves."; return redirect("/inicio")
        if request.method == "POST":
            protegido(); n = request.form["nombre"].strip()
            if "quitar" in request.form: guardar("DELETE FROM usuarios WHERE nombre=?", n)
            else:
                clave, sal = secrets.token_urlsafe(9), os.urandom(16)
                guardar("INSERT OR REPLACE INTO usuarios VALUES(?,?,?)", n, sal, hashlib.scrypt(clave.encode(), salt=sal, n=2**14, r=8, p=1))
                session["aviso"] = f"Clave de {n}: {clave} (cópiala ahora, no se vuelve a mostrar)"
            return redirect("/equipo")
        return pagina("""<h1>Equipo y claves</h1><article><form method=post>""" + T + """<input name=nombre required placeholder="Nombre del integrante"><button>Crear o renovar clave</button></form></article>
          {% for u in us %}<article><b>{{u.nombre}}</b><form method=post>""" + T + """<input type=hidden name=nombre value="{{u.nombre}}"><button name=quitar value=1>Quitar acceso</button></form></article>{% endfor %}""", us=filas("SELECT nombre FROM usuarios"))

    def usuario(clave):
        for u in filas("SELECT * FROM usuarios"):
            if hmac.compare_digest(hashlib.scrypt(clave.encode(), salt=u["sal"], n=2**14, r=8, p=1), u["hash"]): return u["nombre"]
    P.usuario = usuario

    WEB = """<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{{titulo}} · El Portal Deportes</title>
<style>body{margin:0;background:#F3E9D6;color:#1F2A1C;font:16px system-ui}header{background:#1F2A1C;color:#F3E9D6;padding:20px}header a{color:#A7B08E}main{max-width:900px;margin:auto;padding:16px}table{width:100%;border-collapse:collapse;background:#fff}td,th{padding:6px;border-bottom:1px solid #EAE3D2}iframe{width:100%;aspect-ratio:16/9;border:0}a{color:#47563A}</style>
<header><a href=index.html>EL PORTAL DEPORTES</a><h1>{{titulo}}</h1></header><main>"""

    def publicar():
        """Genera el sitio y lo sube a GitHub."""
        if not (E.get("GH_TOKEN") and E.get("WEB_REPO")): return "Guardado. Para publicar, agrega GH_TOKEN y WEB_REPO en .env."
        ligas = filas("SELECT * FROM ligas ORDER BY deporte,nombre")
        sitio = {"index.html": render_template_string(WEB + """{% for l in ligas %}<p>{{l.deporte}} · <a href="{{l.slug}}.html">{{l.nombre}}</a>{% endfor %}""", titulo="Ligas", ligas=ligas)}
        for l in ligas:
            pos, gol = tabla(l["id"])
            sitio[l["slug"] + ".html"] = render_template_string(WEB + """{% if v %}<iframe src="https://www.youtube.com/embed/{{v}}" allowfullscreen></iframe>{% endif %}<h2>Posiciones</h2>""" + TABLA +
              """<h2>Partidos</h2>{% for p in ps %}<p>J{{p.jornada}} · {{p.fecha}} · {{p.local}} <b>{{'vs' if p.gl is none else p.gl|string + ' - ' + p.gv|string}}</b> {{p.visitante}}{% endfor %}{% if gol %}<h2>Goleo</h2>{% for n,x in gol %}<p>{{n}}: {{x}}{% endfor %}{% endif %}""",
              titulo=l["nombre"], v=l["video"], pos=pos, gol=gol, ps=filas("SELECT * FROM partidos WHERE liga=? ORDER BY jornada", l["id"]))
        try:
            for nombre, html in sitio.items():
                url = f"https://api.github.com/repos/{E['WEB_REPO']}/contents/deportes/{nombre}"
                h = {"Authorization": f"Bearer {E['GH_TOKEN']}"}
                viejo = requests.get(url, headers=h, timeout=30)
                cuerpo = {"message": "Actualizar deportes", "content": base64.b64encode(html.encode()).decode()}
                if viejo.ok: cuerpo["sha"] = viejo.json()["sha"]
                requests.put(url, headers=h, json=cuerpo, timeout=30).raise_for_status()
        except Exception as e: return f"No se pudo publicar: {e}"
        return "Sitio enviado. Puede tardar unos minutos en verse."

    @app.post("/publicar-web")
    def publicar_web():
        protegido(); session["aviso"] = publicar(); return redirect("/deportes")

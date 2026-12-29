"""Diseño común del dashboard."""
MENU = [("/", "Noticias"), ("/inicio", "Inicio"), ("/deportes", "Ligas"), ("/transmisiones", "Transmisiones"), ("/control", "Control y sitio"),
        ("/agenda", "Agenda"), ("/estadisticas", "Estadísticas"), ("/anuncios", "Anuncios"), ("/equipo", "Equipo y claves")]
CSS = """*{box-sizing:border-box}body{margin:0;background:#FAF7F0;color:#1F2A1C;font:15px 'Segoe UI',system-ui}
nav{position:fixed;inset:0 auto 0 0;width:220px;background:#1F2A1C;padding:18px}nav img{width:100%;border-radius:14px}
nav small{display:block;color:#A7B08E;letter-spacing:.2em;margin:10px 0 18px}nav a{display:block;color:#F3E9D6;text-decoration:none;padding:10px 12px;border-radius:10px}
nav a.on,nav a:hover{background:#47563A}main{margin-left:220px;padding:28px;max-width:1100px}h1,h2{font-family:Georgia;font-weight:600}
article,.c,details{background:#fff;border:1px solid #EAE3D2;border-radius:16px;padding:18px;margin:0 0 14px}
.g{display:flex;flex-wrap:wrap;gap:14px}.c{min-width:170px}.c b{display:block;font-size:32px;color:#47563A}
input,textarea,select{width:100%;padding:10px;margin:4px 0;border:1px solid #D8D0BC;border-radius:10px;font:inherit;background:#fff}
input.n{width:64px}button{background:#47563A;color:#F3E9D6;border:0;border-radius:10px;padding:10px 16px;margin:4px 4px 0 0;font:inherit;cursor:pointer}
table{width:100%;border-collapse:collapse}td,th{padding:8px;text-align:left;border-bottom:1px solid #EAE3D2}
article img{max-width:340px;width:100%;border-radius:12px}.av{background:#E6EAD9;border-radius:10px;padding:10px}
@media(max-width:700px){nav{position:static;width:auto}nav img{width:120px}nav a{display:inline-block;padding:10px}table{display:block;overflow-x:auto}input.n{width:56px}main{margin:0;padding:14px}}"""

def marco(cuerpo):
    enlaces = "".join(f'<a href="{u}" class="{{{{\'on\' if request.path==\'{u}\' else \'\'}}}}">{t}</a>' for u, t in MENU)
    return ('<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>El Portal Dashboard</title><link rel=manifest href=/manifest.webmanifest><link rel=apple-touch-icon href=/app/icono-180.png><meta name=theme-color content="#1F2A1C">'
            f'<style>{CSS}</style>{{% if session.ok %}}<nav><img src=/logo alt="El Portal"><small>DASHBOARD</small>{enlaces}</nav>{{% endif %}}<main>'
            '{% if aviso %}<p class=av>{{aviso}}</p>{% endif %}' + cuerpo + '</main>')

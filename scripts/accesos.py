# Genera las páginas de acceso directo /ir/<seccion>/ con su vista previa (imagen y título)
# para WhatsApp, mail, etc. Cada página lleva al cliente a la sección de la app.
# Uso: python3 scripts/accesos.py   (desde la carpeta del repo)
import os, re, subprocess, html, io
from PIL import Image, ImageDraw, ImageFont

BASE = "https://app.gosalbez.com.ar/"
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-%s.ttf"
NAVY, AZUL, GRIS, FONDO = (18, 34, 70), (11, 107, 255), (70, 84, 115), (240, 244, 252)

src = open("index.html", encoding="utf-8").read()
svga = re.search(r"const SVGA='([^']+)'", src).group(1)
ico = dict(re.findall(r"^\s*(\w+):`(<svg[^`]+)`", src[src.index("const ICO={"):src.index("};", src.index("const ICO={"))], re.M))
col = dict(re.findall(r'(\w+):"(#[0-9a-f]{6})"', src[src.index("const OPT_COL="):].split("\n")[0]))

# slug, ícono, color, título, bajada, parámetro "ir" (None = no agrega)
SECCIONES = [
    ("cred", "cred", "cred", "Descargá tu credencial", "Tu credencial de circulación vigente, siempre a mano.", "cred"),
    ("auto", "auto", "auto", "Denunciá un siniestro de auto", "Choque, robo, granizo o cristales: cargalo desde el celular.", "auto"),
    ("hog", "hog", "hog", "Denunciá un siniestro de hogar o comercio", "Robo, incendio, daño por agua o tormenta.", "hog"),
    ("mispol", "poliza", "mispol", "Mis pólizas", "Consultá tus pólizas, su vigencia y descargá los PDF.", "mispol"),
    ("endosos", "endoso", "endosos", "Endosos y bajas", "Pedí un cambio o la baja de tu póliza y seguí el trámite.", "endosos"),
    ("altas", "poliza", "altas", "Mis cotizaciones y altas", "Aceptá la cotización de tu seguro nuevo y seguí el trámite.", "altas"),
    ("cotizacion", "poliza", "altas", "Tu cotización está lista", "Revisala y aceptala para que emitamos tu póliza.", None),
    ("mis", "check", "mis", "Mis siniestros", "Seguí el estado de tus denuncias y bajá el PDF de cada una.", "mis"),
    ("estado", "check", "mis", "Novedades de tu siniestro", "Mirá el estado actualizado de tu denuncia.", "estado"),
    ("documentos", "poliza", "mis", "Documentación de tu siniestro", "Descargá los documentos que te cargamos.", "documentos"),
    ("reclamo", "cam", "auto", "Reclamo a la compañía del tercero", "Cargá las fotos y la documentación del reclamo.", "reclamo"),
    ("inspeccion", "auto", "auto", "Inspección de tu vehículo", "Elegí el día y el lugar para hacer la inspección.", "inspeccion"),
    ("cotihogar", "hog", "cotihogar", "Cotizá el seguro de tu hogar", "Electrodomésticos, incendio, robo y cristales.", "cotihogar"),
    ("otras", "otras", "otras", "Consultas", "Contanos qué necesitás y te respondemos a la brevedad.", "otras"),
    ("grua", "grua", "grua", "Grúa y asistencia", "Los teléfonos de asistencia de tu aseguradora.", "grua"),
]

og = Image.open("assets/og.png").convert("RGB")
tarjeta = og.crop((40, 90, 680, 580))  # tarjeta blanca con el logo


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def icono(nombre, px):
    svg = ico[nombre].replace("${SVGA}", svga.replace("stroke-width=\"1.5\"", "stroke-width=\"2\"")).replace("currentColor", "#ffffff")
    svg = re.sub(r'\sstyle="[^"]*"', "", svg).replace("<svg ", f'<svg width="{px}" height="{px}" xmlns="http://www.w3.org/2000/svg" ', 1)
    png = subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px)], input=svg.encode(), capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")


def partir(d, txt, f, ancho):
    lin, cur = [], ""
    for p in txt.split():
        t = (cur + " " + p).strip()
        if d.textlength(t, font=f) <= ancho: cur = t
        else: lin.append(cur); cur = p
    return lin + [cur]


def imagen(icn, color, tit, baj):
    im = Image.new("RGB", (1200, 630), FONDO)
    im.paste(tarjeta.resize((520, 398)), (50, 116))
    d = ImageDraw.Draw(im)
    x, ancho = 620, 540
    c = hexrgb(col.get(color, "#0b6bff"))
    # Distintivo de color con el ícono de la sección
    badge = Image.new("RGBA", (112, 112), (0, 0, 0, 0))
    ImageDraw.Draw(badge).rounded_rectangle((0, 0, 111, 111), 30, fill=c + (255,))
    ic = icono(icn, 64)
    badge.alpha_composite(ic, (24, 24))
    # Título y bajada: se achican si son largos
    for tam in (60, 54, 48, 44):
        ft = ImageFont.truetype(FONT % "Bold", tam)
        lt = partir(d, tit, ft, ancho)
        if len(lt) <= 3: break
    fb = ImageFont.truetype(FONT % "Regular", 30)
    lb = partir(d, baj, fb, ancho)
    fs = ImageFont.truetype(FONT % "Medium", 24)
    alto = 112 + 26 + len(lt) * int(tam * 1.18) + 16 + len(lb) * 42
    y = max(40, (630 - alto) // 2)
    im.paste(badge, (x, y), badge)
    d.text((x + 132, y + 40), "Gosalbez · Autogestión", font=fs, fill=GRIS)
    y += 112 + 26
    for l in lt:
        d.text((x, y), l, font=ft, fill=NAVY); y += int(tam * 1.18)
    y += 16
    for l in lb:
        d.text((x, y), l, font=fb, fill=GRIS); y += 42
    return im


PLANTILLA = """<!doctype html>
<html lang="es-AR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t} · Gosalbez Broker de Seguros</title>
<meta name="description" content="{b}">
<meta name="robots" content="noindex">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Gosalbez Broker de Seguros">
<meta property="og:locale" content="es_AR">
<meta property="og:title" content="{t} · Gosalbez">
<meta property="og:description" content="{b}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:secure_url" content="{img}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Gosalbez Broker de Seguros: {t}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t} · Gosalbez">
<meta name="twitter:description" content="{b}">
<meta name="twitter:image" content="{img}">
<link rel="icon" href="/assets/icon-192.png">
<style>body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#eef3fb;font-family:Poppins,system-ui,sans-serif;color:#122246;text-align:center}}
img{{width:150px}}p{{color:#465473}}a{{color:#0b6bff;font-weight:600}}</style>
</head><body><div><img src="/assets/logo-cobranza.png" alt="Gosalbez"><h1 style="font-size:1.3rem">{t}</h1><p>Abriendo la app…</p><p><a id="ir" href="/">Si no se abre, tocá acá</a></p></div>
<script>(function(){{var q=new URLSearchParams(location.search);var ir={ir};if(ir)q.set("ir",ir);var u="/"+(q.toString()?"?"+q.toString():"")+location.hash;document.getElementById("ir").href=u;location.replace(u);}})();</script>
</body></html>
"""

for slug, icn, color, tit, baj, ir in SECCIONES:
    os.makedirs(f"ir/{slug}", exist_ok=True)
    imagen(icn, color, tit, baj).save(f"ir/{slug}/og.png")
    url = f"{BASE}ir/{slug}/"
    open(f"ir/{slug}/index.html", "w", encoding="utf-8").write(PLANTILLA.format(
        t=html.escape(tit), b=html.escape(baj), url=url, img=url + "og.png", ir=f'"{ir}"' if ir else "null"))
    print("ok", slug)

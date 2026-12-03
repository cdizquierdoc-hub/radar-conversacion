# -*- coding: utf-8 -*-
"""Robot del Radar de Conversación: lee fuentes públicas, extrae términos y guarda un archivo por día.
Uso: python scripts/update.py            (en GitHub Actions cada 3 horas)
     python scripts/update.py --fixtures carpeta   (prueba sin red, con XML/JSON guardados)"""
import json, os, re, sys, time, unicodedata, hashlib, math
import urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

sys.path.insert(0, os.path.dirname(__file__))
import config as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
DAYS = os.path.join(DATA, "days")
EC = timezone(timedelta(hours=-5))
NOW = datetime.now(EC)
KEEP_DAYS = 120
UA = "Mozilla/5.0 (compatible; RadarConversacion/1.0; +https://github.com)"
FIXTURES = sys.argv[sys.argv.index("--fixtures") + 1] if "--fixtures" in sys.argv else None
LOG = []

def log(*a):
    s = " ".join(str(x) for x in a); LOG.append(s); print(s, flush=True)

def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")

def get(url, headers=None, tries=2):
    if FIXTURES:
        p = os.path.join(FIXTURES, hashlib.md5(url.encode()).hexdigest()[:10])
        for ext in (".xml", ".json"):
            if os.path.exists(p + ext):
                return open(p + ext, "rb").read()
        return None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read()
        except Exception as e:
            log("  ! fallo", url[:90], type(e).__name__, str(e)[:80])
            time.sleep(2 + 3 * i)
    return None

# ---------- clasificación ----------
GEO = C.geo_list()
GEO_IDX = {g: i for i, g in enumerate(GEO)}
CITY_RX = []
for c in C.CIUDADES:
    if len(c) == 2:
        CITY_RX.append((re.compile(r"\b" + re.escape(norm(c[0])) + r"\b"), c[1] + "|" + c[0]))
PROV_RX = []
for reg in C.REGIONES.values():
    for p in reg:
        if p in ("El Oro", "Los Ríos", "Santa Elena", "Santo Domingo", "Loja", "Esmeraldas", "Napo", "Galápagos"):
            # nombres que también son ciudad o palabra común: se exige "provincia de X" o solo X si no hay ciudad
            PROV_RX.append((re.compile(r"\b(provincia de |prefectura de(l)? )" + re.escape(norm(p)) + r"\b"), p + "|"))
        else:
            PROV_RX.append((re.compile(r"\b" + re.escape(norm(p)) + r"\b"), p + "|"))

def detect_geo(text_n, default=""):
    for rx, g in CITY_RX:
        if rx.search(text_n):
            return g
    for rx, g in PROV_RX:
        if rx.search(text_n):
            return g
    return default

_KW_RX = {}
def _kw(w):
    if w not in _KW_RX:
        _KW_RX[w] = re.compile(r"\b" + re.escape(w.strip()))  # la palabra clave debe iniciar una palabra
    return _KW_RX[w]

def classify(text_n, table, default):
    best, score = default, 0
    for k, kws in table.items():
        s = sum(1 for w in kws if _kw(w).search(text_n))
        if s > score:
            best, score = k, s
    return best

FRASES_D = {norm(f): f for f in C.FRASES}
FRASES_N = sorted(FRASES_D, key=len, reverse=True)
MEDIOS_N = set(norm(m) for m in C.MEDIOS)
STOP = set(norm(w) for w in C.STOPWORDS)
PROPER = set()
for _qs in C.SECTOR_QUERIES.values():
    for _q in _qs:
        PROPER.update(norm(w) for w in re.findall(r"[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+", _q))
PROPER.update(norm(w) for c in C.CIUDADES for w in c[0].split())
PROPER.update(["noboa", "cynthia", "viteri", "pabel", "aquiles", "crecos", "supermaxi", "megamaxi", "temu", "shein"])
WORD = re.compile(r"[a-záéíóúñü0-9][a-záéíóúñü0-9\-\.%]*", re.I)

def clean_title(t):
    t = re.sub(r"\s+[-–|]\s+[^-–|]{2,40}$", "", t.strip())  # quita " - Medio"
    return t

NOISE = re.compile(r"(fyp|parati|viral|tiktok|capcut|livehighlight|foryou|xyz|flyp|trend|reels?$|^(.)\2+$)")
REPEAT = re.compile(r"(.)\1{3,}")
COMPACT = {norm(f).replace(" ", ""): f for f in C.FRASES if " " in f}

def _hashtag(h):
    hn = norm(h)
    for k in sorted(COMPACT, key=len, reverse=True):
        if hn.startswith(k):
            return COMPACT[k] + " " + h[len(k):]
    return h

def terms_of(text):
    """Devuelve dict norm -> forma visible. Frases + palabras + bigramas útiles."""
    out = {}
    text = re.sub(r"(https?://|www\.)\S+", " ", text)
    text = re.sub(r"#(\w+)", lambda m: " " + _hashtag(m.group(1)) + " ", text)  # #blackfridayecuador -> Black Friday ecuador
    n = norm(text)
    for f in FRASES_N:
        if re.search(r"\b" + re.escape(f) + r"\b", n):
            out[f] = FRASES_D[f]
            n = re.sub(r"\b" + re.escape(f) + r"\b", " | ", n)
    toks = []
    for m in WORD.finditer(text):
        w = m.group(0).strip(".-")
        wn = norm(w)
        if not wn:
            continue
        toks.append((w, wn, m.start(), m.end()))
    # palabras
    seq = []
    for w, wn, a0, a1 in toks:
        bad = (wn in STOP or len(wn) < 3 or len(wn) > 24 or wn.isdigit() or wn in MEDIOS_N or re.fullmatch(r"[\d\.,%\-]+", wn)
               or NOISE.search(wn) or REPEAT.search(wn) or any(wn in f.split() for f in out if " " in f))
        seq.append(None if bad else (w, wn, a0, a1))
        if not bad and not any(wn in f.split() for f in out):
            if a0 == 0 and len(w) > 1 and w[1:].islower() and wn not in PROPER:
                w = "\x00" + w  # inicio de titular: mayúscula dudosa (prioridad baja)
            if wn not in out or out[wn].startswith("\x00"):
                out[wn] = w
    # bigramas de nombres propios (dos palabras seguidas con mayúscula: "Cynthia Viteri", "Gran Akí")
    for a, b in zip(seq, seq[1:]):
        if a and b and a[0][:1].isupper() and b[0][:1].isupper() and not text[a[3]:b[2]].strip():
            k = a[1] + " " + b[1]
            out[k] = a[0] + " " + b[0]
    return out

# ---------- estado ----------
os.makedirs(DAYS, exist_ok=True)
def load(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d

SEEN_P = os.path.join(DATA, "seen.json")
DISP_P = os.path.join(DATA, "display.json")
seen = load(SEEN_P, {})
disp = load(DISP_P, {})
day_cache = {}

def day_file(d):
    if d not in day_cache:
        raw = load(os.path.join(DAYS, d + ".json"), None)
        agg = {}
        if raw:
            meds = raw.get("medios") or []
            for r in raw["rows"]:
                md = meds[r[6]] if len(r) > 6 and r[6] < len(meds) else ""
                agg[(raw["terms"][r[0]], r[1], r[2], r[3], r[4], md)] = r[5]
        day_cache[d] = agg
    return day_cache[d]

COUNT = {"items": 0, "nuevos": 0}

def add_item(uid, title, when, red, sector=None, geo_default="", weight=1, extra_text="", whole_term=None, dedupe=True, medio=""):
    COUNT["items"] += 1
    if not title:
        return
    key = red + ":" + hashlib.md5(uid.encode()).hexdigest()[:16]
    if dedupe and key in seen:
        return
    d = when.astimezone(EC).date() if when else NOW.date()
    if (NOW.date() - d).days > 10 or d > NOW.date():
        return
    if dedupe:
        seen[key] = d.isoformat()
    COUNT["nuevos"] += 1
    text = title + " " + extra_text
    tn = norm(text)
    sec = sector or classify(tn, C.SECTOR_KW, "Tendencias generales" if red == "Google Trends" else "Consumidor y economía")
    tema = classify(tn, C.TEMA_KW, "Otros")
    geo = detect_geo(tn, geo_default)
    terms = {norm(whole_term): whole_term} if whole_term else terms_of(title)
    agg = day_file(d.isoformat())
    si, ti, ri, gi = C.SECTORS.index(sec), C.TEMAS.index(tema), C.REDES.index(red), GEO_IDX.get(geo, 0)
    for tn_, shown in terms.items():
        low = shown.startswith("\x00")
        shown = shown.lstrip("\x00")
        if tn_ not in disp or (disp[tn_][1] == 0 and not low):
            disp[tn_] = [shown if not low else shown[:1].lower() + shown[1:], 0 if low else 1]
        k = (tn_, si, ti, ri, gi, (medio or "")[:60])
        agg[k] = agg.get(k, 0) + weight

# ---------- fuentes ----------
def gnews(q, sector=None, geo_default=""):
    # palabra que debe aparecer en el titular para aceptar el negocio de la búsqueda
    must = [norm(w) for w in re.findall(r"[\wáéíóúñÁÉÍÓÚÑ]+", q) if norm(w) not in ("ecuador", "almacenes", "corporacion", "motos")]
    must = [w[:-1] if len(w) > 5 and w.endswith("s") else w for w in must]
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q + " when:7d", "hl": "es-419", "gl": "EC", "ceid": "EC:es-419"})
    return parse_gn(get(url), sector, geo_default, must)

def parse_gn(raw, sector=None, geo_default="", must=()):
    if not raw:
        return 0
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return 0
    n = 0
    for it in root.iter("item"):
        title = clean_title(it.findtext("title") or "")
        link = it.findtext("guid") or it.findtext("link") or title
        try:
            when = parsedate_to_datetime(it.findtext("pubDate"))
        except Exception:
            when = None
        tn = norm(title)
        sec = sector if sector and all(w in tn for w in must) else None
        if geo_default and not any(norm(x) in tn for x in geo_default.split("|") if x):
            continue  # la búsqueda de la ciudad trajo algo que no la menciona
        add_item(link, title, when, "Noticias", sec, geo_default, medio=(it.findtext("source") or "Google Noticias").strip())
        n += 1
    return n

def gtrends():
    raw = get("https://trends.google.com/trending/rss?geo=EC")
    if not raw:
        return 0
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return 0
    ns = {"ht": "https://trends.google.com/trending/rss"}
    n = 0
    for it in root.iter("item"):
        term = (it.findtext("title") or "").strip()
        traffic = it.findtext("ht:approx_traffic", default="", namespaces=ns) or ""
        num = int(re.sub(r"\D", "", traffic) or 100)
        weight = max(1, round(math.log10(max(num, 10)) * 3 - 5))  # 200+≈2, 2000+≈5, 20000+≈8
        news = " ".join((x.findtext("ht:news_item_title", default="", namespaces=ns) or "")
                        for x in it.findall("ht:news_item", ns))
        try:
            when = parsedate_to_datetime(it.findtext("pubDate"))
        except Exception:
            when = NOW
        add_item("gt:" + norm(term) + ":" + (when or NOW).strftime("%Y%m%d"), term, when, "Google Trends",
                 None, "", weight, extra_text=news, whole_term=term, medio="Google Trends")
        n += 1
    return n

def youtube():
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key or (NOW.hour not in (7, 8, 19, 20) and not FIXTURES):
        return 0
    after = (NOW - timedelta(days=3)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    n = 0
    for q in C.YOUTUBE_QUERIES:
        url = "https://www.googleapis.com/youtube/v3/search?" + urllib.parse.urlencode({
            "part": "snippet", "q": q, "type": "video", "regionCode": "EC", "relevanceLanguage": "es",
            "maxResults": 25, "publishedAfter": after, "key": key})
        raw = get(url)
        if not raw:
            continue
        for v in json.loads(raw).get("items", []):
            sn = v.get("snippet", {})
            when = datetime.fromisoformat(sn.get("publishedAt", "").replace("Z", "+00:00")) if sn.get("publishedAt") else None
            add_item(v.get("id", {}).get("videoId", sn.get("title", "")), sn.get("title", ""), when, "YouTube",
                     extra_text=sn.get("description", "")[:200], medio=sn.get("channelTitle", "YouTube"))
            n += 1
    return n

def reddit():
    n = 0
    for sub in C.REDDIT_SUBS:
        raw = get(f"https://www.reddit.com/r/{sub}/new.json?limit=100")
        if not raw:
            continue
        try:
            posts = json.loads(raw)["data"]["children"]
        except Exception:
            continue
        geo = {"Guayaquil": "Guayas|Guayaquil", "Quito": "Pichincha|Quito", "Cuenca": "Azuay|Cuenca"}.get(sub, "")
        for p in posts:
            d = p.get("data", {})
            when = datetime.fromtimestamp(d.get("created_utc", 0), timezone.utc)
            add_item(d.get("id", ""), d.get("title", ""), when, "Reddit", None, geo, medio="r/" + sub)
            n += 1
        time.sleep(2)
    return n

def x_api():
    tok = os.environ.get("X_BEARER_TOKEN")
    if not tok:
        return 0
    n = 0
    for q in C.X_QUERIES:
        url = "https://api.twitter.com/2/tweets/search/recent?" + urllib.parse.urlencode(
            {"query": q + " -is:retweet", "max_results": 100, "tweet.fields": "created_at"})
        raw = get(url, {"Authorization": "Bearer " + tok})
        if not raw:
            continue
        for t in json.loads(raw).get("data", []):
            when = datetime.fromisoformat(t["created_at"].replace("Z", "+00:00"))
            add_item(t["id"], t.get("text", ""), when, "X", medio="X")
            n += 1
    return n

def meta_ads():
    """Biblioteca de Anuncios de Meta (gratis, requiere META_TOKEN). En Ecuador la API solo trae
    anuncios de política, elecciones y temas sociales; los anuncios comerciales no salen por la API."""
    tok = os.environ.get("META_TOKEN")
    if not tok:
        return 0
    ver = os.environ.get("META_API_VERSION", "v26.0")
    since = (NOW - timedelta(days=7)).strftime("%Y-%m-%d")
    n = 0
    for q in C.META_QUERIES:
        url = f"https://graph.facebook.com/{ver}/ads_archive?" + urllib.parse.urlencode({
            "search_terms": q, "ad_reached_countries": '["EC"]', "ad_type": "POLITICAL_AND_ISSUE_ADS",
            "ad_active_status": "ALL", "ad_delivery_date_min": since, "limit": 100,
            "fields": "id,page_name,ad_creative_bodies,ad_creative_link_titles,ad_delivery_start_time,delivery_by_region",
            "access_token": tok})
        raw = get(url)
        if not raw:
            continue
        try:
            items = json.loads(raw).get("data", [])
        except Exception:
            continue
        for a in items:
            body = " ".join((a.get("ad_creative_link_titles") or []) + (a.get("ad_creative_bodies") or [])[:1])[:400]
            regs = sorted(a.get("delivery_by_region") or [], key=lambda r: -float(r.get("percentage", 0) or 0))
            geo = ""
            if regs:
                rn = norm(regs[0].get("region", ""))
                geo = next((p + "|" for reg in C.REGIONES.values() for p in reg if norm(p) in rn), "")
            try:
                when = datetime.fromisoformat(a.get("ad_delivery_start_time", "")[:10]).replace(tzinfo=EC)
            except Exception:
                when = NOW
            if when < NOW - timedelta(days=7):
                when = NOW  # anuncio que sigue activo: cuenta en el día en que se lo ve
            add_item(a.get("id", body) + when.strftime("%Y%m%d"), body, when, "Anuncios Meta (política)",
                     "Política y gobierno", geo, extra_text=a.get("page_name", ""), medio=a.get("page_name", "Meta"))
            n += 1
        if not FIXTURES: time.sleep(1)
    return n

GEO_ALL = [(re.compile(r"\b" + re.escape(norm(c[0])) + r"\b"), c[1] + "|" + c[0]) for c in C.CIUDADES]

def geo_agencia(txt):
    """'JAPON MACHALA' -> 'El Oro|Machala'. En nombres de agencia sí se aceptan ciudades ambiguas (Milagro, Playas)."""
    tn = norm(txt or "")
    for rx, g in GEO_ALL:
        if rx.search(tn):
            return g
    for rx, g in PROV_RX:
        if rx.search(tn):
            return g
    return ""

def views_weight(v):
    try:
        return 1 + round(math.log10(1 + int(v or 0)))   # 0 vistas = 1, ~1.000 = 4, ~100.000 = 6
    except Exception:
        return 1

def sapo():
    """Posts de TikTok de los vendedores (Cresa y competencia) que SAPO ya recolecta cada hora.
    Los últimos 10 días se recuentan en cada corrida para usar las vistas actualizadas."""
    rs, rd = get(C.SAPO_RAW + "social.json"), get(C.SAPO_RAW + "data.json")
    if not rs or not rd:
        return 0
    try:
        social = json.loads(rs); vend = {v["usuario"]: v for v in json.loads(rd).get("vendedores", [])}
    except Exception:
        return 0
    s_own, s_comp = C.SECTORS.index("Vendedores Cresa (TikTok)"), C.SECTORS.index("Vendedores de la competencia (TikTok)")
    for k in range(11):
        agg = day_file((NOW.date() - timedelta(days=k)).isoformat())
        for key in [x for x in agg if x[1] in (s_own, s_comp)]:
            del agg[key]
    n = 0
    for pid, p in (social.get("posts") or {}).items():
        v = vend.get(p.get("usuario"))
        if not v or not p.get("creado") or not p.get("desc"):
            continue
        when = datetime.fromtimestamp(p["creado"] / 1000, timezone.utc)
        if when < NOW - timedelta(days=10):
            continue
        red = "Instagram" if v.get("plataforma") == "instagram" else "TikTok"
        sec = "Vendedores de la competencia (TikTok)" if v.get("tipo") == "competencia" else "Vendedores Cresa (TikTok)"
        add_item("sapo:" + pid, p["desc"], when, red, sec, geo_agencia(v.get("agencia")),
                 views_weight(p.get("vistas")), dedupe=False, medio="@%s (%s)" % (p.get("usuario"), v.get("cadena") or "TikTok"))
        n += 1
    return n

def leer_cuentas():
    p = os.path.join(ROOT, "cuentas.csv")
    if not os.path.exists(p):
        return []
    import csv
    filas = [l for l in open(p, encoding="utf-8") if l.strip() and not l.lstrip().startswith("#")]
    return [r for r in csv.DictReader(filas) if (r.get("usuario") or "").strip()]

def geo_ciudad(txt):
    if not txt:
        return ""
    return geo_agencia(txt)

def tiktok_cuentas():
    """Cuentas oficiales (marcas, cadenas, medios, políticos) de cuentas.csv: lee sus videos recientes
    desde la página pública de inserción de TikTok, igual que SAPO."""
    n = 0
    for r in leer_cuentas():
        if (r.get("plataforma") or "tiktok").strip().lower() != "tiktok":
            continue
        u = r["usuario"].strip().lstrip("@")
        raw = get("https://www.tiktok.com/embed/@" + urllib.parse.quote(u), {"Referer": "https://www.tiktok.com/",
                  "Accept-Language": "es-ES,es;q=0.9"})
        if not raw:
            continue
        m = re.search(rb'<script id="__FRONTITY_CONNECT_STATE__"[^>]*>(.*?)</script>', raw, re.S)
        if not m:
            continue
        try:
            src = json.loads(m.group(1)).get("source", {}).get("data", {})
        except Exception:
            continue
        neg = (r.get("negocio") or "").strip()
        sec = neg if neg in C.SECTORS else None
        for dat in src.values():
            for v in dat.get("videoList") or []:
                vid = str(v.get("id") or "")
                if not vid.isdigit():
                    continue
                when = datetime.fromtimestamp(int(vid) >> 32, timezone.utc)  # el id de TikTok trae la fecha
                add_item("tt:" + vid, v.get("desc") or "", when, "TikTok", sec or "Cuentas de marcas y medios",
                         geo_ciudad(r.get("ciudad")), extra_text=neg, medio="@" + u)
                n += 1
        if not FIXTURES: time.sleep(1.5)
    return n

def instagram_cuentas():
    """Cuentas de empresa o creador de Instagram de cuentas.csv, vía Business Discovery (API oficial de Meta).
    Usa el mismo secreto IG_TOKEN que SAPO. Las cuentas personales no se pueden leer."""
    tok = os.environ.get("IG_TOKEN", "").strip()
    cuentas = [r for r in leer_cuentas() if (r.get("plataforma") or "").strip().lower() == "instagram"]
    if not tok or not cuentas:
        return 0
    base_url = "https://graph.facebook.com/v21.0/"
    raw = get(base_url + "me/accounts?" + urllib.parse.urlencode(
        {"fields": "instagram_business_account{id}", "limit": 100, "access_token": tok}))
    try:
        base = next(p["instagram_business_account"]["id"] for p in json.loads(raw)["data"] if p.get("instagram_business_account"))
    except Exception:
        log("  ! Instagram: el token no administra ninguna cuenta de empresa")
        return 0
    n = 0
    for r in cuentas:
        u = r["usuario"].strip().lstrip("@")
        f = "business_discovery.username(%s){media.limit(25){id,caption,timestamp,like_count,comments_count}}" % u
        raw = get(base_url + base + "?" + urllib.parse.urlencode({"fields": f, "access_token": tok}))
        if not raw:
            continue
        try:
            media = json.loads(raw)["business_discovery"]["media"]["data"]
        except Exception:
            continue
        neg = (r.get("negocio") or "").strip()
        for m in media:
            when = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
            add_item("ig:" + m["id"], m.get("caption") or "", when, "Instagram",
                     neg if neg in C.SECTORS else "Cuentas de marcas y medios", geo_ciudad(r.get("ciudad")),
                     extra_text=neg, medio="@%s (Instagram)" % u)
            n += 1
    return n

def post_json(url, body, timeout=300):
    if FIXTURES:
        return get(url)
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except Exception as e:
        log("  ! fallo", url.split("?")[0][:80], type(e).__name__, str(e)[:120])
        return None

def pick(d, *paths):
    """Primer valor no vacío entre varias rutas tipo 'a.b.c' (los actores de Apify cambian nombres de campos)."""
    for p in paths:
        cur = d
        for k in p.split("."):
            if isinstance(cur, list):
                cur = cur[0] if cur else None
            cur = cur.get(k) if isinstance(cur, dict) else None
            if cur is None:
                break
        if cur not in (None, "", []):
            return cur
    return None

def to_dt(x):
    if x is None:
        return None
    try:
        if isinstance(x, (int, float)) or str(x).isdigit():
            x = float(x); x = x / 1000 if x > 1e11 else x
            return datetime.fromtimestamp(x, timezone.utc)
        return datetime.fromisoformat(str(x).replace("Z", "+00:00")[:25])
    except Exception:
        return None

def apify_hoy():
    return FIXTURES or os.environ.get("APIFY_FORCE") or NOW.hour == C.APIFY_HORA

def apify_tiktok():
    """Búsqueda abierta en TikTok (no solo cuentas conocidas) con un actor de Apify. Plan gratis: USD 5 al mes."""
    tok = os.environ.get("APIFY_TOKEN")
    if not tok or not apify_hoy():
        return 0
    url = "https://api.apify.com/v2/acts/%s/run-sync-get-dataset-items?timeout=280&token=%s" % (C.APIFY_TIKTOK_ACTOR, tok)
    raw = post_json(url, C.APIFY_TIKTOK_INPUT)
    try:
        items = json.loads(raw) if raw else []
    except Exception:
        items = []
    n = 0
    for it in items if isinstance(items, list) else []:
        text = pick(it, "text", "desc", "description", "caption", "title") or ""
        when = to_dt(pick(it, "createTimeISO", "createTime", "create_time", "createdAt"))
        autor = pick(it, "authorMeta.name", "author.uniqueId", "authorMeta.uniqueId", "author", "username") or "TikTok"
        vid = str(pick(it, "id", "webVideoUrl", "url") or text[:60])
        add_item("ttg:" + vid, text, when, "TikTok", None, "", views_weight(pick(it, "playCount", "stats.playCount", "views")),
                 medio="@%s" % autor if isinstance(autor, str) else "TikTok")
        n += 1
    return n

def apify_meta_ads():
    """Anuncios COMERCIALES de la competencia en Ecuador desde la web de la Biblioteca de Anuncios, con un actor de Apify."""
    tok = os.environ.get("APIFY_TOKEN")
    if not tok or not apify_hoy():
        return 0
    urls = [{"url": "https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=EC&q=%s&search_type=keyword_unordered"
             % urllib.parse.quote(q)} for q in C.META_COMPETENCIA]
    body = dict(C.APIFY_META_INPUT, urls=urls)
    url = "https://api.apify.com/v2/acts/%s/run-sync-get-dataset-items?timeout=280&token=%s" % (C.APIFY_META_ACTOR, tok)
    raw = post_json(url, body)
    try:
        items = json.loads(raw) if raw else []
    except Exception:
        items = []
    n = 0
    for it in items if isinstance(items, list) else []:
        text = " ".join(str(x) for x in [pick(it, "snapshot.title", "title", "ad_creative_link_titles"),
                                          pick(it, "snapshot.body.text", "snapshot.body", "body", "ad_creative_bodies", "text")] if x)
        if not text.strip():
            continue
        when = to_dt(pick(it, "start_date", "startDate", "ad_delivery_start_time", "startDateFormatted")) or NOW
        if when < NOW - timedelta(days=7):
            when = NOW  # anuncio que sigue activo: cuenta en el día en que se lo ve
        page = pick(it, "page_name", "pageName", "snapshot.page_name", "advertiser") or "Meta"
        aid = str(pick(it, "ad_archive_id", "adArchiveID", "id") or text[:60])
        add_item("mad:" + aid + when.strftime("%Y%m%d"), text, when, "Anuncios Meta (comerciales)",
                 "Retail de electrodomésticos", "", medio=str(page))
        n += 1
    return n

def rss_medios():
    """Feeds RSS directos de medios nacionales y regionales: todo lo que publican, no solo lo que coincide con una búsqueda."""
    n = 0
    raw = get("https://news.google.com/rss?hl=es-419&gl=EC&ceid=EC:es-419")  # portada de Google Noticias Ecuador
    n += parse_gn(raw)
    for nombre, url, geo in C.MEDIOS_RSS:
        raw = get(url)
        if not raw:
            continue
        try:
            root = ET.fromstring(raw)
        except ET.ParseError:
            continue
        for it in list(root.iter("item"))[:60]:
            title = (it.findtext("title") or "").strip()
            try:
                when = parsedate_to_datetime(it.findtext("pubDate"))
            except Exception:
                when = None
            add_item(it.findtext("guid") or it.findtext("link") or title, title, when, "Noticias", None, geo, medio=nombre)
            n += 1
    return n

def paginas_propias():
    """Comentarios de clientes en las páginas de Facebook e Instagram que administra el token (Crecos, Orve, Japón...).
    API oficial de Meta, gratis. Requiere permisos pages_read_engagement, pages_read_user_content e instagram_manage_comments."""
    tok = os.environ.get("IG_TOKEN", "").strip()
    if not tok:
        return 0
    g = "https://graph.facebook.com/v21.0/"
    raw = get(g + "me/accounts?" + urllib.parse.urlencode({"fields": "id,name,access_token,instagram_business_account{id,username}", "limit": 100, "access_token": tok}))
    try:
        pages = json.loads(raw).get("data", []) if raw else []
    except Exception:
        pages = []
    since = int((NOW - timedelta(days=7)).timestamp())
    n = 0
    sec = "Comentarios de clientes (páginas Cresa)"
    for pg in pages:
        ptok = pg.get("access_token") or tok
        raw = get(g + pg["id"] + "/posts?" + urllib.parse.urlencode({
            "fields": "message,created_time,comments.limit(100){id,message,created_time}", "since": since, "limit": 50, "access_token": ptok}))
        try:
            posts = json.loads(raw).get("data", []) if raw else []
        except Exception:
            posts = []
        for p in posts:
            for c in (p.get("comments") or {}).get("data", []):
                add_item("fbc:" + c["id"], c.get("message", ""), to_dt(c.get("created_time", "").replace("+0000", "+00:00")),
                         "Facebook", sec, "", medio="%s (Facebook)" % pg.get("name", "Página"))
                n += 1
        ig = pg.get("instagram_business_account")
        if ig:
            raw = get(g + ig["id"] + "/media?" + urllib.parse.urlencode({
                "fields": "timestamp,comments.limit(100){id,text,timestamp}", "limit": 30, "access_token": ptok}))
            try:
                media = json.loads(raw).get("data", []) if raw else []
            except Exception:
                media = []
            for m in media:
                for c in (m.get("comments") or {}).get("data", []):
                    add_item("igc:" + c["id"], c.get("text", ""), to_dt(c.get("timestamp", "").replace("+0000", "+00:00")),
                             "Instagram", sec, "", medio="@%s (Instagram)" % ig.get("username", ""))
                    n += 1
    return n

def ig_hashtags():
    """Publicaciones públicas de Instagram por hashtag (#blackfridayecuador...). Requiere que la app de Meta tenga
    aprobada la función 'Instagram Public Content Access'; Instagram permite 30 hashtags distintos por semana."""
    tok = os.environ.get("IG_TOKEN", "").strip()
    if not tok or not C.IG_HASHTAGS:
        return 0
    g = "https://graph.facebook.com/v21.0/"
    raw = get(g + "me/accounts?" + urllib.parse.urlencode({"fields": "instagram_business_account{id}", "limit": 100, "access_token": tok}))
    try:
        base = next(p["instagram_business_account"]["id"] for p in json.loads(raw)["data"] if p.get("instagram_business_account"))
    except Exception:
        return 0
    n = 0
    for h in C.IG_HASHTAGS:
        raw = get(g + "ig_hashtag_search?" + urllib.parse.urlencode({"user_id": base, "q": h, "access_token": tok}))
        try:
            hid = json.loads(raw)["data"][0]["id"]
        except Exception:
            continue
        raw = get(g + hid + "/recent_media?" + urllib.parse.urlencode({"user_id": base, "fields": "id,caption,timestamp", "limit": 50, "access_token": tok}))
        try:
            media = json.loads(raw).get("data", [])
        except Exception:
            continue
        for m in media:
            add_item("igh:" + m["id"], m.get("caption") or "", to_dt((m.get("timestamp") or "").replace("+0000", "+00:00")),
                     "Instagram", None, "", medio="#" + h)
            n += 1
    return n

# ---------- ejecución ----------
def run():
    stats = {}
    for sec, qs in C.SECTOR_QUERIES.items():
        for q in qs:
            stats["gn:" + q] = gnews(q, sec)
            if not FIXTURES: time.sleep(1.2)
    for c in C.CIUDADES:
        stats["gn:" + c[0]] = gnews(f'"{c[0]}" Ecuador', None, c[1] + "|" + c[0])
        if not FIXTURES: time.sleep(1.2)
    stats["trends"] = gtrends()
    stats["youtube"] = youtube()
    stats["reddit"] = reddit()
    stats["x"] = x_api()
    stats["meta"] = meta_ads()
    stats["sapo"] = sapo()
    stats["tiktok"] = tiktok_cuentas()
    stats["instagram"] = instagram_cuentas()
    stats["medios_rss"] = rss_medios()
    stats["apify_tiktok"] = apify_tiktok()
    stats["apify_meta"] = apify_meta_ads()
    stats["paginas"] = paginas_propias()
    stats["ig_hashtags"] = ig_hashtags()
    return stats

def save():
    cutoff = (NOW.date() - timedelta(days=KEEP_DAYS)).isoformat()
    for f in os.listdir(DAYS):
        if f.endswith(".json") and f[:-5] < cutoff:
            os.remove(os.path.join(DAYS, f))
    for d, agg in day_cache.items():
        if not agg:
            continue
        old = (NOW.date() - datetime.fromisoformat(d).date()).days > 2
        tot = {}
        for (t, *_), v in agg.items():
            tot[t] = tot.get(t, 0) + v
        # en días cerrados se eliminan los términos que aparecieron una sola vez (ruido)
        keep = {k: v for k, v in agg.items() if not old or tot[k[0]] >= 2}
        terms = sorted({k[0] for k in keep})
        ti = {t: i for i, t in enumerate(terms)}
        meds = sorted({k[5] for k in keep})
        mi = {m: i for i, m in enumerate(meds)}
        rows = sorted([[ti[k[0]], k[1], k[2], k[3], k[4], v, mi[k[5]]] for k, v in keep.items()])
        with open(os.path.join(DAYS, d + ".json"), "w", encoding="utf-8") as f:
            json.dump({"date": d, "terms": [disp.get(t, [t])[0] for t in terms], "medios": meds, "rows": rows},
                      f, ensure_ascii=False, separators=(",", ":"))
    days = sorted(f[:-5] for f in os.listdir(DAYS) if f.endswith(".json"))
    lim = (NOW.date() - timedelta(days=14)).isoformat()
    json.dump({k: v for k, v in seen.items() if v >= lim}, open(SEEN_P, "w"), separators=(",", ":"))
    used = set()
    for d in days[-3:]:
        for t in load(os.path.join(DAYS, d + ".json"), {"terms": []})["terms"]:
            used.add(norm(t))
    json.dump({k: v for k, v in disp.items() if k in used or len(disp) < 40000}, open(DISP_P, "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    index = {"updated": NOW.isoformat(timespec="minutes"), "days": days,
             "dims": {"sector": C.SECTORS, "tema": C.TEMAS, "red": C.REDES, "geo": GEO, "regiones": C.REGIONES},
             "last_run": COUNT}
    json.dump(index, open(os.path.join(DATA, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

if __name__ == "__main__":
    s = run()
    save()
    log("Fuentes:", json.dumps({k: v for k, v in s.items() if not k.startswith("gn:")}),
        "| noticias:", sum(v for k, v in s.items() if k.startswith("gn:")), "| ítems nuevos:", COUNT["nuevos"])

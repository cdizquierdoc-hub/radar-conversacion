# -*- coding: utf-8 -*-
"""Configuración del Radar de Conversación. Edita aquí las búsquedas, ciudades y diccionarios.
Las listas SECTORS, TEMAS, REDES y GEO solo se deben AMPLIAR al final (los datos guardan índices)."""

SECTORS = ["Retail de electrodomésticos", "Marcas", "Motos", "E-commerce",
           "Supermercados", "Política y gobierno", "Consumidor y economía", "Tendencias generales",
           "Vendedores Cresa (TikTok)", "Vendedores de la competencia (TikTok)", "Cuentas de marcas y medios",
           "Comentarios de clientes (páginas Cresa)"]

TEMAS = ["Promociones", "Precios e impuestos", "Crédito y pagos", "Producto y lanzamientos",
         "Clima / El Niño", "Elecciones y política", "Seguridad", "Deportes", "Navidad",
         "Energía y servicios", "Otros"]

REDES = ["Noticias", "Google Trends", "YouTube", "Reddit", "X", "Anuncios Meta (política)", "TikTok", "Instagram", "Facebook", "Anuncios Meta (comerciales)"]

REGIONES = {
    "Costa": ["Guayas", "Manabí", "Los Ríos", "El Oro", "Santa Elena", "Esmeraldas", "Santo Domingo"],
    "Sierra": ["Pichincha", "Azuay", "Tungurahua", "Loja", "Chimborazo", "Imbabura", "Cotopaxi", "Cañar", "Bolívar", "Carchi"],
    "Amazonía": ["Orellana", "Sucumbíos", "Napo", "Pastaza", "Morona Santiago", "Zamora Chinchipe"],
    "Galápagos": ["Galápagos"],
}

# ciudad -> provincia. "ambigua": la palabra es común en español (Milagro, Playas...) y solo
# se asigna cuando la noticia vino de la búsqueda de esa ciudad.
CIUDADES = [
    ("Guayaquil", "Guayas"), ("Durán", "Guayas"), ("Daule", "Guayas"), ("Samborondón", "Guayas"),
    ("Milagro", "Guayas", "ambigua"), ("Playas", "Guayas", "ambigua"),
    ("Quito", "Pichincha"), ("Tumbaco", "Pichincha"),
    ("Cuenca", "Azuay"), ("Portoviejo", "Manabí"), ("Manta", "Manabí"), ("El Carmen", "Manabí", "ambigua"),
    ("Babahoyo", "Los Ríos"), ("Quevedo", "Los Ríos"), ("Vinces", "Los Ríos"), ("Ventanas", "Los Ríos", "ambigua"),
    ("Machala", "El Oro"), ("La Libertad", "Santa Elena", "ambigua"), ("Salinas", "Santa Elena"),
    ("Esmeraldas", "Esmeraldas"), ("Santo Domingo", "Santo Domingo"), ("Ambato", "Tungurahua"),
    ("Loja", "Loja"), ("Riobamba", "Chimborazo"), ("Ibarra", "Imbabura"), ("Latacunga", "Cotopaxi"),
    ("El Coca", "Orellana"), ("Lago Agrio", "Sucumbíos"), ("Tena", "Napo"), ("Puyo", "Pastaza"),
    ("Zamora", "Zamora Chinchipe"), ("Puerto Ayora", "Galápagos"),
]

def geo_list():
    """Lista estable de ubicaciones: '' = nacional, 'Provincia|' y 'Provincia|Ciudad'."""
    out = [""]
    for reg in REGIONES.values():
        for p in reg:
            out.append(p + "|")
    for c in CIUDADES:
        out.append(c[1] + "|" + c[0])
    return out

# Búsquedas en Google Noticias por negocio (se agrega when:7d automáticamente)
SECTOR_QUERIES = {
    "Retail de electrodomésticos": ["Artefacta", "Marcimex", "Comandato", "Almacenes Jaher", '"Almacenes España"',
        "Crecos Ecuador", '"Créditos Económicos"', '"Orve Hogar"', '"Almacenes Japón"', "Motozone Ecuador",
        "electrodomésticos Ecuador", "Asadelec"],
    "Marcas": ["Samsung Ecuador", "LG Ecuador", "Indurama", "Mabe Ecuador", "TCL Ecuador", "Xiaomi Ecuador",
        "Hisense Ecuador", "Electrolux Ecuador", "televisores Ecuador", "refrigeradoras Ecuador", "línea blanca Ecuador"],
    "Motos": ["motos Ecuador", "motocicletas Ecuador", "Shineray Ecuador", "Daytona motos Ecuador", "Aeade motos"],
    "E-commerce": ["comercio electrónico Ecuador", "Cyber Monday Ecuador", "Temu Ecuador", "compras en línea Ecuador",
        "Amazon Ecuador", "Shein Ecuador"],
    "Supermercados": ["Supermaxi", '"Mi Comisariato"', "Almacenes Tía Ecuador", "Coral Hipermercados",
        "supermercados Ecuador", "Corporación Favorita", '"Corporación El Rosado"'],
    "Política y gobierno": ["Daniel Noboa", "Asamblea Nacional Ecuador", "CNE Ecuador", "elecciones Ecuador",
        "alcalde Guayaquil", "alcalde Quito", "Gobierno Ecuador"],
    "Consumidor y economía": ["consumo Ecuador", "precios Ecuador", "inflación Ecuador", "SRI Ecuador",
        "IVA Ecuador", "fenómeno El Niño Ecuador", "crédito de consumo Ecuador"],
}

# Búsquedas de YouTube (solo si hay YOUTUBE_API_KEY; ~100 unidades c/u, se corren 2 veces al día)
YOUTUBE_QUERIES = ["electrodomésticos Ecuador", "Black Friday Ecuador", "motos Ecuador", "ofertas Ecuador",
                   "Artefacta", "Comandato", "Marcimex", "Crecos", "noticias Ecuador hoy", "Guayaquil hoy",
                   "Quito hoy", "unboxing Ecuador", "Temu Ecuador", "Supermaxi", "Noboa"]

REDDIT_SUBS = ["ecuador", "Guayaquil", "Quito", "Cuenca"]

X_QUERIES = ["(electrodomésticos OR Artefacta OR Comandato OR Marcimex OR Crecos) lang:es",
             "(Ecuador) (oferta OR descuento OR precio) lang:es"]

# Meta Ad Library API: en Ecuador solo devuelve anuncios de política, elecciones y temas sociales
META_QUERIES = ["Ecuador", "Guayaquil", "Quito", "Cuenca", "alcalde", "prefecto", "Noboa", "ADN",
                "Revolución Ciudadana", "elecciones", "consulta", "IESS", "seguridad", "El Niño", "empleo"]

# Palabras/frases que se cuentan como una sola unidad
FRASES = ["Black Friday", "Viernes Negro", "Cyber Monday", "Cyber Day", "El Niño", "décimo tercer sueldo",
    "décimo tercero", "décimo cuarto", "Mi Comisariato", "Almacenes España", "Almacenes Japón", "Orve Hogar",
    "Créditos Económicos", "Daniel Noboa", "air fryer", "Smart TV", "línea blanca", "Mercado Libre",
    "Asamblea Nacional", "Corte Constitucional", "consulta popular", "La Tri", "Barcelona SC", "Liga de Quito",
    "Año Nuevo", "fin de año", "comercio electrónico", "compras en línea", "tarjeta de crédito", "cortes de luz",
    "Santo Domingo", "La Libertad", "Lago Agrio", "El Coca", "El Carmen", "Puerto Ayora", "Los Ríos", "El Oro",
    "Santa Elena", "Copa Ecuador", "inteligencia artificial", "Corporación Favorita", "El Rosado",
    "Coral Hipermercados", "Gran Akí", "salario básico", "canasta básica", "sin entrada", "crédito directo",
    "cuotas sin intereses", "envío gratis", "pan de pascua", "bomba de agua", "Revolución Ciudadana"]

# Diccionarios de clasificación (raíces en minúscula sin tildes)
SECTOR_KW = {
    "Retail de electrodomésticos": ["artefacta", "marcimex", "comandato", "jaher", "crecos", "creditos economicos",
        "orve", "almacenes japon", "motozone", "almacenes espana", "electrodomestic", "asadelec", "pycca", "la ganga"],
    "Marcas": ["samsung", "indurama", "mabe", "tcl", "xiaomi", "hisense", "motorola", "oster", "electrolux",
        "whirlpool", "iphone", "apple", "huawei", "honor", "sony", "panasonic", "smc"],
    "Motos": ["moto", "shineray", "daytona", "tuko", "aeade", "ranger", "thunder"],
    "E-commerce": ["temu", "shein", "amazon", "cyber monday", "cyber day", "comercio electronico", "compras en linea",
        "courier", "tipti", "mercado libre", "tienda en linea", "online"],
    "Supermercados": ["supermaxi", "megamaxi", "comisariato", "almacenes tia", "coral", "aki", "supermercado",
        "hipermarket", "favorita", "rosado"],
    "Política y gobierno": ["noboa", "asamblea", "cne", "alcald", "prefect", "eleccion", "ministr", "gobierno",
        "presidente", "correis", "revolucion ciudadana", "adn", "pachakutik", "concejal", "cpccs"],
    "Consumidor y economía": ["precio", "inflacion", "iva", "sri", "impuesto", "consumo", "sueldo", "salario",
        "decimo", "economia", "banco", "credito", "fmi"],
}

TEMA_KW = {
    "Promociones": ["descuento", "oferta", "black friday", "viernes negro", "cyber", "promo", "rebaja", "2x1",
        "liquidacion", "outlet", "sorteo", "gratis", "remate"],
    "Precios e impuestos": ["precio", "iva", "inflacion", "impuesto", "arancel", "sri", "tarifa", "canasta", "costo",
        "sueldo", "salario", "decimo", "fmi", "subsidio"],
    "Crédito y pagos": ["credito", "cuota", "tarjeta", "financ", "prestamo", "deuda", "banco", "pago", "intereses"],
    "Producto y lanzamientos": ["lanza", "nuevo", "nueva", "modelo", "televisor", "refrigerador", "cocina", "lavadora",
        "celular", "smartphone", "moto", "air fryer", "inaugura", "apertura", "tienda"],
    "Clima / El Niño": ["el nino", "lluvia", "inundac", "inamhi", "invierno", "aguaje", "desborda", "deslave", "erfen", "clima"],
    "Elecciones y política": ["eleccion", "cne", "alcald", "prefect", "asamblea", "noboa", "candidat", "voto",
        "escrutinio", "ley ", "consulta", "correis", "politic"],
    "Seguridad": ["robo", "asesin", "crimen", "policia", "extorsion", "secuestro", "balacera", "muert", "detenid",
        "carcel", "narco", "violencia"],
    "Deportes": ["la tri", "mundial", "barcelona", "emelec", "liga de quito", "independiente del valle", "gol",
        "partido", "futbol", "copa"],
    "Navidad": ["navidad", "navide", "regalo", "juguete", "fin de ano", "ano nuevo", "pavo", "pan de pascua", "papa noel"],
    "Energía y servicios": ["luz", "apagon", "corte", "cnel", "agua potable", "energia", "electricidad", "gasolina", "combustible"],
}

STOPWORDS = set("""a al algo algunas algunos ante antes aqui asi aun aunque bajo bien cada casi como con contra cual
cuales cuando cuanto de del desde donde dos e el ella ellas ellos en entre era es esa esas ese eso esos esta estan
estas este esto estos fue fueron gran ha han hasta hay la las le les lo los mas me mi mientras muy nada ni no nos o
otra otras otro otros para pero poco por porque que quien quienes se sea segun ser si sin sobre su sus tambien tan
tanto te tiene tienen todo todos tras tu un una uno unos y ya yo hoy ayer manana dice dijo esta este segun cuales
nuevo nueva nuevos nuevas puede pueden hace hacen tras sera seran son esta estan sido hacia via mil millones
lunes martes miercoles jueves viernes sabado domingo enero febrero marzo abril mayo junio julio agosto septiembre
octubre noviembre diciembre ecuador ecuatoriano ecuatoriana ecuatorianos pais anos ano dia dias vez veces horas hora
noticias noticia video videos fotos asi cual cuales usd dolares tambien ahora tres cuatro cinco seis siete ocho
nueve diez primer primera primeros segundo ultimo ultima ultimos mejor mejores mayor menor parte cada sus nuestros
the and for with from you your this that are was have will what como hace todo todas quien conoce conozca vea mira
solo tus ven tenemos puedes nuestras nuestro nuestra nuestros esperamos aprovecha aprovechen encuentra encuentras corre corran visitanos visita escribenos llama info whatsapp link perfil sigueme siguenos fyp parati paratii viral viralvideo foryou foryoupage tiktok tiktokecuador xyzbca trending tendencia tendencias reels reel instagram live envivo durante gana ganan personas locales virtual ciudades provincias sabe sabia anuncia anuncian lanza lanzan lidera lideran crece crecen envia envian preparan prepara sigue siguen llega llegan busca buscan deja dejan afirma asegura revela revelan explica destaca piden pide reporta registra registran tendra tendran podria podrian seria aqui alli tiene tener tenia estos aquellos aquel aquella qué cómo cuál dónde cuándo por qué ver mas""".split())

# Medios que Google Noticias agrega al final del título (" - Primicias") y no deben contarse
MEDIOS = ["primicias", "el universo", "expreso", "extra", "el comercio", "teleamazonas", "ecuavisa", "vistazo",
          "el mercurio", "la hora", "metro ecuador", "gk", "tc television", "radio pichincha", "pichincha comunicaciones",
          "el diario", "infobae", "swissinfo", "bloomberg linea", "forbes ecuador", "revista lideres", "edicion medica",
          "el telegrafo", "plan v", "eluniverso", "elcomercio", "msn", "yahoo", "dw", "cnn", "france 24", "bbc"]

# SAPO (monitor-lives-tiktok): el radar lee los posts de TikTok que SAPO ya recolecta de los vendedores
SAPO_RAW = "https://raw.githubusercontent.com/cdizquierdoc-hub/monitor-lives-tiktok/data/data/"

# Medios con RSS propio: (nombre, url, ubicación por defecto 'Provincia|' o 'Provincia|Ciudad')
MEDIOS_RSS = [
    ("El Mercurio (Cuenca)", "https://elmercurio.com.ec/feed/", "Azuay|Cuenca"),
    ("El Diario (Manabí)", "https://www.eldiario.ec/feed/", "Manabí|"),
    ("El Norte (Imbabura)", "https://www.elnorte.ec/feed/", "Imbabura|"),
    ("La Nación", "https://lanacion.com.ec/feed/", ""),
    ("Primicias", "https://www.primicias.ec/rss/feed.html", ""),
    ("El Universo", "https://www.eluniverso.com/arc/outboundfeeds/rss/?outputType=xml", ""),
    ("Expreso", "https://www.expreso.ec/rss/portada.xml", ""),
    ("Extra", "https://www.extra.ec/rss/portada.xml", ""),
    ("Diario Correo (El Oro)", "https://diariocorreo.com.ec/feed", "El Oro|"),
    ("La Prensa (Chimborazo)", "https://www.laprensa.com.ec/feed/", "Chimborazo|"),
]

# Apify (plan gratis: USD 5 de crédito al mes). Corre una vez al día a esta hora de Ecuador.
APIFY_HORA = 7
APIFY_TIKTOK_ACTOR = "clockworks~tiktok-scraper"
APIFY_TIKTOK_INPUT = {
    "hashtags": ["ecuador", "guayaquil", "quito", "blackfridayecuador", "ofertasecuador", "electrodomesticos"],
    "searchQueries": ["ofertas ecuador", "electrodomésticos ecuador", "motos ecuador"],
    "resultsPerPage": 25, "shouldDownloadVideos": False, "shouldDownloadCovers": False,
}
APIFY_META_ACTOR = "curious_coder~facebook-ads-library-scraper"
APIFY_META_INPUT = {"count": 40, "scrapeAdDetails": False}
META_COMPETENCIA = ["Artefacta", "Marcimex", "Comandato", "Jaher", "Almacenes España", "Almacenes Al Precio",
                    "Crecos", "Orve Hogar", "Almacenes Japón", "Motozone"]

# Hashtags de Instagram (solo si la app de Meta tiene 'Instagram Public Content Access'; máx. 30 por semana)
IG_HASHTAGS = ["blackfridayecuador", "ofertasecuador", "guayaquil", "quito", "electrodomesticos"]

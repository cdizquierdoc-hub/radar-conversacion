# Radar de Conversación — Ecuador

Nube de palabras que se actualiza sola: de qué hablan los retailers de electrodomésticos, las marcas, los e-commerce, los supermercados, los políticos y los medios en Ecuador. Filtrable por período, negocio, tema, red, región, provincia y ciudad.

## Cómo funciona
- `scripts/update.py` corre cada 3 horas en GitHub Actions (`.github/workflows/actualizar.yml`), gratis.
- Toma los videos de TikTok de los vendedores (Cresa y competencia) que ya recolecta SAPO (`monitor-lives-tiktok`, rama `data`) y los de las cuentas oficiales anotadas en `cuentas.csv`.
- Lee Google Noticias Ecuador (búsquedas por cadena, marca, supermercado, política y por ciudad), Google Trends Ecuador, Reddit y, si hay claves, YouTube y X.
- Guarda un archivo por día en `data/days/` (120 días de histórico) y `data/index.json`.
- `index.html` (GitHub Pages) lee esos archivos y se refresca sola cada 10 minutos.

## Puesta en marcha (una sola vez)
1. Settings → Pages → Source: *Deploy from a branch*, rama `main`, carpeta `/ (root)`.
2. Settings → Actions → General → Workflow permissions: *Read and write permissions*.
3. Actions → "Actualizar radar" → *Run workflow* para la primera carga (2–4 minutos).
4. Opcional, YouTube gratis: crea una clave en Google Cloud Console (habilita "YouTube Data API v3") y guárdala en Settings → Secrets and variables → Actions como `YOUTUBE_API_KEY`.
5. Opcional, X (de pago): guarda el token como `X_BEARER_TOKEN`.
6. Instagram: copia el secreto `IG_TOKEN` de SAPO a este repositorio y anota cuentas de empresa o creador en `cuentas.csv`.
7. Opcional, Apify (plan gratis con USD 5 de crédito al mes): crea una cuenta en apify.com, copia tu API token y guárdalo como `APIFY_TOKEN`. Una vez al día suma búsquedas abiertas de TikTok (hashtags y palabras de `APIFY_TIKTOK_INPUT`) y los anuncios comerciales de la competencia en la Biblioteca de Anuncios de Meta. Los actores y cantidades se cambian en `scripts/config.py`.
8. Comentarios de clientes: si `IG_TOKEN` tiene los permisos `pages_read_engagement`, `pages_read_user_content` e `instagram_manage_comments`, el robot lee los comentarios en las páginas de Facebook e Instagram que administra.
9. Opcional, Meta Ad Library (gratis): confirma tu identidad en facebook.com/ID, crea una app en developers.facebook.com, genera un token de usuario de larga duración (dura ~60 días, hay que renovarlo) y guárdalo como `META_TOKEN`. En Ecuador la API solo trae anuncios de política, elecciones y temas sociales; los comerciales de la competencia se ven con los enlaces "Anuncios en Meta" de la página.

## Ajustes
Todo lo editable está en `scripts/config.py`: búsquedas por negocio, ciudades, frases que cuentan como un solo término, palabras a ignorar y los diccionarios que asignan negocio y tema.

TikTok, Instagram y Facebook no tienen una API pública gratuita para leer conversación; el detalle de cada palabra trae botones para abrir la búsqueda en vivo en esas redes.

GitHub pausa los workflows programados si el repositorio pasa 60 días sin actividad; los commits del robot cuentan como actividad, pero si alguna vez se pausa, se reactiva desde la pestaña Actions.

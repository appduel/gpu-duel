# GPU Duel v1.0

Comparador informativo de tarjetas gráficas con precios separados por país. La web estática consulta `prices.json` al abrirse y cuando detecta que vuelve la conexión. Si no puede descargar el catálogo, conserva los últimos datos guardados en el dispositivo.

## Países y monedas

- Perú: PEN
- México: MXN
- Argentina: ARS
- Brasil: BRL
- Chile: CLP

Las ofertas permanecen en la moneda publicada por la tienda. El actualizador no calcula conversiones. Softline y ACE Advance están excluidas.

## Actualización automática

El workflow de GitHub Actions corre diariamente y también puede iniciarse manualmente desde **Actions → GPU Duel prices and Pages → Run workflow**. Revisa las fichas individuales enlazadas en el catálogo. Solo cambia una oferta si encuentra en esa ficha un modelo y variante coincidentes, un precio estructurado y una moneda admitida. Cuando no puede verificarlo, conserva el precio y su fecha anteriores y anota el motivo en `price-audit.json`.

El comprobador no completa CAPTCHAs ni intenta superar bloqueos de tiendas. La modalidad de pago no se puede confirmar de forma uniforme con los metadatos de producto; el estado indica cuando ese dato no quedó verificado automáticamente.

## Publicación

En **Settings → Pages**, selecciona **GitHub Actions** como fuente. El workflow publicará `index.html`, `GPU-Duel-v1.0.html`, `prices.json` y `price-audit.json`.

Las copias HTML y APK descargadas son archivos estáticos: no reciben cambios de código automáticamente. La web publicada siempre consulta el catálogo central; para que una APK ya instalada obtenga precios en línea, debe haberse compilado con la versión que incluye la sincronización central.

https://cesarleo2906.github.io/gpu-duel/

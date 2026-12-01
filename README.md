# GPU Duel v1.0

Comparador informativo de tarjetas gráficas con precios separados por país. La web consulta `prices.json` al abrirse y cuando detecta que vuelve la conexión. Si no puede descargar el catálogo, conserva los últimos datos guardados en el dispositivo.

## Accesos

- Aplicación web: https://appduel.github.io/gpu-duel/
- Descargar APK para Android: https://appduel.github.io/gpu-duel/downloads/GPU-Duel.apk
- Código fuente: https://github.com/appduel/gpu-duel

La APK abre la versión publicada cuando hay internet y conserva una copia integrada para uso sin conexión. Los precios en línea se sincronizan con el catálogo publicado. Para cambios de código, instala la APK descargada nuevamente; las actualizaciones de la aplicación no se instalan solas.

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

En **Settings → Pages**, selecciona **GitHub Actions** como fuente. El workflow publica la web, los archivos del catálogo y la APK en el enlace de descarga permanente indicado arriba.

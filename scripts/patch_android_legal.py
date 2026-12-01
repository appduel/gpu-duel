from pathlib import Path
import re, sys
p = Path(sys.argv[1])
s = p.read_text(encoding='utf-8')
old_host = 'cesarleo2906.github.io'
new_host = 'appduel.github.io'
s = s.replace(old_host, new_host)
if 'https://appduel.github.io/gpu-duel/prices.json' not in s:
    raise SystemExit('No se encontró el catálogo de precios en el HTML para corregir el enlace')
notice = '''<details class="app-sources"><summary>Legales, fuentes y metodología</summary>
<h3>Aviso informativo y uso de marcas</h3>
<p>GPU Duel v1.0 es una herramienta desarrollada con fines informativos para facilitar la consulta y comparación de tarjetas gráficas, sus características, tecnologías, rendimiento y precios de referencia.</p>
<p>Las marcas, nombres comerciales y logotipos se utilizan para identificar los productos mencionados.</p>
<p>AMD y Radeon, así como sus nombres y logotipos, son marcas de sus respectivos titulares. Las demás marcas, imágenes, láminas y videos pertenecen a sus propietarios y conservan sus derechos correspondientes.</p>
<p>Los datos de rendimiento proceden de medios tecnológicos y documentación oficial, con enlaces a las fuentes correspondientes. Los resultados pueden variar según la configuración del equipo, los controladores, la versión del software y las condiciones de prueba.</p>
<p>Las diferencias de FPS se calculan únicamente cuando ambas GPU cuentan con resultados del mismo banco de pruebas, resolución y modo gráfico. La ausencia de resultados se indica con «—».</p>
<p>Los precios y la disponibilidad se consultan en publicaciones de tiendas autorizadas de Perú, México, Argentina, Brasil y Chile, indicando la fecha y modalidad de pago cuando están disponibles. Pueden cambiar después de la consulta. Antes de comprar, verifica el precio, el stock y las condiciones en la publicación original. Las conversiones de moneda son referenciales y pueden diferir del importe final cobrado.</p>
<footer>Fuentes: reseñas tecnológicas, documentación oficial de los fabricantes y enlaces directos a las tiendas incluidos en cada ficha.</footer>
</details>'''
s, n = re.subn(r'<details class="app-sources">[\s\S]*?</details>', lambda _: notice, s, count=1)
if n != 1: raise SystemExit('No se localizó el panel legal para preparar el modo offline')
p.write_text(s, encoding='utf-8')

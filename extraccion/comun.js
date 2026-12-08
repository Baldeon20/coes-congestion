// Utilidades comunes para los extractores del COES (se pegan en la consola del navegador, F12 > Consola,
// estando en una página del portal https://www.coes.org.pe/Portal/...).
// Leen Excel (.xlsx) sin librerías: un .xlsx es un ZIP, y DecompressionStream lo descomprime.
// Respetuoso: espera ≥ 1,1 s entre pedidos al portal.

const esperar = ms => new Promise(r => setTimeout(r, ms));
let ultimoPedido = 0;
async function pedir(url, opciones) {
  const w = 1100 - (Date.now() - ultimoPedido);
  if (w > 0) await esperar(w);
  ultimoPedido = Date.now();
  for (let intento = 0; intento < 5; intento++) {
    try { const r = await fetch(url, opciones); if (r.ok) return r; } catch (e) { /* reintenta */ }
    await esperar(2000 * (intento + 1));
  }
  throw new Error('Falló ' + url);
}

// Abre un .xlsx (ArrayBuffer) y devuelve sus archivos internos.
function abrirZip(arrayBuffer) {
  const buf = new Uint8Array(arrayBuffer), dv = new DataView(buf.buffer);
  let e = buf.length - 22; while (dv.getUint32(e, true) !== 0x06054b50) e--;
  const n = dv.getUint16(e + 10, true); let o = dv.getUint32(e + 16, true); const archivos = {};
  for (let i = 0; i < n; i++) {
    const metodo = dv.getUint16(o + 10, true), tam = dv.getUint32(o + 20, true), ln = dv.getUint16(o + 28, true),
      lx = dv.getUint16(o + 30, true), lc = dv.getUint16(o + 32, true), local = dv.getUint32(o + 42, true);
    archivos[new TextDecoder().decode(buf.slice(o + 46, o + 46 + ln))] = { metodo, tam, local, buf };
    o += 46 + ln + lx + lc;
  }
  return archivos;
}
async function leerArchivo(archivos, nombre) {
  const f = archivos[nombre], dv = new DataView(f.buf.buffer);
  const ini = f.local + 30 + dv.getUint16(f.local + 26, true) + dv.getUint16(f.local + 28, true);
  const datos = f.buf.slice(ini, ini + f.tam);
  if (f.metodo === 0) return new TextDecoder().decode(datos);
  return await new Response(new Blob([datos]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();
}
// Filas de una hoja: lista de pares [columna, valor] por fila.
async function filasHoja(archivos, nombreHoja) {
  const ss = archivos['xl/sharedStrings.xml'] ? [...(await leerArchivo(archivos, 'xl/sharedStrings.xml'))
    .matchAll(/<si>(.*?)<\/si>/gs)].map(m => m[1].replace(/<[^>]+>/g, '')) : [];
  const wb = await leerArchivo(archivos, 'xl/workbook.xml'), rels = await leerArchivo(archivos, 'xl/_rels/workbook.xml.rels');
  const hojas = [...wb.matchAll(/<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"/g)].map(m => [m[1], m[2]]);
  const h = hojas.find(x => x[0] === nombreHoja); if (!h) return null;
  const rel = rels.match(new RegExp('<Relationship [^>]*Id="' + h[1] + '"[^>]*/>'))[0];
  const ruta = 'xl/' + rel.match(/Target="([^"]+)"/)[1].replace(/^\/?xl\//, '');
  const xml = await leerArchivo(archivos, ruta);
  return [...xml.matchAll(/<row [^>]*r="(\d+)"[^>]*>(.*?)<\/row>/gs)].map(r =>
    [...r[2].matchAll(/<c r="([A-Z]+)\d+"([^>]*?)(?:\/>|>(.*?)<\/c>)/gs)].map(m => {
      const v = ((m[3] || '').match(/<v>(.*?)<\/v>/) || (m[3] || '').match(/<t[^>]*>(.*?)<\/t>/) || [])[1];
      return [m[1], /t="s"/.test(m[2]) ? ss[+v] : v];
    }).filter(x => x[1] !== undefined && x[1] !== ''));
}
// Lista una carpeta del explorador de archivos del portal (endpoint browser/vistadatos).
async function listarCarpeta(base, ruta) {
  const b = new URLSearchParams({ baseDirectory: base, url: ruta, indicador: 'S', initialLink: '', orderFolder: 'D' });
  const html = await (await pedir('/Portal/browser/vistadatos', { method: 'POST', body: b })).text();
  const d = new DOMParser().parseFromString(html, 'text/html');
  return [...d.querySelectorAll('tr[id],li[id]')].map(t => t.id.replace(ruta, ''));
}
const urlDescarga = ruta => '/Portal/browser/download?url=' + encodeURIComponent(ruta);
// Descarga un texto como archivo (Chrome/Edge lo guardan en Descargas).
function guardar(nombre, texto) {
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([texto], { type: 'text/csv' }));
  a.download = nombre; document.body.appendChild(a); a.click(); a.remove();
}
const csv = v => '"' + String(v ?? '').replace(/"/g, '""').replace(/\s+/g, ' ').trim() + '"';
const r2 = x => isNaN(x) ? '' : Math.round(x * 100) / 100;

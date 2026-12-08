// Extractor 3 — Eventos relevantes 2020 a la fecha (tabla + export Excel con la familia de equipo).
// Abrir https://www.coes.org.pe/Portal/Eventos/Relevantes , pegar comun.js y luego este archivo (~10 min).
// Descarga eventos_lista_2020_2026.csv y eventos_export_2020_2026.txt (mismos filtros que el repo powerbi-project).
(async () => {
  const FILTRO = { IdTipoEvento: '0', Version: 'N', Turno: '', IdTipoEmpresa: '0', IdEmpresa: '0', IdFamilia: '0', IndInterrupcion: '-1' };
  const L = ['tramo,pagina,pos,id,empresa,ubicacion,equipo,inicio,final,descripcion'], X = [];
  const p2 = n => String(n).padStart(2, '0'), hoy = new Date();
  for (let y = 2020; y <= hoy.getFullYear(); y++) for (let m = 1; m <= 12; m++) {
    if (new Date(y, m - 1, 1) > hoy) break;
    const fin = new Date(Math.min(new Date(y, m, 0), hoy)), tramo = y + '-' + p2(m);
    const f = { ...FILTRO, FechaInicio: `01/${p2(m)}/${y}`, FechaFin: `${p2(fin.getDate())}/${p2(m)}/${y}` };
    const pag = await (await pedir('/Portal/eventos/relevantes/paginado', { method: 'POST', body: new URLSearchParams(f) })).text();
    const n = +((pag.match(/hfNroPaginas[^>]*value="(\d+)"/) || [])[1] || 1);
    for (let p = 1; p <= n; p++) {
      const html = await (await pedir('/Portal/eventos/relevantes/lista', { method: 'POST', body: new URLSearchParams({ ...f, NroPagina: String(p) }) })).text();
      let pos = 0;
      for (const tr of new DOMParser().parseFromString(html, 'text/html').querySelectorAll('tbody tr')) {
        const td = tr.querySelectorAll('td'); if (td.length < 7) continue;
        const a = tr.querySelector('a[onclick],a'), id = ((a && (a.getAttribute('onclick') || a.getAttribute('href')) || '').match(/\d+/) || [''])[0];
        L.push([tramo, p, pos++, id, ...[1, 2, 3, 4, 5, 6].map(i => csv(td[i].innerText))].join(','));
      }
    }
    const A = abrirZip(await (await pedir('/Portal/eventos/relevantes/ExportarEvento?' + new URLSearchParams(f))).arrayBuffer());
    const hoja = Object.keys(A).find(k => /worksheets\/sheet1\.xml$/.test(k));
    const xml = await leerArchivo(A, hoja), ss = A['xl/sharedStrings.xml'] ? [...(await leerArchivo(A, 'xl/sharedStrings.xml')).matchAll(/<si>(.*?)<\/si>/gs)].map(m => m[1].replace(/<[^>]+>/g, '')) : [];
    for (const r of xml.matchAll(/<row [^>]*r="(\d+)"[^>]*>(.*?)<\/row>/gs))
      X.push(tramo + ',' + [...r[2].matchAll(/<c r="([A-Z]+)\d+"([^>]*?)(?:\/>|>(.*?)<\/c>)/gs)].map(m => {
        const v = ((m[3] || '').match(/<v>(.*?)<\/v>/) || (m[3] || '').match(/<t[^>]*>(.*?)<\/t>/) || [])[1];
        return m[1] + '=' + csv(/t="s"/.test(m[2]) ? ss[+v] : v); }).join('|'));
    console.log(tramo, n, 'páginas');
  }
  guardar('eventos_lista_2020_2026.csv', L.join('\n'));
  guardar('eventos_export_2020_2026.txt', X.join('\n'));
})();

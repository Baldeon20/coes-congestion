// Extractor 2 — Demanda por áreas (SEIN, Norte, Centro, Sur) cada 30 min y registro de congestiones, del IEOD diario.
// Abrir https://www.coes.org.pe/Portal/PostOperacion/Reportes/Ieod , pegar comun.js y luego este archivo (~1 h para 2020-2026).
// Descarga ieod_demanda_areas_30min.csv e ieod_congestiones.csv.
(async () => {
  const BASE = 'Post Operación/Reportes/IEOD/', DESDE = 2020, HASTA = new Date();
  const D = ['fecha,hora_txt,SEIN,NORTE,CENTRO,SUR'], G = ['fecha,fila,valores'], log = [];
  const colIdx = c => c.split('').reduce((a, ch) => a * 26 + ch.charCodeAt(0) - 64, 0);
  const bajar = async p => { const b = await (await pedir(urlDescarga(p))).arrayBuffer(); return b.byteLength > 1000 ? b : null; };
  let patron = 'Anexo1_Resumen_';   // 2020-2023: Anexo1_Resumen_DDMM.xlsx ; después: AnexoA_DDMM.xlsx
  for (let y = DESDE; y <= HASTA.getFullYear(); y++) {
    for (const mes of (await listarCarpeta(BASE, BASE + y + '/')).filter(x => x.endsWith('/')).reverse()) {
      const mm = mes.slice(0, 2), nd = new Date(y, +mm, 0).getDate();
      for (let d = 1; d <= nd; d++) {
        const dd = String(d).padStart(2, '0'), fecha = `${y}-${mm}-${dd}`; if (new Date(fecha) >= HASTA) break;
        const dir = BASE + y + '/' + mes + dd + '/', otro = patron === 'AnexoA_' ? 'Anexo1_Resumen_' : 'AnexoA_';
        let buf = await bajar(dir + patron + dd + mm + '.xlsx');
        if (!buf) { buf = await bajar(dir + otro + dd + mm + '.xlsx'); if (buf) patron = otro; }
        if (!buf) { log.push(fecha + ' sin anexo'); continue; }
        const A = abrirZip(buf);
        const dem = await filasHoja(A, 'DEMANDA_AREAS');
        if (dem) {
          const hi = dem.findIndex(r => r.some(c => /^SEIN$/i.test(String(c[1]).trim())) && r.some(c => /^NORTE$/i.test(String(c[1]).trim())));
          const mapa = {}; for (const [c, v] of dem[hi] || []) { const k = String(v).trim().toUpperCase(); if (!(k in mapa)) mapa[k] = c; }
          const primera = Math.min(...Object.values(mapa).map(colIdx));
          for (const r of dem.slice(hi + 1)) { if (!r.length || colIdx(r[0][0]) >= primera) continue; const o = Object.fromEntries(r);
            D.push([fecha, r[0][1], ...['SEIN', 'NORTE', 'CENTRO', 'SUR'].map(k => mapa[k] && o[mapa[k]] !== undefined ? r2(parseFloat(o[mapa[k]])) : '')].join(',')); }
        }
        const cg = await filasHoja(A, 'CONGESTION_SIST_TRANS');
        if (cg) { const hi = cg.findIndex(r => r.some(c => /UBICACI/i.test(c[1])));
          cg.slice(hi + 1).forEach((r, i) => { if (r.length >= 3) G.push([fecha, i, csv(r.map(([c, v]) => c + '=' + v).join(' | '))].join(',')); }); }
      }
      console.log(y, mes, 'ok');
    }
  }
  guardar('ieod_demanda_areas_30min.csv', D.join('\n'));
  guardar('ieod_congestiones.csv', G.join('\n'));
  guardar('ieod_meta.json', JSON.stringify({ log }));
})();

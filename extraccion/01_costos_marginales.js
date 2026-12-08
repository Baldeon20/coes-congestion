// Extractor 1 — Costos marginales revisados por barra (COES), 2020 a la fecha.
// Abrir https://www.coes.org.pe/Portal/mercadomayorista/costosmarginales/revisados , pegar comun.js y luego este archivo.
// Lee cada RptCostoMarginal_<Mes>.xlsx (hojas Cmg_Barra, Cmg_Ener, Cmg_Cong; una columna por barra, un valor cada 30 min)
// y descarga tres CSV: cmg_mensual_barra.csv, cmg_intervalo_sistema_v2.csv y cmg_intervalo_barras_clave.csv.
(async () => {
  const BASE = 'Operación/Costos Marginales CP/Revisados/';
  const CLAVE = ['SANTA ROSA 220','CHILCA 500','CHILCA REP 220','CARABAYLLO 220','CARAPONGO 220','HUANZA 220','HUAYUCACHI 220',
    'CAMPO ARMIÑO 220','POMACOCHA 220','SAN JUAN 220','INDEPENDENCIA 220','NAZCA NUEVA 220','MARCONA 220','PUNTA LOMITAS I',
    'SAN NICOLAS 13.8','SOCABAYA 220','MONTALVO 220','MOQUEGUA 220','PUNO 220','MACHUPICCHU 138','COTARUSE 220','TRUJILLO 220',
    'CHICLAYO 220','TALARA 220','AGUAYTIA 220','CAJAMARCA 220','PLANICIE 220','SAN GABAN 138','OROYA NUEVA 220','ICA 220'];
  // 1. inventario: el reporte final de cada mes (los nombres de carpeta cambian entre años)
  const inventario = {};
  const profundo = async (dir, d) => { let out = []; for (const x of await listarCarpeta(BASE, dir)) {
    if (x.endsWith('/')) { if (d > 0) out = out.concat(await profundo(dir + x, d - 1)); } else out.push(dir + x); } return out; };
  for (let y = 2020; y <= new Date().getFullYear(); y++) {
    for (const mes of (await listarCarpeta(BASE, BASE + y + '/')).filter(x => x.endsWith('/'))) {
      const rep = (await listarCarpeta(BASE, BASE + y + '/' + mes)).find(x => /Reporte/i.test(x)); if (!rep) continue;
      const xls = (await profundo(BASE + y + '/' + mes + rep, 2)).filter(f => /\.xls/i.test(f));
      const f = xls.find(f => /final/i.test(f)); if (f) inventario[y + '-' + mes.slice(0, 2)] = f;
    }
  }
  console.log('meses con reporte final:', Object.keys(inventario).length);
  // 2. procesar cada mes
  const M = ['anio_mes,barra,cmg_prom,ener_prom,cong_prom,cong_abs_prom,pct_int_cong,cmg_min,cmg_p95,cmg_max,n'];
  const S = ['anio_mes,fila,fecha_hora,cmg_ref_santa_rosa,cmg_prom,cmg_min,cmg_max,barra_cmg_max,n_barras,n_barras_cong,cong_abs_prom,cong_min,barra_cong_min,cong_max,barra_cong_max'];
  const K = ['anio_mes,fila,fecha_hora,barra,cmg,cong'];
  for (const k of Object.keys(inventario).sort()) {
    const A = abrirZip(await (await pedir(urlDescarga(inventario[k]))).arrayBuffer());
    const grid = async h => (await filasHoja(A, h)).map(f => Object.fromEntries(f));
    const T = await grid('Cmg_Barra'), E = await grid('Cmg_Ener'), C = await grid('Cmg_Cong'), cab = T[0];
    const tcol = Object.keys(cab).find(c => /MWh/i.test(cab[c] || '')) || 'A';          // columna de fecha y hora
    const cols = Object.keys(cab).filter(c => c !== tcol && c !== 'A' && cab[c]);
    const ref = cols.find(c => cab[c] === 'SANTA ROSA 220');
    const st = {}; cols.forEach(c => st[c] = { s: 0, e: 0, g: 0, ga: 0, nc: 0, n: 0, min: 1e9, max: -1e9, v: [] });
    for (let i = 1; i < T.length; i++) {
      const rt = T[i], re = E[i] || {}, rc = C[i] || {};
      let cs = 0, cn = 0, mn = 1e9, mx = -1e9, bmx = '', ncg = 0, ca = 0, cmin = 1e9, cmax = -1e9, bmin = '', bmax = '';
      for (const c of cols) {
        const t = parseFloat(rt[c]); if (isNaN(t)) continue;
        const e = parseFloat(re[c]), g = parseFloat(rc[c]), o = st[c];
        o.n++; o.s += t; o.v.push(t); if (!isNaN(e)) o.e += e;
        if (!isNaN(g)) { o.g += g; o.ga += Math.abs(g); if (Math.abs(g) > 0.01) { o.nc++; ncg++; } ca += Math.abs(g);
          if (g < cmin) { cmin = g; bmin = cab[c]; } if (g > cmax) { cmax = g; bmax = cab[c]; } }
        if (t < o.min) o.min = t; if (t > o.max) o.max = t; cs += t; cn++; if (t < mn) mn = t; if (t > mx) { mx = t; bmx = cab[c]; }
        if (CLAVE.includes(cab[c])) K.push([k, i, rt[tcol], csv(cab[c]), r2(t), r2(g)].join(','));
      }
      S.push([k, i, rt[tcol], ref ? r2(parseFloat(rt[ref])) : '', r2(cs / cn), r2(mn), r2(mx), csv(bmx), cn, ncg, r2(ca / cn),
        r2(cmin), csv(bmin), r2(cmax), csv(bmax)].join(','));
    }
    for (const c of cols) { const o = st[c]; if (!o.n) continue; o.v.sort((a, b) => a - b);
      M.push([k, csv(cab[c]), r2(o.s / o.n), r2(o.e / o.n), r2(o.g / o.n), r2(o.ga / o.n), r2(o.nc / o.n * 100), r2(o.min),
        r2(o.v[Math.floor(0.95 * (o.v.length - 1))]), r2(o.max), o.n].join(',')); }
    console.log(k, 'ok');
  }
  guardar('cmg_mensual_barra.csv', M.join('\n'));
  guardar('cmg_intervalo_sistema_v2.csv', S.join('\n'));
  guardar('cmg_intervalo_barras_clave.csv', K.join('\n'));
  guardar('cmg_meta.json', JSON.stringify({ inventario }));
})();

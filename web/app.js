/* Atalaia: página única, sem framework. Os dados vêm de /dados (JSON gerado pela estação PU2TQF). */
'use strict';
const DADOS = new URLSearchParams(location.search).get('dados') || '/dados';
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const classe = n => 'n-' + String(n || 'baixo').replace(' ', '-');
const fmt = (n, d = 0) => n == null ? '–' : Number(n).toLocaleString('pt-BR', {maximumFractionDigits: d, minimumFractionDigits: d});
const hora = iso => iso ? new Date(iso).toLocaleString('pt-BR', {timeZone: 'America/Sao_Paulo', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'}) : '–';
async function pega(caminho) {
  const r = await fetch(`${DADOS}/${caminho}`, {cache: 'no-cache'});
  if (!r.ok) throw new Error(`${caminho}: ${r.status}`);
  return r.json();
}

/* ---------------- mapas ---------------- */
const BASE = () => L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
  attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>', maxZoom: 18, className: 'base-escura'});
const mapa = L.map('mapa-vivo', {zoomControl: true, scrollWheelZoom: false}).setView([-23.58, -46.6], 10);
BASE().addTo(mapa);
mapa.on('click', () => mapa.scrollWheelZoom.enable());   // roda do mouse só depois de clicar no mapa
const baloes = L.layerGroup().addTo(mapa);

/* ---------------- agora ---------------- */
function preencheAgora(est) {
  $('gerado').textContent = `Atualizado ${hora(est.gerado)} · estação ${esc(est.indicativo)} · ${est.total_voos} balões analisados`;
  const s = est.sondagem; if (!s) return;
  const i = s.indices || {};
  const cr = $('c-risco');
  cr.querySelector('.nivel').textContent = s.risco; cr.querySelector('.nivel').className = 'nivel ' + classe(s.risco);
  cr.querySelector('p').textContent = `CAPE ${fmt(i.cape)} J/kg · Lifted Index ${fmt(i.lifted_index, 1)} · índice K ${fmt(i.k, 1)}.`;
  const cv = $('c-voo');
  cv.querySelector('.valor').textContent = `${fmt(s.alt_max_m / 1000, 1)} km`;
  cv.querySelector('p').textContent = `${s.serial}, ${hora(s.inicio)}. Recebido por ${s.estacoes_rede.length || 1} estações${s.estacoes_rede.includes('PU2TQF') ? ', incluindo a PU2TQF' : ''}.`;
  const cu = $('c-umidade');
  cu.querySelector('.valor').textContent = `${fmt(i.agua_precipitavel_mm)} mm`;
  cu.querySelector('p').textContent = 'água precipitável: quanta chuva a coluna de ar daria se toda a umidade caísse.';
  const ca = $('c-altura');
  ca.querySelector('.valor').textContent = i.isoterma_0_m ? `${fmt(i.isoterma_0_m / 1000, 1)} km` : '–';
  ca.querySelector('p').textContent = i.tropopausa_m ? `Tropopausa a ${fmt(i.tropopausa_m / 1000, 1)} km, ${fmt(i.tropopausa_t)} °C.` : '';
  $('leitura').innerHTML = `<b>O que o balão de ${hora(s.inicio)} mostrou:</b>` + s.leitura.map(f => `<p>${esc(f)}</p>`).join('');
}

/* ---------------- ao vivo ---------------- */
let ultimoVoo = null;
async function aoVivo() {
  baloes.clearLayers();
  const txt = [];
  L.marker([-23.5, -46.6333], {title: 'Campo de Marte'}).bindPopup('<b>Campo de Marte</b><br>lançamento dos balões meteorológicos (OMM 83779)').addTo(baloes);
  let algum = false;
  try {
    const v = await pega('vivo.json');
    if (v.balao) {
      const b = v.balao; algum = true;
      L.polyline(b.trilha.map(p => [p[0], p[1]]), {color: '#fbbf24', weight: 3}).addTo(baloes);
      L.circleMarker([b.lat, b.lon], {radius: 8, color: '#fff', fillColor: '#fbbf24', fillOpacity: 1})
        .bindPopup(`<b>🎈 ${esc(b.serial)}</b> (PU2TQF ao vivo)<br>${fmt(b.alt_m)} m · ${b.vel_v > 0 ? 'subindo' : 'descendo'} ${fmt(Math.abs(b.vel_v), 1)} m/s${b.temp != null ? `<br>${fmt(b.temp, 1)} °C` : ''}${b.ur != null ? ` · ${fmt(b.ur)}% de umidade` : ''}`).addTo(baloes);
      txt.push(`balão ${esc(b.serial)} no ar agora, a ${fmt(b.alt_m / 1000, 1)} km, recebido pela PU2TQF`);
    }
  } catch (e) { /* sem retrato ao vivo */ }
  try {   // rede SondeHub (API aberta, CORS liberado)
    const d = await (await fetch('https://api.v2.sondehub.org/sondes?lat=-23.55&lon=-46.63&distance=400000&last=10800')).json();
    for (const [serial, s] of Object.entries(d)) {
      algum = true;
      L.circleMarker([s.lat, s.lon], {radius: 6, color: '#a5f3fc', fillOpacity: .6})
        .bindPopup(`<b>🎈 ${esc(serial)}</b> (rede SondeHub)<br>${fmt(s.alt)} m · ${hora(s.datetime)}<br><a href="https://sondehub.org/${encodeURIComponent(serial)}" target="_blank" rel="noopener">abrir no SondeHub</a>`).addTo(baloes);
    }
    if (Object.keys(d).length) txt.push(`${Object.keys(d).length} balão(ões) na região nas últimas 3 h pela rede SondeHub`);
  } catch (e) { /* SondeHub fora */ }
  if (!algum && ultimoVoo && ultimoVoo.trilha.length) {
    const pts = ultimoVoo.trilha.map(p => [p[0], p[1]]);
    L.polyline(pts, {color: '#38bdf8', weight: 2, dashArray: '6 6'}).bindTooltip(`último voo: ${esc(ultimoVoo.serial)}`).addTo(baloes);
    L.circleMarker(pts[pts.length - 1], {radius: 6, color: '#ef4444'}).bindPopup('último ponto recebido do voo anterior').addTo(baloes);
    txt.push(`nenhum balão no ar agora; tracejado: o voo de ${hora(ultimoVoo.inicio)}. Os próximos sobem por volta das 8h30 e 20h30`);
  }
  L.circle([-23.6, -46.5], {radius: 11000, color: '#94a3b8', weight: 1, dashArray: '4 6', fill: false}).bindPopup('Área da estação PU2TQF (posição arredondada)').addTo(baloes);
  $('vivo-info').textContent = txt.join(' · ');
}

/* ---------------- sondagem ---------------- */
let voos = [], mapaVoo = null, trilhaVoo = null, pontoVoo = null, vooAtual = null, vooTimer = null;
function opcoesVoos(ind) {
  voos = ind.voos;
  $('sel-voo').innerHTML = voos.map((v, i) => `<option value="${i}">${hora(v.inicio)} · ${esc(v.serial)} · ${fmt(v.alt_max_m / 1000, 1)} km · ${esc(v.risco)}</option>`).join('');
  $('sel-voo').onchange = e => abreVoo(voos[+e.target.value]);
  if (voos[0]) abreVoo(voos[0]);
}
async function abreVoo(v) {
  $('link-sondehub').href = `https://sondehub.org/${encodeURIComponent(v.serial)}`;
  let d;
  try { d = await pega(`sondagens/${encodeURIComponent(v.serial)}.json`); } catch (e) { return; }
  vooAtual = d;
  if (!ultimoVoo) { ultimoVoo = d; aoVivo(); }
  desenhaPerfil(d);
  desenhaIndices(d);
  desenhaVentos(d);
  if (!mapaVoo) { mapaVoo = L.map('mapa-voo', {scrollWheelZoom: false}); BASE().addTo(mapaVoo); }
  if (trilhaVoo) mapaVoo.removeLayer(trilhaVoo);
  trilhaVoo = L.layerGroup().addTo(mapaVoo);
  const pts = d.trilha.map(p => [p[0], p[1]]);
  if (pts.length) {
    L.polyline(pts, {color: '#38bdf8', weight: 2}).addTo(trilhaVoo);
    if (d.trilha_pu2tqf.length) L.polyline(d.trilha_pu2tqf.map(p => [p[0], p[1]]), {color: '#fbbf24', weight: 3, opacity: .8}).bindTooltip('trecho recebido pela PU2TQF').addTo(trilhaVoo);
    L.marker(pts[0]).bindPopup('lançamento').addTo(trilhaVoo);
    L.circleMarker(pts[pts.length - 1], {radius: 6, color: '#ef4444'}).bindPopup('último ponto recebido (perto do pouso)').addTo(trilhaVoo);
    pontoVoo = L.circleMarker(pts[0], {radius: 7, color: '#fff', fillColor: '#38bdf8', fillOpacity: 1}).addTo(trilhaVoo);
    mapaVoo.fitBounds(L.latLngBounds(pts).pad(.15));
  }
  $('voo-t').value = 0; moveReplay(0);
}
function moveReplay(v) {
  if (!vooAtual || !vooAtual.trilha.length) return;
  const t = vooAtual.trilha, i = Math.min(t.length - 1, Math.round(v / 1000 * (t.length - 1)));
  pontoVoo.setLatLng([t[i][0], t[i][1]]);
  $('voo-info').textContent = `${fmt(t[i][2] / 1000, 2)} km`;
}
$('voo-t').oninput = e => moveReplay(+e.target.value);
$('voo-play').onclick = () => {
  if (vooTimer) { clearInterval(vooTimer); vooTimer = null; $('voo-play').textContent = '▶'; return; }
  $('voo-play').textContent = '■';
  vooTimer = setInterval(() => { const r = $('voo-t'); r.value = (+r.value + 4) % 1001; moveReplay(+r.value); }, 40);
};

function desenhaPerfil(d) {
  const svg = $('g-perfil'), W = 520, H = 520, m = {e: 46, d: 14, c: 14, b: 34};
  const p = d.perfil, zmax = Math.min(30000, Math.max(...p.map(x => x.alt)));
  const tmin = Math.min(-80, ...p.map(x => x.t)), tmax = Math.max(35, ...p.map(x => x.t));
  const X = t => m.e + (t - tmin) / (tmax - tmin) * (W - m.e - m.d), Y = z => H - m.b - z / zmax * (H - m.b - m.c);
  const linha = (pts, cor, larg = 2) => `<polyline fill="none" stroke="${cor}" stroke-width="${larg}" points="${pts.map(([t, z]) => `${X(t).toFixed(1)},${Y(z).toFixed(1)}`).join(' ')}"/>`;
  let s = '';
  for (let z = 0; z <= zmax; z += 5000) s += `<line x1="${m.e}" x2="${W - m.d}" y1="${Y(z)}" y2="${Y(z)}" stroke="#1f2b45"/><text x="4" y="${Y(z) + 4}">${z / 1000} km</text>`;
  for (let t = Math.ceil(tmin / 20) * 20; t <= tmax; t += 20) s += `<line y1="${m.c}" y2="${H - m.b}" x1="${X(t)}" x2="${X(t)}" stroke="${t === 0 ? '#38bdf855' : '#1f2b45'}"/><text x="${X(t) - 10}" y="${H - 14}">${t}°</text>`;
  if (d.indices.tropopausa_m) s += `<line x1="${m.e}" x2="${W - m.d}" y1="${Y(d.indices.tropopausa_m)}" y2="${Y(d.indices.tropopausa_m)}" stroke="#a78bfa" stroke-dasharray="5 5"/><text x="${W - 110}" y="${Y(d.indices.tropopausa_m) - 4}" style="fill:#a78bfa">tropopausa</text>`;
  if (d.parcela && d.parcela.length) s += linha(d.parcela.filter(x => x[0] <= zmax).map(([z, t]) => [t, z]), '#fbbf24', 1.5);
  s += linha(p.filter(x => x.td != null).map(x => [x.td, x.alt]), '#4ade80');
  s += linha(p.map(x => [x.t, x.alt]), '#f87171');
  for (const i of d.inversoes || []) s += `<rect x="${m.e}" width="${W - m.e - m.d}" y="${Y(i.topo_m)}" height="${Math.max(2, Y(i.base_m) - Y(i.topo_m))}" fill="#38bdf822"/>`;
  svg.innerHTML = s;
}
const EXPLICA = {
  cape: ['CAPE', 'J/kg', 'energia para nuvens de tempestade; acima de 1000 já é instável'],
  lifted_index: ['Lifted Index', '°C', 'negativo = ar que sobe fica mais quente que o ambiente (instável)'],
  k: ['Índice K', '', 'acima de 30, trovoadas possíveis; acima de 35, prováveis'],
  total_totals: ['Total Totals', '', 'acima de 44, tempestades possíveis'],
  agua_precipitavel_mm: ['Água precipitável', 'mm', 'quanta água a coluna de ar teria se toda virasse chuva'],
  isoterma_0_m: ['Altura do 0 °C', 'm', 'acima disso a nuvem tem gelo; abaixo, chuva'],
  lcl_m: ['Base das nuvens (LCL)', 'm', 'altura onde o ar que sobe do chão condensa'],
  tropopausa_m: ['Tropopausa', 'm', 'teto do tempo: as tempestades param de crescer aqui'],
  cisalhamento_0_6km_kmh: ['Cisalhamento 0–6 km', 'km/h', 'diferença de vento; acima de 70 organiza tempestades fortes'],
  t850: ['Temperatura a 850 hPa', '°C', '~1,5 km de altura'], t500: ['Temperatura a 500 hPa', '°C', '~5,8 km de altura'],
};
function desenhaIndices(d) {
  const i = d.indices;
  $('indices').innerHTML = Object.entries(EXPLICA).filter(([k]) => i[k] != null).map(([k, [nome, un, txt]]) =>
    `<div class="indice"><span>${nome}</span><b>${fmt(i[k], k.startsWith('t') || k === 'lifted_index' ? 1 : 0)} ${un}</b><small>${txt}</small></div>`).join('') +
    `<div class="indice"><span>Recepção</span><b>${fmt(d.pacotes_pu2tqf)} pacotes</b><small>pela PU2TQF, de ${fmt(d.pacotes_rede)} na rede (${d.estacoes_rede.length} estações)</small></div>` +
    ((d.inversoes || []).length ? `<div class="indice"><span>Inversão térmica</span><b>${d.inversoes[0].base_m}–${d.inversoes[0].topo_m} m</b><small>camada onde a temperatura sobe com a altura (+${fmt(d.inversoes[0].ganho_c, 1)} °C)</small></div>` : '');
}
function desenhaVentos(d) {
  const nomes = {850: '~1,5 km', 700: '~3 km', 500: '~5,8 km', 250: '~10 km'};
  const seta = (de, kmh) => `<svg viewBox="-23 -23 46 46"><circle r="21" fill="none" stroke="#1f2b45"/><g transform="rotate(${de + 180})"><line y1="14" y2="-14" stroke="#38bdf8" stroke-width="3"/><path d="M0 -18 L-6 -8 L6 -8Z" fill="#38bdf8"/></g></svg>`;
  $('ventos').innerHTML = Object.entries(d.vento || {}).map(([p, v]) => `<div class="vento">${seta(v.de, v.kmh)}<br><b>${fmt(v.kmh)} km/h</b><br>${nomes[p] || p + ' hPa'}</div>`).join('') +
    (d.indices.vento_max ? `<div class="vento" style="align-self:center">corrente de jato: <b>${fmt(d.indices.vento_max.kmh)} km/h</b> a ${fmt(d.indices.vento_max.alt_m / 1000, 1)} km</div>` : '');
}

/* ---------------- séries ---------------- */
function serie(svg, pts, cor, limiar) {
  const W = 560, H = 220, m = {e: 40, d: 10, c: 10, b: 26};
  if (pts.length < 2) { svg.innerHTML = '<text x="20" y="100">poucos voos ainda</text>'; return; }
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(0, ...ys), y1 = Math.max(...ys, limiar || 0) * 1.05 || 1;
  const X = x => m.e + (x - x0) / (x1 - x0 || 1) * (W - m.e - m.d), Y = y => H - m.b - (y - y0) / (y1 - y0 || 1) * (H - m.b - m.c);
  let s = `<line x1="${m.e}" x2="${W - m.d}" y1="${H - m.b}" y2="${H - m.b}" stroke="#1f2b45"/>`;
  for (const f of [0, .5, 1]) { const v = y0 + f * (y1 - y0); s += `<text x="2" y="${Y(v) + 4}">${fmt(v)}</text>`; }
  if (limiar) s += `<line x1="${m.e}" x2="${W - m.d}" y1="${Y(limiar)}" y2="${Y(limiar)}" stroke="#f9731688" stroke-dasharray="4 4"/>`;
  s += `<polyline fill="none" stroke="${cor}" stroke-width="1.5" points="${pts.map(p => `${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(' ')}"/>`;
  s += pts.map(p => `<circle cx="${X(p[0]).toFixed(1)}" cy="${Y(p[1]).toFixed(1)}" r="2.5" fill="${cor}"><title>${new Date(p[0]).toLocaleDateString('pt-BR')}: ${fmt(p[1], 1)}</title></circle>`).join('');
  s += `<text x="${m.e}" y="${H - 6}">${new Date(x0).toLocaleDateString('pt-BR')}</text><text x="${W - 70}" y="${H - 6}">${new Date(x1).toLocaleDateString('pt-BR')}</text>`;
  svg.innerHTML = s;
}
function series(ind) {
  const vs = ind.voos.slice().reverse(), p = k => vs.filter(v => v.indices[k] != null).map(v => [Date.parse(v.inicio), v.indices[k]]);
  serie($('h-cape'), p('cape'), '#f97316', 1000);
  serie($('h-k'), p('k'), '#eab308', 30);
  serie($('h-pw'), p('agua_precipitavel_mm'), '#38bdf8');
  serie($('h-zero'), p('isoterma_0_m').map(([t, z]) => [t, z / 1000]), '#a78bfa');
  serie($('h-alt'), vs.filter(v => v.alt_max_m).map(v => [Date.parse(v.inicio), v.alt_max_m / 1000]), '#38bdf8');
  serie($('h-jato'), vs.filter(v => v.indices.vento_max).map(v => [Date.parse(v.inicio), v.indices.vento_max.kmh]), '#f472b6');
}

/* ---------------- início ---------------- */
async function tudo() {
  const [est, ind] = await Promise.all(['estado.json', 'sondagens/indice.json'].map(c => pega(c).catch(() => null)));
  if (est) preencheAgora(est);
  if (ind) { if (!voos.length) opcoesVoos(ind); series(ind); }
}
tudo(); aoVivo();
setInterval(aoVivo, 60000);
setInterval(tudo, 10 * 60000);

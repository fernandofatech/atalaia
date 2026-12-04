"""Física da sondagem: de um voo de radiossonda (RS41) para o perfil vertical e os índices que um
meteorologista olha de manhã. Só biblioteca padrão.

Referências das fórmulas (todas clássicas, em qualquer livro de meteorologia sinótica):
  - ponto de orvalho: Magnus (Alduchov & Eskridge 1996, a=17.625, b=243.04 °C);
  - LCL: aproximação de Espy/Bolton; adiabática úmida integrada numericamente;
  - índices K, Total Totals, Lifted Index, CAPE/CIN de parcela de superfície;
  - água precipitável: integral da razão de mistura em pressão;
  - tropopausa: critério térmico da OMM (gradiente <= 2 K/km).

Os números servem para estudo. Não são previsão oficial.
"""
import math

G = 9.80665
RD = 287.04
CP = 1004.0
LV = 2.501e6
EPS = 0.622


def es_hpa(t_c):
    """Pressão de saturação do vapor (hPa) sobre água."""
    return 6.1094 * math.exp(17.625 * t_c / (t_c + 243.04))


def orvalho(t_c, ur):
    if ur is None or ur <= 0:
        return None
    ur = min(ur, 100.0)
    g = math.log(ur / 100.0) + 17.625 * t_c / (243.04 + t_c)
    return 243.04 * g / (17.625 - g)


def razao_mistura(p_hpa, td_c):
    e = es_hpa(td_c)
    return EPS * e / max(p_hpa - e, 1e-3)


def _valor(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def perfil(linhas, passo_m=50):
    """linhas: dicts com alt, temp, humidity, pressure, vel_h, heading, vel_v, datetime.
    Devolve a subida (até o estouro) em camadas de passo_m metros, com médias por camada."""
    pts = []
    for x in linhas:
        alt, t = _valor(x.get('alt')), _valor(x.get('temp'))
        if alt is None or t is None or t < -150 or t > 60:
            continue
        p = _valor(x.get('pressure'))
        ur = _valor(x.get('humidity'))
        pts.append(dict(alt=alt, t=t, ur=ur if ur is not None and ur >= 0 else None,
                        p=p if p is not None and p > 1 else None,
                        vh=_valor(x.get('vel_h')), rumo=_valor(x.get('heading')), vv=_valor(x.get('vel_v')),
                        quando=x.get('datetime') or x.get('timestamp')))
    if len(pts) < 30:
        return []
    topo = max(range(len(pts)), key=lambda i: pts[i]['alt'])
    subida = [q for q in pts[:topo + 1] if q['vv'] is None or q['vv'] > 0]
    camadas = {}
    for q in subida:
        camadas.setdefault(int(q['alt'] // passo_m), []).append(q)
    out = []
    for k in sorted(camadas):
        grupo = camadas[k]
        media = lambda c: (lambda v: sum(v) / len(v) if v else None)([g[c] for g in grupo if g[c] is not None])
        u = v = None
        ventos = [(g['vh'], g['rumo']) for g in grupo if g['vh'] is not None and g['rumo'] is not None]
        if ventos:   # o balão anda com o vento: rumo do balão = para onde o vento sopra
            u = sum(s * math.sin(math.radians(r)) for s, r in ventos) / len(ventos)
            v = sum(s * math.cos(math.radians(r)) for s, r in ventos) / len(ventos)
        out.append(dict(alt=round(k * passo_m + passo_m / 2), t=media('t'), ur=media('ur'), p=media('p'), u=u, v=v,
                        quando=grupo[0]['quando']))
    _completa_pressao(out)
    for c in out:
        c['td'] = orvalho(c['t'], c['ur']) if c['ur'] is not None else None
    return [c for c in out if c['p'] is not None]


def _completa_pressao(cam):
    """Onde a sonda não mandou pressão (RS41 sem o 'P'), estima pela hipsométrica a partir da vizinha."""
    idx = [i for i, c in enumerate(cam) if c['p'] is not None]
    if not idx:
        return
    for i in range(len(cam)):
        if cam[i]['p'] is not None:
            continue
        j = min(idx, key=lambda k: abs(k - i))
        tm = (cam[i]['t'] + cam[j]['t']) / 2 + 273.15
        cam[i]['p'] = cam[j]['p'] * math.exp(-G * (cam[i]['alt'] - cam[j]['alt']) / (RD * tm))


def no_nivel(cam, p_alvo, campo):
    """Interpola o campo no nível de pressão p_alvo (log-p)."""
    for a, b in zip(cam, cam[1:]):
        if a['p'] >= p_alvo >= b['p'] and a.get(campo) is not None and b.get(campo) is not None:
            f = (math.log(a['p']) - math.log(p_alvo)) / max(math.log(a['p']) - math.log(b['p']), 1e-9)
            return a[campo] + f * (b[campo] - a[campo])
    return None


def no_alt(cam, alt, campo):
    for a, b in zip(cam, cam[1:]):
        if a['alt'] <= alt <= b['alt'] and a.get(campo) is not None and b.get(campo) is not None:
            f = (alt - a['alt']) / max(b['alt'] - a['alt'], 1e-9)
            return a[campo] + f * (b[campo] - a[campo])
    return None


def _gama_umida(t_k, p_hpa):
    """Gradiente adiabático saturado (K/m)."""
    rs = EPS * es_hpa(t_k - 273.15) / max(p_hpa - es_hpa(t_k - 273.15), 1e-3)
    return G * (1 + LV * rs / (RD * t_k)) / (CP + LV * LV * rs * EPS / (RD * t_k * t_k))


def parcela(cam, t0, td0, p0, z0):
    """Sobe uma parcela de superfície: seca até o LCL, úmida depois. Devolve [(alt, T_parcela_C)] nos níveis do
    perfil e o LCL (alt, p)."""
    z_lcl = z0 + 125.0 * max(t0 - td0, 0)            # Espy: 125 m por grau de depressão do orvalho
    t_lcl = t0 - 0.0098 * (z_lcl - z0)
    p_lcl = p0 * ((t_lcl + 273.15) / (t0 + 273.15)) ** (CP / RD)
    curva, tk, z = [], t_lcl + 273.15, z_lcl
    for c in cam:
        if c['alt'] < z0:
            continue
        if c['alt'] <= z_lcl:
            curva.append((c['alt'], t0 - 0.0098 * (c['alt'] - z0)))
            continue
        while z < c['alt']:
            dz = min(20.0, c['alt'] - z)
            p_aqui = no_alt(cam, z, 'p') or p_lcl
            tk -= _gama_umida(tk, p_aqui) * dz
            z += dz
        curva.append((c['alt'], tk - 273.15))
    return curva, (z_lcl, p_lcl)


def indices(cam, superficie=None):
    """Índices de estabilidade e de interesse. superficie = dict(t, td, p, alt) opcional, para quando a recepção
    começou alto e faltam os primeiros quilômetros (a parcela precisa sair do chão)."""
    if len(cam) < 10:
        return {}
    r = {}
    t850, td850 = no_nivel(cam, 850, 't'), no_nivel(cam, 850, 'td')
    t700, td700 = no_nivel(cam, 700, 't'), no_nivel(cam, 700, 'td')
    t500 = no_nivel(cam, 500, 't')
    if None not in (t850, td850, t700, td700, t500):
        r['k'] = round((t850 - t500) + td850 - (t700 - td700), 1)
    if None not in (t850, td850, t500):
        r['total_totals'] = round(t850 + td850 - 2 * t500, 1)
    for nome, p in (('t850', 850), ('t700', 700), ('t500', 500), ('t250', 250)):
        v = no_nivel(cam, p, 't')
        if v is not None:
            r[nome] = round(v, 1)
    # parcela de superfície
    base = superficie or (dict(t=cam[0]['t'], td=cam[0]['td'], p=cam[0]['p'], alt=cam[0]['alt']) if cam[0]['td'] is not None else None)
    if base and base.get('td') is not None:
        r['parcela_de'] = 'superficie_modelo' if superficie else 'primeiro_nivel_recebido'
        curva, (z_lcl, p_lcl) = parcela(cam, base['t'], base['td'], base['p'], base['alt'])
        r['lcl_m'], r['lcl_hpa'] = round(z_lcl), round(p_lcl)
        tp500 = None
        for (z, tp), c in zip(curva, [c for c in cam if c['alt'] >= base['alt']]):
            if c['p'] <= 500:
                tp500 = tp
                break
        if tp500 is not None and t500 is not None:
            r['lifted_index'] = round(t500 - tp500, 1)
        cape = cin = 0.0
        lfc = el = None
        niveis = [c for c in cam if c['alt'] >= base['alt']]
        for (z1, tp1), (z2, tp2), c1, c2 in zip(curva, curva[1:], niveis, niveis[1:]):
            te = (c1['t'] + c2['t']) / 2 + 273.15
            tp = (tp1 + tp2) / 2 + 273.15
            b = G * (tp - te) / te * (z2 - z1)
            if b > 0:
                cape += b
                lfc = lfc or z1
                el = z2
            elif lfc is None:
                cin += b
        r['cape'] = round(cape)
        r['cin'] = round(cin)
        if lfc:
            r['lfc_m'] = round(lfc)
        if el:
            r['el_m'] = round(el)
    # água precipitável (mm)
    pw = 0.0
    for a, b in zip(cam, cam[1:]):
        if a['td'] is None or b['td'] is None or a['p'] < 300:
            continue
        w = (razao_mistura(a['p'], a['td']) + razao_mistura(b['p'], b['td'])) / 2
        pw += w * (a['p'] - b['p']) * 100 / G
    r['agua_precipitavel_mm'] = round(pw, 1)
    # isoterma de 0 °C
    for a, b in zip(cam, cam[1:]):
        if a['t'] > 0 >= b['t']:
            r['isoterma_0_m'] = round(a['alt'] + (b['alt'] - a['alt']) * a['t'] / (a['t'] - b['t']))
            break
    # tropopausa térmica (OMM, simplificada): primeiro nível acima de 5 km com gradiente <= 2 K/km nos 2 km acima
    for i, c in enumerate(cam):
        if c['alt'] < 5000:
            continue
        acima = [d for d in cam[i:] if d['alt'] <= c['alt'] + 2000]
        if len(acima) > 5 and acima[-1]['alt'] - c['alt'] > 1500:
            grad = (c['t'] - acima[-1]['t']) / ((acima[-1]['alt'] - c['alt']) / 1000)
            if grad <= 2:
                r['tropopausa_m'], r['tropopausa_t'] = round(c['alt']), round(c['t'], 1)
                break
    # vento em níveis padrão (direção de onde vem, km/h)
    ventos = {}
    for nome, p in (('850', 850), ('700', 700), ('500', 500), ('250', 250)):
        u, v = no_nivel(cam, p, 'u'), no_nivel(cam, p, 'v')
        if u is not None and v is not None:
            ventos[nome] = dict(kmh=round(math.hypot(u, v) * 3.6), de=round((math.degrees(math.atan2(u, v)) + 180) % 360))
    r['vento'] = ventos
    jato = max((c for c in cam if c.get('u') is not None), key=lambda c: math.hypot(c['u'], c['v']), default=None)
    if jato:
        r['vento_max'] = dict(kmh=round(math.hypot(jato['u'], jato['v']) * 3.6), alt_m=jato['alt'],
                              de=round((math.degrees(math.atan2(jato['u'], jato['v'])) + 180) % 360))
    # cisalhamento 0–6 km acima do primeiro nível
    z0 = cam[0]['alt']
    u0, v0 = cam[0].get('u'), cam[0].get('v')
    u6, v6 = no_alt(cam, z0 + 6000, 'u'), no_alt(cam, z0 + 6000, 'v')
    if None not in (u0, v0, u6, v6):
        r['cisalhamento_0_6km_kmh'] = round(math.hypot(u6 - u0, v6 - v0) * 3.6)
    r['inversoes'] = inversoes(cam)
    r['nivel_min_m'], r['nivel_max_m'] = cam[0]['alt'], cam[-1]['alt']
    return r


def inversoes(cam, ate_m=4000):
    """Camadas onde a temperatura sobe com a altura (abaixo de ate_m)."""
    out, ini = [], None
    for a, b in zip(cam, cam[1:]):
        if b['alt'] > ate_m:
            break
        if b['t'] > a['t'] + 0.05:
            ini = ini or a
        elif ini:
            if a['t'] - ini['t'] >= 0.5:
                out.append(dict(base_m=ini['alt'], topo_m=a['alt'], ganho_c=round(a['t'] - ini['t'], 1)))
            ini = None
    return out


def interpreta(r):
    """Leitura em português claro, para a população."""
    frases, risco = [], 0
    li, cape, k = r.get('lifted_index'), r.get('cape'), r.get('k')
    if cape is not None:
        if cape >= 2500:
            risco = max(risco, 3); frases.append(f'Energia para tempestade muito alta (CAPE {cape} J/kg): se nuvens se formarem, podem ser fortes, com raios, granizo e rajadas.')
        elif cape >= 1000:
            risco = max(risco, 2); frases.append(f'Atmosfera instável (CAPE {cape} J/kg): pancadas com trovoadas são possíveis à tarde.')
        elif cape >= 300:
            risco = max(risco, 1); frases.append(f'Instabilidade fraca (CAPE {cape} J/kg): chuva rápida e isolada é possível.')
        else:
            frases.append('Pouca energia para tempestades na sondagem.')
    if k is not None and k >= 30:
        risco = max(risco, 1 if k < 35 else 2)
        frases.append(f'Índice K {k}: ar úmido nos níveis médios, ' + ('chance real de trovoadas.' if k >= 35 else 'pancadas isoladas são possíveis.'))
    if li is not None and li <= -4 and (cape or 0) >= 1000:
        risco = max(risco, 3)
    pw = r.get('agua_precipitavel_mm')
    if pw is not None and pw >= 45:
        frases.append(f'Muita umidade na coluna de ar ({pw:.0f} mm de água precipitável): se chover, a chuva pode ser volumosa.')
        risco = max(risco, 1)
    z0 = r.get('isoterma_0_m')
    if z0:
        frases.append(f'A temperatura chega a 0 °C a {z0 / 1000:.1f} km de altura.')
    if r.get('inversoes'):
        i = r['inversoes'][0]
        chao = r.get('nivel_min_m') or 0
        if i['base_m'] - chao <= 1000:
            frases.append(f"Inversão térmica baixa ({i['base_m']}–{i['topo_m']} m): o ar fica preso perto do chão e a poluição se acumula.")
        else:
            frases.append(f"Inversão térmica em altitude ({i['base_m']}–{i['topo_m']} m): dificulta a formação de nuvens altas.")
    return dict(nivel=['baixo', 'moderado', 'alto', 'muito alto'][risco], frases=frases)

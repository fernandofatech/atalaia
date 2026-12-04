"""Coletor do Atalaia: lê as radiossondas que a estação PU2TQF recebeu, completa cada voo com a rede SondeHub e
escreve os JSON/CSV do site.

    python3 coletor/coletor.py            # todos os voos + estado
    python3 coletor/coletor.py --vivo     # só o balão no ar agora, roda a cada minuto

Configuração por variável de ambiente (padrões = a estação do PU2TQF):
  ATALAIA_SONDAS     logs *_sonde.log do radiosonde_auto_rx
  ATALAIA_SAIDA      onde escrever o site de dados
  ATALAIA_CACHE      cache dos voos completos do SondeHub
  ATALAIA_ESTACAO    "lat,lon" da estação, JÁ ARREDONDADO (nunca publique a posição exata de casa)
"""
import csv
import glob
import json
import math
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fontes  # noqa: E402
import sondagem  # noqa: E402

ENV = os.environ.get
SONDAS = Path(ENV('ATALAIA_SONDAS', '/var/lib/sdr/sondas'))
SAIDA = Path(ENV('ATALAIA_SAIDA', '/var/lib/atalaia/saida'))
CACHE = Path(ENV('ATALAIA_CACHE', '/var/lib/atalaia/cache'))
EST_LAT, EST_LON = (float(x) for x in ENV('ATALAIA_ESTACAO', '-23.6,-46.5').split(','))
INDICATIVO = ENV('ATALAIA_INDICATIVO', 'PU2TQF')
LANCAMENTO = dict(nome='Campo de Marte (SBMT), estação OMM 83779', lat=-23.5, lon=-46.6333, alt_m=722)



def agora_iso():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def escreve(rel, obj):
    f = SAIDA / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(f.suffix + '.tmp')
    if rel.endswith('.json'):
        tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')))
    else:
        tmp.write_text(obj)
    tmp.replace(f)


def le_log(f):
    try:
        return [dict(r, datetime=r.get('timestamp')) for r in csv.DictReader(f.open())]
    except (OSError, ValueError):
        return []


# ---------------------------------------------------------------- sondagens
def voo_completo(serial, encerrado):
    """Voo do SondeHub (todas as estações), com cache em disco depois que o voo acabou."""
    CACHE.mkdir(parents=True, exist_ok=True)
    c = CACHE / f'{serial}.json'
    if c.exists():
        try:
            return json.loads(c.read_text())
        except ValueError:
            pass
    d = fontes.voo_sondehub(serial)
    if d and encerrado:
        c.write_text(json.dumps(d))
    return d


def resume_voo(f, agora):
    proprio = le_log(f)
    if len(proprio) < 30:
        return None
    serial = proprio[0]['serial']
    encerrado = agora - f.stat().st_mtime > 3 * 3600
    rede = voo_completo(serial, encerrado)
    usa = rede if len(rede) > len(proprio) else proprio
    cam = sondagem.perfil(usa)
    if len(cam) < 10:
        return None
    ind = sondagem.indices(cam)
    leitura = sondagem.interpreta(ind)
    def ponto(x):
        try:
            return [round(float(x['lat']), 4), round(float(x['lon']), 4), round(float(x['alt']))]
        except (TypeError, ValueError, KeyError):
            return None
    trilha_rede = [p for p in (ponto(x) for x in usa[::max(1, len(usa) // 600)]) if p]
    trilha_propria = [p for p in (ponto(x) for x in proprio[::max(1, len(proprio) // 300)]) if p]
    ini = proprio[0]['datetime']
    hora_utc = int(ini[11:13]) if ini else 0
    estacoes = sorted({x.get('uploader') for x in rede if x.get('uploader')})
    alts = [float(x['alt']) for x in usa if x.get('alt') not in (None, '')]
    topo = max(alts) if alts else None
    ult = usa[-1]
    resumo = dict(
        serial=serial, tipo=proprio[0].get('type'), freq_mhz=float(proprio[0].get('freq_mhz') or 0),
        inicio=ini, fim=ult.get('datetime'), lancamento='00Z' if hora_utc >= 20 or hora_utc < 4 else '12Z',
        alt_max_m=round(topo) if topo else None, alt_max_ouvida_pu2tqf_m=round(max(float(x['alt']) for x in proprio)),
        pacotes_pu2tqf=len(proprio), pacotes_rede=len(rede), estacoes_rede=estacoes,
        ultima_posicao=ponto(ult), fonte='rede SondeHub + PU2TQF' if usa is rede else 'só PU2TQF',
        indices={k: v for k, v in ind.items() if k not in ('inversoes', 'vento')},
        risco=leitura['nivel'], leitura=leitura['frases'],
    )
    detalhe = dict(resumo, vento=ind.get('vento'), inversoes=ind.get('inversoes'),
                   perfil=[dict(alt=c['alt'], p=round(c['p'], 1), t=round(c['t'], 2), td=None if c['td'] is None else round(c['td'], 2),
                                ur=None if c['ur'] is None else round(c['ur'], 1),
                                vento_kmh=None if c.get('u') is None else round(math.hypot(c['u'], c['v']) * 3.6, 1),
                                vento_de=None if c.get('u') is None else round((math.degrees(math.atan2(c['u'], c['v'])) + 180) % 360))
                           for c in cam],
                   trilha=trilha_rede, trilha_pu2tqf=trilha_propria, parcela=[])
    if cam[0]['td'] is not None:   # curva da parcela que sobe do chão, para o gráfico (até a tropopausa)
        curva, _ = sondagem.parcela(cam, cam[0]['t'], cam[0]['td'], cam[0]['p'], cam[0]['alt'])
        teto = ind.get('tropopausa_m') or 16000
        detalhe['parcela'] = [[z, round(t, 1)] for z, t in curva[::4] if z <= teto]
    return resumo, detalhe


def sondagens(agora):
    voos = []
    for f in sorted(SONDAS.glob('*_sonde.log')):
        try:
            r = resume_voo(f, agora)
        except Exception as e:  # noqa: BLE001  um voo ruim não derruba o resto
            print(f'voo {f.name}: {e!r}', file=sys.stderr)
            continue
        if not r:
            continue
        resumo, detalhe = r
        escreve(f"sondagens/{resumo['serial']}.json", detalhe)
        voos.append(resumo)
    voos.sort(key=lambda v: v['inicio'] or '', reverse=True)
    escreve('sondagens/indice.json', dict(gerado=agora_iso(), lancamento=LANCAMENTO, voos=voos))
    # CSV para pesquisadores: um voo por linha
    cols = ['serial', 'inicio', 'lancamento', 'alt_max_m', 'pacotes_pu2tqf', 'pacotes_rede', 'k', 'total_totals', 'lifted_index', 'cape', 'cin',
            'agua_precipitavel_mm', 'isoterma_0_m', 'tropopausa_m', 'tropopausa_t', 't850', 't700', 't500', 't250', 'lcl_m',
            'cisalhamento_0_6km_kmh', 'risco']
    linhas = [','.join(cols)]
    for v in voos:
        ind = v['indices']
        vals = [v.get(c) if c in v else ind.get(c) for c in cols]
        linhas.append(','.join('' if x is None else str(x) for x in vals))
    escreve('sondagens/sondagens.csv', '\n'.join(linhas) + '\n')
    return voos


# ---------------------------------------------------------------- ao vivo
def vivo():
    """Balão no ar agora, recebido pela PU2TQF (o log do auto_rx mexeu nos últimos 3 min)."""
    agora = time.time()
    balao = None
    logs = sorted(SONDAS.glob('*_sonde.log'), key=lambda f: f.stat().st_mtime)
    if logs and agora - logs[-1].stat().st_mtime < 180:
        linhas = le_log(logs[-1])
        if linhas:
            u = linhas[-1]
            balao = dict(serial=u['serial'], quando=u['datetime'], lat=float(u['lat']), lon=float(u['lon']), alt_m=float(u['alt']),
                         vel_v=float(u['vel_v'] or 0), temp=None if float(u['temp']) < -200 else float(u['temp']),
                         ur=None if float(u['humidity'] or -1) < 0 else float(u['humidity']),
                         trilha=[[round(float(x['lat']), 4), round(float(x['lon']), 4), round(float(x['alt']))] for x in linhas[::10]])
    escreve('vivo.json', dict(gerado=agora_iso(), balao=balao))


def main():
    if '--vivo' in sys.argv:
        vivo()
        return
    agora = time.time()
    voos = sondagens(agora)
    recente = voos[0] if voos else None
    vivo()
    escreve('estado.json', dict(
        gerado=agora_iso(), indicativo=INDICATIVO, estacao=dict(lat=EST_LAT, lon=EST_LON, nota='posição arredondada (~11 km)'),
        lancamento=LANCAMENTO, sondagem=recente, total_voos=len(voos)))
    print(f'atalaia: {len(voos)} voos')


if __name__ == '__main__':
    main()

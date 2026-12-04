"""Rede SondeHub: o voo completo, juntando todas as estações que receberam a sonda. Só biblioteca padrão."""
import gzip
import json
import urllib.request

UA = 'atalaia/1.0 (+https://github.com/fernandofatech/atalaia; radioamador PU2TQF)'
SONDEHUB = 'https://api.v2.sondehub.org'


def baixa_json(url, timeout=40):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        dados = r.read()
        if r.headers.get('Content-Encoding') == 'gzip' or dados[:2] == b'\x1f\x8b':
            dados = gzip.decompress(dados)
    return json.loads(dados)


def voo_sondehub(serial):
    """Voo completo, juntando todas as estações que receberam a sonda. Lista de dicts no formato do auto_rx."""
    try:
        d = baixa_json(f'{SONDEHUB}/sonde/{serial}', timeout=60)
    except Exception:  # noqa: BLE001
        return []
    if isinstance(d, dict):
        d = list(d.values())
    out = []
    for x in d:
        out.append(dict(alt=x.get('alt'), temp=x.get('temp'), humidity=x.get('humidity'), pressure=x.get('pressure'),
                        vel_h=x.get('vel_h'), heading=x.get('heading'), vel_v=x.get('vel_v'), datetime=x.get('datetime'),
                        lat=x.get('lat'), lon=x.get('lon'), frame=x.get('frame'), uploader=x.get('uploader_callsign')))
    out.sort(key=lambda x: x.get('datetime') or '')
    return out

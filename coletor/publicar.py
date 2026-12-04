"""Publica a saída do coletor num bucket S3 (servido por CloudFront). Só envia o que mudou.

Credencial num arquivo KEY=valor (ATALAIA_AWS_ENV): AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, ATALAIA_BUCKET
(ou LAB_BUCKET) e opcionalmente ATALAIA_PREFIXO (padrão atalaia/dados/). Precisa do boto3.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

SAIDA = Path(os.environ.get('ATALAIA_SAIDA', '/var/lib/atalaia/saida'))
ESTADO = Path(os.environ.get('ATALAIA_CACHE', '/var/lib/atalaia/cache')) / 'publicados.json'
TIPOS = {'.json': 'application/json; charset=utf-8', '.csv': 'text/csv; charset=utf-8'}


def main():
    env = Path(os.environ.get('ATALAIA_AWS_ENV', '/etc/atalaia.env'))
    var = {k.strip(): v.strip() for k, v in (l.split('=', 1) for l in env.read_text().splitlines() if '=' in l and not l.startswith('#'))}
    import boto3
    s3 = boto3.session.Session(aws_access_key_id=var['AWS_ACCESS_KEY_ID'], aws_secret_access_key=var['AWS_SECRET_ACCESS_KEY'],
                               region_name=var.get('AWS_REGION', 'us-east-1')).client('s3')
    bucket = var.get('ATALAIA_BUCKET') or var['LAB_BUCKET']
    prefixo = var.get('ATALAIA_PREFIXO', 'atalaia/dados/')
    so_vivo = '--vivo' in sys.argv
    try:
        feitos = json.loads(ESTADO.read_text())
    except (OSError, ValueError):
        feitos = {}
    enviados = 0
    arquivos = [SAIDA / 'vivo.json'] if so_vivo else [f for f in SAIDA.rglob('*') if f.is_file() and f.suffix in TIPOS]
    for f in arquivos:
        if not f.exists():
            continue
        rel = str(f.relative_to(SAIDA))
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        if feitos.get(rel) == h:
            continue
        idade = 30 if rel == 'vivo.json' else 300
        s3.upload_file(str(f), bucket, prefixo + rel, ExtraArgs=dict(ContentType=TIPOS[f.suffix], CacheControl=f'public, max-age={idade}'))
        feitos[rel] = h
        enviados += 1
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(feitos))
    print(f'publicados {enviados} arquivo(s)')


if __name__ == '__main__':
    main()

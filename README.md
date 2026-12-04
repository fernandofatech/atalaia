# Atalaia

**As sondagens de balão meteorológico de São Paulo, recebidas por uma estação de radioamador.**
Projeto de estudo, pesquisa e radioamadorismo da estação **PU2TQF**. Site: https://atalaia.moretes.com

> Não é serviço oficial e não substitui os alertas da Defesa Civil.
> Emergência: **199** Defesa Civil · **193** Bombeiros · alertas por SMS: envie seu CEP para **40199**.

## O que é

Duas vezes por dia a Aeronáutica solta um balão meteorológico no Campo de Marte (estação OMM 83779). Ele sobe até
cerca de 30 km transmitindo temperatura, umidade, pressão e GPS em 403 MHz. Uma estação caseira de radioamador,
com um receptor SDR e uma antena, recebe esse sinal. O Atalaia é só sobre esse balão:

- **Sondagem**: perfil vertical do chão até a estratosfera, com índices de tempestade (CAPE, Lifted Index, K,
  Total Totals), água precipitável, altura do 0 °C, base das nuvens, tropopausa, inversões, vento em altitude e
  corrente de jato, com uma leitura em português simples.
- **Balões no ar**: o voo de agora, recebido pela estação, e os da rede SondeHub na região.
- **Replay** de cada voo e **histórico** de todas as sondagens.
- **Dados abertos** em JSON e CSV (CC BY 4.0).

## Como funciona

```
balão (403 MHz) ──► SDR + radiosonde_auto_rx (estação PU2TQF) ──► SondeHub (rede mundial de receptores)
                                  │                                         │
                                  ▼                                         ▼
                     coletor/coletor.py  ◄──── voo completo de todas as estações (API aberta)
                                  │
                                  ▼
                     JSON/CSV ──► S3 + CloudFront ──► /dados no site (Vercel)
```

- `coletor/sondagem.py`: física da sondagem (só biblioteca padrão). Ver `docs/metodologia.md`.
- `coletor/coletor.py`: lê os logs da estação, junta com o SondeHub, escreve `saida/`.
  `--vivo` gera só o balão no ar agora (roda a cada minuto).
- `coletor/publicar.py`: envia ao bucket só o que mudou.
- `web/`: página única, HTML + JS sem framework, Leaflet.
- `deploy/`: timers do systemd (15 min e 1 min) e instalador.

## Rodar você mesmo

Qualquer estação com [radiosonde_auto_rx](https://github.com/projecthorus/radiosonde_auto_rx) pode rodar o coletor:

```bash
python3 -m unittest discover -s tests          # testes
ATALAIA_SONDAS=/caminho/dos/logs ATALAIA_SAIDA=./saida ATALAIA_CACHE=./cache \
ATALAIA_ESTACAO="-23.6,-46.5" python3 coletor/coletor.py
python3 -m http.server -d web 8000            # e abra http://localhost:8000/?dados=/caminho/servido/da/saida
```

Publique a posição da sua estação **arredondada** e ajuste `LANCAMENTO` para o seu ponto de lançamento.

## Dados abertos

| Arquivo | Conteúdo |
|---|---|
| `/dados/estado.json` | a última sondagem, resumida |
| `/dados/sondagens/indice.json` | todos os voos com índices |
| `/dados/sondagens/<serial>.json` | perfil a cada 50 m, vento, trajetória, inversões |
| `/dados/sondagens/sondagens.csv` | um voo por linha |
| `/dados/vivo.json` | balão no ar agora |

Detalhes em `docs/api.md`. Citação sugerida: *PU2TQF. Atalaia: observatório aberto da atmosfera de São Paulo, 2026.*

## Limites

Material de estudo. O balão mede uma coluna de ar duas vezes por dia; tempestades de verão surgem entre um balão e
outro, e em outro ponto da cidade. A posição da estação é arredondada.

## Fontes e créditos

Estação PU2TQF · [SondeHub](https://sondehub.org) · [Project Horus / radiosonde_auto_rx](https://github.com/projecthorus/radiosonde_auto_rx) · mapas © OpenStreetMap.

Código: MIT. Dados: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt_BR).

---

**English summary.** Atalaia is a niche, amateur-radio-built site about the twice-daily RS41 radiosondes launched
from Campo de Marte, São Paulo (WMO 83779). The PU2TQF station receives them, merges each flight with the SondeHub
network, computes the vertical profile, stability indices and wind profile, and publishes everything as open data.
For study and research only; not an official warning service.

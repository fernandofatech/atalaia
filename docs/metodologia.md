# Metodologia

## Perfil
1. Junta a recepção da PU2TQF com o voo completo do SondeHub (todas as estações). Usa o conjunto maior.
2. Fica só a subida (até a altitude máxima, velocidade vertical positiva).
3. Agrupa em camadas de 50 m (média por camada). O vento de cada camada vem do deslocamento do balão
   (velocidade horizontal e rumo do GPS): o balão anda com o vento.
4. Onde a sonda não mandou pressão, estima pela equação hipsométrica a partir da camada vizinha.
5. Ponto de orvalho pela fórmula de Magnus (a = 17,625; b = 243,04 °C).

## Índices
- **K** = (T850 − T500) + Td850 − (T700 − Td700)
- **Total Totals** = T850 + Td850 − 2·T500
- **Parcela**: sobe do primeiro nível do perfil (o chão, quando a rede recebeu desde o lançamento). Seca até o
  LCL (125 m por grau de depressão do orvalho), depois pela adiabática saturada integrada a cada 20 m.
- **Lifted Index** = T500 do ambiente − T500 da parcela.
- **CAPE / CIN**: integral de g·(Tp − Te)/Te·dz nas camadas positivas acima do LFC / negativas abaixo dele.
- **Água precipitável**: integral da razão de mistura de 1000 a 300 hPa.
- **Tropopausa**: primeiro nível acima de 5 km com gradiente ≤ 2 K/km nos 2 km acima (critério da OMM simplificado).

## Leitura
CAPE ≥ 300 / 1000 / 2500 J/kg → moderado / alto / muito alto; K ≥ 30 / 35 sobe para moderado / alto;
LI ≤ −4 com CAPE ≥ 1000 → muito alto; água precipitável ≥ 45 mm acrescenta o aviso de chuva volumosa.

São regras simples e públicas, de propósito: qualquer pessoa pode conferir e propor melhorias.

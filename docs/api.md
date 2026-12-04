# Dados abertos

Base: `https://atalaia.moretes.com/dados/`. JSON em UTF-8, horários em ISO 8601 (UTC quando terminam em `Z`).
CORS liberado. Licença CC BY 4.0.

- `estado.json`: `gerado`, `indicativo`, `estacao` (arredondada), `lancamento`, `sondagem` (último voo, mesmo formato do índice), `total_voos`.
- `sondagens/indice.json`: `voos[]` com `serial`, `inicio`, `lancamento` (00Z/12Z), `alt_max_m`, `pacotes_pu2tqf`,
  `pacotes_rede`, `estacoes_rede[]`, `indices{}`, `risco`, `leitura[]`.
- `sondagens/<serial>.json`: o mesmo, mais `perfil[]` (`alt`, `p`, `t`, `td`, `ur`, `vento_kmh`, `vento_de`),
  `vento{}` por nível, `inversoes[]`, `trilha[]` (`[lat, lon, alt]`), `trilha_pu2tqf[]`, `parcela[]`.
- `sondagens/sondagens.csv`: um voo por linha.
- `vivo.json`: `balao` no ar agora (`serial`, `lat`, `lon`, `alt_m`, `vel_v`, `temp`, `ur`, `trilha[]`) ou `null`.

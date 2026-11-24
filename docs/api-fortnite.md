# Fortnite Data API — estudo

Estudado em 24/11/2026 a partir do Swagger oficial (versão 1.1.0) e de chamadas reais.

- Base: `https://api.fortnite.com/ecosystem/v1`
- Documentação: https://api.fortnite.com/ecosystem/v1/docs
- Pública, sem autenticação, sem cabeçalhos de rate limit na resposta (ser educado mesmo assim: pausa entre chamadas).

## Endpoints

### Catálogo

| Endpoint | O que traz | Parâmetros |
|---|---|---|
| `GET /islands` | Lista de ilhas, **mais novas primeiro** | `size` (1–1000, padrão 100), `after` / `before` (cursor) |
| `GET /islands/{code}` | Metadados de uma ilha | — |
| `GET /genres` | Lista de gêneros (slug + nome) | — |

Metadados de ilha: `code`, `creatorCode`, `title`, `category` (marca, ex.: LEGO), `createdIn` (ex.: UEFN), `tags` (definidas pelo criador).

Gêneros disponíveis (13): `survival`, `strategy`, `sports-racing`, `simulation-tycoon`, `shooter`, `roleplaying-social`, `roguelike`, `party-mini-games`, `music-rhythm`, `horror`, `deathrun-platformer`, `battle-royale`, `adventure-rpg`.

### Métricas da ilha

| Endpoint | O que traz |
|---|---|
| `GET /islands/{code}/metrics` | Todas as métricas, intervalo **dia** (padrão: ontem e hoje) |
| `GET /islands/{code}/metrics/{interval}` | Todas as métricas no intervalo `day`, `hour` ou `minute` (minute = blocos de 10 min). Filtro `metrics=` repetível |
| `GET /islands/{code}/metrics/{interval}/{métrica}` | Uma métrica só: `peak-ccu`, `favorites`, `minutes-played`, `average-minutes-per-player`, `recommendations`, `unique-players`, `plays`, `retention` |

Parâmetros de data: `from` (inclusivo) e `to` (exclusivo), em ISO 8601 UTC, ex.: `2026-11-17T00:00:00.000Z`.
Padrões quando omitidos: dia = início de ontem; hora = últimas 24 h; minuto = últimos 60 min.

| Métrica (campo) | Significado | Restrição |
|---|---|---|
| `uniquePlayers` | Jogadores únicos no intervalo | — |
| `plays` | Sessões iniciadas (o mesmo jogador conta várias vezes) | — |
| `minutesPlayed` | Minutos jogados no total | — |
| `averageMinutesPerPlayer` | Minutos por jogador | Só `day` (e `hour` no endpoint geral) |
| `peakCCU` | Pico de jogadores simultâneos | — |
| `favorites` | Vezes que a ilha foi favoritada | 0 em alguns jogos da Epic |
| `recommendations` | Vezes que foi recomendada | 0 em alguns jogos da Epic |
| `retention` | `d1` e `d7` | **Só `day`** |

### Rankings por gênero (base do benchmark)

| Endpoint | O que traz | Parâmetros |
|---|---|---|
| `GET /genres/{slug}/rankings` | Ranking de ilhas do gênero num instante (snapshot por hora) | `at` (hora), `size`, `after`/`before` |
| `GET /islands/{code}/rankings` | Posição da ilha em cada gênero | Sem `from`/`to`: só o último snapshot. Com `from`/`to`: série por hora (até 7 dias) |

A resposta do ranking de gênero traz `total` (quantas ilhas o gênero tem no snapshot) e `snapshotAvailable` (se aquela hora foi importada).

### Ecossistema inteiro

| Endpoint | O que traz |
|---|---|
| `GET /metrics/{interval}` | `inMatchPeakCCU` e `inClientPeakCCU` de todo o Fortnite |

Útil para separar "a ilha caiu" de "o Fortnite inteiro caiu naquele dia".

## Formato das respostas

Cada métrica é uma lista de `{ "value": número ou null, "timestamp": "..." }`.
Retenção é uma lista de `{ "d1": ..., "d7": ..., "timestamp": "..." }`.
Listas paginadas trazem `links.next`, `meta.count` e `meta.page.nextCursor`.
Erro: HTTP 404 com `{ "errorCode", "errorMessage", "uuid" }` (ex.: código de ilha inexistente).

## O que os testes mostraram (e a documentação não deixa claro)

1. **Retenção vem como fração, não como contagem.** A documentação diz "número de jogadores", mas os valores reais são `0.09`, `0.15`… ou seja, 9%, 15%.
2. **O bucket do dia atual está incompleto.** Ex.: uma ilha teve 57.766 jogadores em 23/11 e "44.032" em 24/11 às 16h. O dia corrente precisa ser descartado na coleta.
3. **O último bucket por hora também é instável** (valor muito fora da série na hora corrente). Descartar a hora em andamento.
4. **`null` = menos de 5 jogadores únicos no intervalo** ou ilha ainda não lançada. Não é zero.
5. **D7 vem `null` para ilha com menos de 7 dias de vida.**
6. **O gênero é atribuído pela Epic** (vem dos rankings), as `tags` são do criador. São coisas diferentes.
7. Escala real de referência: o gênero Deathrun & Platformer tinha 18.219 ilhas ranqueadas em 24/11/2026 às 19h UTC.

## Implicações para o projeto

- **Coleta diária**, rodando depois da meia-noite UTC (21h em Brasília), pedindo o dia **anterior** completo.
- Rankings são por hora e somem em 7 dias: se quisermos a evolução de posição, coletar o ranking também (um snapshot por dia basta para começar).
- **Benchmark:** usar o mesmo gênero e uma faixa de posição parecida no ranking, em vez de escolher ilhas "no olho".
- O endpoint `/islands` lista o catálogo inteiro (as mais novas primeiro); não serve para achar ilhas de um criador. Os códigos das ilhas do amigo precisam vir dele.
- Métricas derivadas úteis, calculadas por nós:
  - sessões por jogador = `plays / uniquePlayers`
  - favoritos por 1.000 jogadores = `favorites / uniquePlayers * 1000`
  - recomendações por 1.000 jogadores = `recommendations / uniquePlayers * 1000`
  - minutos totais = `uniquePlayers * averageMinutesPerPlayer` (conferir com `minutesPlayed`)

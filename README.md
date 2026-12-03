# fortnite-uefn-analytics

Análise de desempenho de ilhas do Fortnite criadas no UEFN, com diagnóstico, benchmark e recomendações de melhoria orientadas por dados.

> Repositório privado. Dados e informações do criador das ilhas só são publicados com autorização dele.

## Objetivo

Para cada ilha analisada, entregar um relatório de diagnóstico que:

1. compara a ilha com ilhas parecidas (benchmark);
2. aponta **3 melhorias priorizadas**;
3. define a **métrica que prova** cada melhoria.

## Fontes de dados

| Fonte | Acesso | O que traz |
|---|---|---|
| [Fortnite Data API](https://api.fortnite.com/ecosystem/v1/docs) | Pública, sem autenticação | Minutos jogados, minutos por jogador, plays, favoritos, recomendações, pico de CCU, jogadores únicos, retenção D1/D7 (janelas de 10 min, 1 h e 24 h; histórico de 7 dias) |
| Creator Portal | Conta do criador | Funil impressões → cliques → plays, tempo ativo, retenção, teste A/B de thumbnail |
| Analytics Device (UEFN) | Configurado na ilha | Até 50 eventos próprios por ilha (checkpoint, morte, compra), dados diários |

Como a API guarda só 7 dias, a **coleta precisa ser diária**.

## Fluxo

```
coleta diária (API) → dados/coletas → src/coleta/processar_coletas.py → dados/brutos + dados/tratados → análise → relatorios/
```

## Estrutura

```
fortnite-uefn-analytics/
├── dados/
│   ├── coletas/       # exportações da coleta pelo navegador (não versionado)
│   ├── brutos/        # respostas da API como vieram (não versionado)
│   └── tratados/   # dados tratados (não versionado)
├── src/
│   ├── coleta/        # scripts de coleta da API
│   └── analise/       # tratamento e métricas
├── sql/               # consultas
├── notebooks/         # exploração e estudos
├── relatorios/        # diagnósticos por ilha
└── docs/              # decisões, notas de método
```

A pasta `Fortnite-UEFN/` (contexto e memória do projeto) fica dentro deste diretório, mas está no `.gitignore` e não vai para o GitHub.

## Como rodar

Requer Python 3.11+.

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

## Status

- [x] Repositório e estrutura
- [ ] Plano completo (perguntas de produto, métricas, cronograma de 6 semanas)
- [ ] Primeira chamada na API → `dados/brutos`
- [ ] Coleta diária automatizada
- [ ] Primeiro diagnóstico de ilha

"""Processa as coletas exportadas pelo navegador.

Lê cada dados/coletas/coleta_fortnite_AAAA-MM-DD.json ainda não processado e:
  1. guarda o arquivo como veio em dados/brutos/AAAA-MM-DD/_coleta_navegador.json;
  2. salva um JSON bruto por ilha em dados/brutos/AAAA-MM-DD/{codigo}.json (texto exato da API);
  3. atualiza dados/tratados/metricas_diarias.csv (chave codigo+data; a coleta mais recente substitui);
  4. acrescenta as chamadas em dados/log_coleta.csv;
  5. registra o arquivo em dados/coletas/_processadas.txt.

Rodar de novo não duplica nada. Vazios da API (null) viram campo vazio, nunca zero.
Uso: python src/coleta/processar_coletas.py
"""
import csv
import json
import pathlib
import shutil
from collections import Counter

RAIZ = pathlib.Path(__file__).resolve().parents[2]
DADOS = RAIZ / "dados"
COLETAS = DADOS / "coletas"
REGISTRO = COLETAS / "_processadas.txt"
TRATADO = DADOS / "tratados" / "metricas_diarias.csv"
LOG = DADOS / "log_coleta.csv"

CAMPOS = ["codigo", "data", "jogadores_unicos", "plays", "minutos_jogados", "min_por_jogador",
          "pico_ccu", "favoritos", "recomendacoes", "ret_d1", "ret_d7", "coletado_em"]
MAPA = {"uniquePlayers": "jogadores_unicos", "plays": "plays", "minutesPlayed": "minutos_jogados",
        "averageMinutesPerPlayer": "min_por_jogador", "peakCCU": "pico_ccu",
        "favorites": "favoritos", "recommendations": "recomendacoes"}


def vazio_se_nulo(v):
    return "" if v is None else v


def ja_processadas():
    if not REGISTRO.exists():
        return set()
    return {l.strip() for l in REGISTRO.read_text(encoding="utf-8").splitlines() if l.strip()}


def processar(arquivo, linhas):
    coleta = json.loads(arquivo.read_text(encoding="utf-8"))
    data_coleta = arquivo.stem.replace("coleta_fortnite_", "")
    pasta = DADOS / "brutos" / data_coleta
    pasta.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(arquivo, pasta / "_coleta_navegador.json")

    for codigo, texto in coleta["resultados"].items():
        (pasta / f"{codigo}.json").write_text(texto, encoding="utf-8")
        resposta = json.loads(texto)
        por_dia = {}
        for campo, coluna in MAPA.items():
            for ponto in resposta.get(campo, []):
                por_dia.setdefault(ponto["timestamp"][:10], {})[coluna] = vazio_se_nulo(ponto["value"])
        for ponto in resposta.get("retention", []):
            dia = por_dia.setdefault(ponto["timestamp"][:10], {})
            dia["ret_d1"] = vazio_se_nulo(ponto.get("d1"))
            dia["ret_d7"] = vazio_se_nulo(ponto.get("d7"))
        for data, valores in por_dia.items():
            linha = {c: "" for c in CAMPOS}
            linha.update(valores)
            linha.update(codigo=codigo, data=data, coletado_em=coleta.get("fim", ""))
            linhas[(codigo, data)] = linha

    novo_log = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if novo_log:
            w.writerow(["data_coleta", "ilha", "status_http", "tentativas", "observacao"])
        for l in coleta["log"]:
            obs = (l.get("obs") or "") + f" metodo=navegador from={coleta['from']} to={coleta['to']}"
            w.writerow([l["em"], l["ilha"], l["status"], l["tentativas"], obs.strip()])

    ok = sum(1 for l in coleta["log"] if l["status"] == 200)
    print(f"{arquivo.name}: {ok}/{len(coleta['log'])} ilhas com status 200, {coleta['from'][:10]} a {coleta['to'][:10]} (to exclusivo)")


def main():
    feitas = ja_processadas()
    # coletas já processadas antes deste script existir
    for arq in COLETAS.glob("coleta_fortnite_*.json"):
        if (DADOS / "brutos" / arq.stem.replace("coleta_fortnite_", "") / "_coleta_navegador.json").exists():
            feitas.add(arq.name)
    pendentes = sorted(a for a in COLETAS.glob("coleta_fortnite_*.json") if a.name not in feitas)
    if not pendentes:
        print("Nenhuma coleta nova.")
    linhas = {}
    if TRATADO.exists():
        linhas = {(r["codigo"], r["data"]): r for r in csv.DictReader(open(TRATADO, encoding="utf-8"))}
    for arq in pendentes:
        processar(arq, linhas)
        feitas.add(arq.name)
    with open(TRATADO, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        for chave in sorted(linhas):
            w.writerow({c: linhas[chave].get(c, "") for c in CAMPOS})
    REGISTRO.write_text("\n".join(sorted(feitas)) + "\n", encoding="utf-8")

    # validação
    rows = list(csv.DictReader(open(TRATADO, encoding="utf-8")))
    dups = sum(1 for v in Counter((r["codigo"], r["data"]) for r in rows).values() if v > 1)
    por_dia = Counter(r["data"] for r in rows)
    print(f"Base: {len(rows)} linhas, {len({r['codigo'] for r in rows})} ilhas, {min(por_dia)} a {max(por_dia)}, duplicatas: {dups}")
    print("Linhas por dia:", dict(sorted(por_dia.items())))


if __name__ == "__main__":
    main()

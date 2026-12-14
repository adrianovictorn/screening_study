#!/usr/bin/env python3
"""
Lê a base KTAS de Moon et al. (PLoS One 2019;14(9):e0216972, material S1/S2),
gera uma versão legível (códigos traduzidos) e um relatório de validação.

Saídas, na pasta da base:
  ktas_moon2019_legivel.csv   uma linha por paciente, rótulos em português
  validacao.md                checagens contra o artigo e de consistência interna
Uso: python -I validar_ktas.py
"""
import collections
import csv
import re
import zipfile
from pathlib import Path

PASTA = Path(__file__).parent / "bases" / "KTAS - Moon 2019 (PLOS ONE)"

ROTULOS = {
    "Group": {"1": "PS local", "2": "PS regional"},
    "Sex": {"1": "Feminino", "2": "Masculino"},
    "Arrival mode": {"1": "A pé", "2": "SAMU (119)", "3": "Carro próprio", "4": "Ambulância privada",
                     "5": "Transporte público/polícia", "6": "Cadeira de rodas", "7": "Outro"},
    "Injury": {"1": "Não", "2": "Sim"},
    "Mental": {"1": "Alerta", "2": "Responde à voz", "3": "Responde à dor", "4": "Inconsciente"},
    "Pain": {"1": "Sim", "2": "Não", "0": "Não"},  # S2 diz 2 = sem dor; a base usa 0 (553 casos, todos sem nota de dor)
    "Disposition": {"1": "Alta", "2": "Internação enfermaria", "3": "UTI", "4": "Alta a pedido",
                    "5": "Transferência", "6": "Óbito", "7": "Cirurgia a partir do PS"},
    "Error_group": {"1": "Sinais vitais", "2": "Exame físico", "3": "Psiquiátrico", "4": "Dor",
                    "5": "Consciência", "6": "Doença de base", "7": "Registro de outro PS",
                    "8": "Início dos sintomas", "9": "Outros", "0": ""},  # 0 = sem erro
    "mistriage": {"0": "Correta", "1": "Supertriagem", "2": "Subtriagem"},
}
NOMES = {
    "Group": "servico", "Sex": "sexo", "Age": "idade", "Patients number per hour": "pacientes_por_hora",
    "Arrival mode": "chegada", "Injury": "trauma", "Chief_complain": "queixa_principal",
    "Mental": "consciencia", "Pain": "dor", "NRS_pain": "nota_dor", "SBP": "PAS", "DBP": "PAD",
    "HR": "FC", "RR": "FR", "BT": "temperatura", "Saturation": "SpO2", "KTAS_RN": "KTAS_enfermeiro",
    "Diagnosis in ED": "diagnostico_PS (pos-triagem)", "Disposition": "destino (pos-triagem)",
    "KTAS_expert": "KTAS_especialista", "Error_group": "motivo_erro",
    "Length of stay_min": "permanencia_min (pos-triagem)", "KTAS duration_min": "duracao_triagem_min",
    "mistriage": "erro_enfermeiro",
}
FAIXAS = {"Age": (16, 110), "SBP": (40, 260), "DBP": (20, 160), "HR": (20, 220), "RR": (5, 60),
          "BT": (33, 42), "Saturation": (50, 100), "NRS_pain": (0, 10)}


def ler_xlsx(caminho):
    z = zipfile.ZipFile(caminho)
    ss = [re.sub(r"<[^>]+>", "", x) for x in
          re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf-8"), re.S)]
    linhas = []
    for r in re.findall(r"<row[^>]*>(.*?)</row>", z.read("xl/worksheets/sheet1.xml").decode("utf-8"), re.S):
        d = {}
        for ref, attrs, v in re.findall(r'<c r="([A-Z]+)\d+"([^>]*)>.*?<v>(.*?)</v>', r):
            d[ref] = ss[int(v)] if 't="s"' in attrs else v
        linhas.append(d)
    cab = linhas[0]
    return [{cab[k].strip(): d.get(k, "") for k in cab} for d in linhas[1:]], [cab[k].strip() for k in cab]


def traduz(c, v):
    v = ROTULOS.get(c, {}).get(v, v)
    return {"측불": "não mensurável", "#NULL!": ""}.get(v, v)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def kappa_ponderado(a, b, k=5, peso="linear"):
    n = len(a)
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[x - 1][y - 1] += 1
    ma = [sum(obs[i]) for i in range(k)]
    mb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    w = lambda i, j: abs(i - j) / (k - 1) if peso == "linear" else ((i - j) / (k - 1)) ** 2
    o = sum(w(i, j) * obs[i][j] for i in range(k) for j in range(k)) / n
    e = sum(w(i, j) * ma[i] * mb[j] for i in range(k) for j in range(k)) / n ** 2
    return 1 - o / e


def main():
    dados, cab = ler_xlsx(PASTA / "S1.xlsx")
    rel = ["# Validação da base KTAS (Moon et al., 2019)", "",
           f"Arquivo: S1.xlsx do material suplementar. {len(dados)} registros, {len(cab)} colunas.", ""]

    # 1. contra o artigo
    rn = [int(d["KTAS_RN"]) for d in dados]
    ex = [int(d["KTAS_expert"]) for d in dados]
    erro = collections.Counter(d["mistriage"] for d in dados)
    kl, kq = kappa_ponderado(rn, ex), kappa_ponderado(rn, ex, peso="quadratico")
    rel += ["## 1. Conferência com o artigo", "",
            "| Item | Artigo | Base | Confere |", "|---|---|---|---|",
            f"| Registros | 1267 | {len(dados)} | {'sim' if len(dados) == 1267 else 'NÃO'} |",
            f"| Discordâncias | 186 | {erro['1'] + erro['2']} | {'sim' if erro['1'] + erro['2'] == 186 else 'NÃO'} |",
            f"| Subtriagem | 131 | {erro['2']} | {'sim' if erro['2'] == 131 else 'NÃO'} |",
            f"| Supertriagem | 55 | {erro['1']} | {'sim' if erro['1'] == 55 else 'NÃO'} |",
            f"| Kappa ponderado | 0,83 | linear {kl:.3f}; quadrático {kq:.3f} | ver nota |", "",
            "Nota: o artigo não diz qual peso usou no kappa.", ""]

    # 2. consistência interna do rótulo de erro
    incons = []
    for i, d in enumerate(dados, 2):
        a, b, m = int(d["KTAS_RN"]), int(d["KTAS_expert"]), d["mistriage"]
        esperado = "0" if a == b else ("1" if a < b else "2")  # nível menor = mais urgente
        if m != esperado:
            incons.append(f"linha {i}: enfermeiro {a}, especialista {b}, mistriage {m} (esperado {esperado})")
    sem_motivo = [i for i, d in enumerate(dados, 2) if d["mistriage"] != "0" and not d["Error_group"].strip()]
    rel += ["## 2. Consistência do rótulo de erro", "",
            "Regra: igual → 0; enfermeiro mais urgente (nível menor) → 1, supertriagem; menos urgente → 2, subtriagem.", "",
            f"- Linhas que violam a regra: {len(incons)}"] + [f"  - {x}" for x in incons[:30]] + [
            f"- Erros sem motivo registrado: {len(sem_motivo)}", ""]

    # 3. valores faltantes e fora de faixa
    rel += ["## 3. Faltantes e valores implausíveis", "", "| Coluna | Vazios ou não numéricos | Fora da faixa | Faixa usada | Exemplos |", "|---|---|---|---|---|"]
    for c, (lo, hi) in FAIXAS.items():
        vals = [d[c] for d in dados]
        nao_num = [v for v in vals if num(v) is None]
        fora = [v for v in vals if num(v) is not None and not lo <= num(v) <= hi]
        ex_ = ", ".join(sorted(set(nao_num + fora), key=str)[:6])
        rel.append(f"| {c} | {len(nao_num)} | {len(fora)} | {lo}–{hi} | {ex_} |")
    vazios = {c: sum(1 for d in dados if not str(d[c]).strip()) for c in cab}
    rel += ["", "Colunas com células vazias: " + (", ".join(f"{c} ({n})" for c, n in vazios.items() if n) or "nenhuma"), ""]

    # 4. códigos fora do dicionário
    rel += ["## 4. Códigos fora do dicionário (S2)", ""]
    for c, mapa in ROTULOS.items():
        fora = collections.Counter(d[c] for d in dados if d[c] not in mapa and d[c].strip())
        rel.append(f"- {c}: {dict(fora) if fora else 'ok'}")
    rel += ["", "Interpretação: em Pain, o código 0 aparece em todos os 553 casos sem nota de dor, então foi lido como \"sem dor\" (o S2 diz 2). "
            "Em Error_group, 0 = sem erro (os 1.081 casos corretos). Nos sinais vitais, \"측불\" é coreano para \"não mensurável\".", ""]

    # 5. distribuições
    rel += ["## 5. Distribuição dos níveis", "", "| Nível | Enfermeiro | Especialista |", "|---|---|---|"]
    crn, cex = collections.Counter(rn), collections.Counter(ex)
    rel += [f"| {k} | {crn[k]} | {cex[k]} |" for k in range(1, 6)]
    rel += ["", "Matriz enfermeiro (linhas) × especialista (colunas):", "", "| | E1 | E2 | E3 | E4 | E5 |", "|---|---|---|---|---|---|"]
    for i in range(1, 6):
        rel.append(f"| N{i} | " + " | ".join(str(sum(1 for a, b in zip(rn, ex) if a == i and b == j)) for j in range(1, 6)) + " |")
    rel += ["", "Motivos de erro (Error_group):", ""]
    for k, n in collections.Counter(d["Error_group"] for d in dados if d["mistriage"] != "0").most_common():
        rel.append(f"- {ROTULOS['Error_group'].get(k, k or '(vazio)')}: {n}")
    rel.append("")

    # 6. utilidade para o paciente simulado
    curtas = sum(1 for d in dados if len(d["Chief_complain"].split()) <= 3)
    rel += ["## 6. Utilidade para o paciente simulado", "",
            f"- Queixas com até 3 palavras: {curtas} de {len(dados)}.",
            f"- Queixas distintas: {len(set(d['Chief_complain'].strip().lower() for d in dados))}.",
            "- Diagnóstico, destino e permanência são posteriores à triagem: não podem entrar na ficha do paciente.", ""]

    (PASTA / "validacao.md").write_text("\n".join(rel), encoding="utf-8")

    with open(PASTA / "ktas_moon2019_legivel.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id"] + [NOMES.get(c, c) for c in cab])
        for i, d in enumerate(dados, 1):
            w.writerow([i] + [traduz(c, d[c]) for c in cab])
    print("ok:", len(dados), "registros")


if __name__ == "__main__":
    main()

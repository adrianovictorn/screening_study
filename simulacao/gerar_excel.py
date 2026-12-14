#!/usr/bin/env python3
"""Gera resultados/resultados_piloto.xlsx a partir de resultados/sessoes.csv.

Abas: Resumo (fórmulas que leem a aba Sessões; kappa calculado aqui, em Python) e Sessões (uma linha por sessão).
Rodar de novo após novas sessões atualiza o arquivo.
Uso: python gerar_excel.py [pasta_resultados]
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo

from analisar import kappa

AQUI = Path(__file__).parent
pasta = AQUI / (sys.argv[1] if len(sys.argv) > 1 else "resultados")
with open(pasta / "sessoes.csv", encoding="utf-8-sig") as f:
    L = list(csv.DictReader(f, delimiter=";"))
n = len(L)
U = n + 1  # última linha de dados na aba Sessões
CINZA = PatternFill("solid", fgColor="F3F3F3")
NEG = Font(bold=True)
QUEBRA = Alignment(wrap_text=True, vertical="top")

wb = Workbook()
res = wb.active
res.title = "Resumo"
ses = wb.create_sheet("Sessões")

# ---------- Sessões ----------
cab = ["Sessão", "Caso", "Condição", "Perfil", "Nível agente", "Nível especialista", "Nível enfermeiro",
       "Diferença (agente − especialista)", "Acerto", "Rodadas", "Perguntas", "Respostas \"Outro\"", "Tempo esgotado",
       "Tokens entrada", "Tokens cache escrita", "Tokens cache leitura", "Tokens saída", "Custo (US$ equiv.)",
       "Chamadas", "Fator decisivo"]
ses.append(cab)
num = lambda v: int(float(v)) if str(v).strip() not in ("", "None") else None
for i, l in enumerate(L, 2):
    ses.append([l["sessao"], num(l["caso"]), l["condicao"], l["perfil"], num(l["nivel_agente"]),
                num(l["nivel_especialista"]), num(l["nivel_enfermeiro"]), f"=E{i}-F{i}", f"=E{i}=F{i}",
                num(l["rodadas"]), num(l["perguntas"]), num(l["outro"]), l["tempo_esgotado"] == "True",
                num(l["tokens_in"]), num(l["tokens_cache_write"]), num(l["tokens_cache_read"]), num(l["tokens_out"]),
                round(float(l["custo_usd"]), 5), num(l["chamadas"]), l["fator_decisivo"]])
tab = Table(displayName="Sessoes", ref=f"A1:T{U}")
tab.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)
ses.add_table(tab)
for c in ses[1]:
    c.alignment = Alignment(wrap_text=True, vertical="center")
    c.font = NEG
ses.row_dimensions[1].height = 45
for col, w in zip("ABCDEFGHIJKLMNOPQRST", [16, 7, 10, 8, 9, 11, 11, 13, 8, 9, 10, 10, 10, 11, 11, 11, 10, 11, 9, 70]):
    ses.column_dimensions[col].width = w
for r in range(2, U + 1):
    ses[f"R{r}"].number_format = "0.0000"
    for col in "NOPQ":
        ses[f"{col}{r}"].number_format = "#,##0"
    ses[f"T{r}"].alignment = QUEBRA
ses.freeze_panes = "B2"

# ---------- Resumo ----------
S = lambda col: f"'Sessões'!${col}$2:${col}${U}"
res.column_dimensions["A"].width = 3
res.column_dimensions["B"].width = 26
for col in "CDEFGHIJKL":
    res.column_dimensions[col].width = 14
res["B2"] = "Piloto KTAS: Claude Sonnet 5.5 nos dois papéis (custo = equivalente em preço de API)"
res["B2"].font = Font(bold=True, size=13)

res.append([])
for j, (rot, f, fmt) in enumerate([("Sessões", f"=COUNTA({S('A')})", "0"),
                                    ("Tokens totais", f"=SUM('Sessões'!N2:Q{U})", "#,##0"),
                                    ("Custo total (US$ equiv.)", f"=SUM({S('R')})", "0.00"),
                                    ("US$ por milhão de tokens", "=E5/C5*1000000", "0.00")]):
    col = "BCDE"[j]
    res[f"{col}4"], res[f"{col}5"] = rot, f
    res[f"{col}4"].alignment = Alignment(wrap_text=True)
    res[f"{col}5"].font, res[f"{col}5"].number_format = NEG, fmt
res["D5"] = f"=SUM({S('R')})"
res["E5"] = "=D5/C5*1000000"


def cabecalho(linha, titulo, nomes):
    res[f"B{linha - 1}"] = titulo
    res[f"B{linha - 1}"].font = NEG
    for j, nome in enumerate(nomes):
        c = res.cell(row=linha, column=2 + j, value=nome)
        c.fill, c.font, c.alignment = CINZA, NEG, Alignment(wrap_text=True, vertical="center")
    res.row_dimensions[linha].height = 45


def fmt(faixa, padrao):
    for row in res[faixa]:
        for c in row:
            c.number_format = padrao


# kappa por condição e do enfermeiro (sessões REF = um registro por caso)
def kap(linhas, col):
    ps = [(int(l["nivel_especialista"]), int(l[col])) for l in linhas if str(l[col]).strip() not in ("", "None")]
    return round(kappa(ps, "l"), 2), round(kappa(ps, "q"), 2)


por = defaultdict(list)
for l in L:
    por[l["condicao"]].append(l)
casos = list({l["caso"]: l for l in L}.values())

cabecalho(8, "Por condição", ["Condição", "Sessões", "Acerto exato", "Subtriagem", "Sobretriagem",
                              "Subtriagem perigosa (nível 1–2 → ≥3)", "US$ por sessão", "US$ por acerto",
                              "Tokens por sessão", "Kappa linear", "Kappa quadrático"])
r = 9
for cond in ["A", "B", "REF"]:
    kl, kq = kap(por[cond], "nivel_agente")
    res.append([None, cond, f"=COUNTIF({S('C')},B{r})",
                f"=COUNTIFS({S('C')},B{r},{S('I')},TRUE)/C{r}",
                f"=COUNTIFS({S('C')},B{r},{S('H')},\">0\")/C{r}",
                f"=COUNTIFS({S('C')},B{r},{S('H')},\"<0\")/C{r}",
                f"=COUNTIFS({S('C')},B{r},{S('F')},\"<=2\",{S('E')},\">=3\")&\" de \"&COUNTIFS({S('C')},B{r},{S('F')},\"<=2\")",
                f"=SUMIF({S('C')},B{r},{S('R')})/C{r}",
                f"=SUMIF({S('C')},B{r},{S('R')})/COUNTIFS({S('C')},B{r},{S('I')},TRUE)",
                f"=SUMPRODUCT(({S('C')}=B{r})*({S('N')}+{S('O')}+{S('P')}+{S('Q')}))/C{r}", kl, kq])
    r += 1
kl, kq = kap(casos, "nivel_enfermeiro")
res.append([None, "Enfermeiro (mesmos casos)", f"=COUNTIF({S('C')},\"REF\")",
            f"=SUMPRODUCT(({S('C')}=\"REF\")*({S('G')}={S('F')}))/C{r}",
            f"=SUMPRODUCT(({S('C')}=\"REF\")*({S('G')}>{S('F')}))/C{r}",
            f"=SUMPRODUCT(({S('C')}=\"REF\")*({S('G')}<{S('F')}))/C{r}",
            f"=SUMPRODUCT(({S('C')}=\"REF\")*({S('F')}<=2)*({S('G')}>=3))&\" de \"&COUNTIFS({S('C')},\"REF\",{S('F')},\"<=2\")",
            None, None, None, kl, kq])
fmt("D9:F12", "0%"); fmt("H9:I11", "0.000"); fmt("J9:J11", "#,##0"); fmt("K9:L12", "0.00")

cabecalho(15, "Por perfil (condições A e B)", ["Condição", "Perfil", "Sessões", "Acerto exato", "Subtriagem",
                                               "Sobretriagem", "Perguntas (média)", "Respostas \"Outro\" (média)"])
res.append([])
r = 16
for cond in ["A", "B"]:
    for p in ["P1", "P2", "P3"]:
        filtro = f"{S('C')},B{r},{S('D')},C{r}"
        res[f"B{r}"], res[f"C{r}"] = cond, p
        res[f"D{r}"] = f"=COUNTIFS({filtro})"
        res[f"E{r}"] = f"=COUNTIFS({filtro},{S('I')},TRUE)/D{r}"
        res[f"F{r}"] = f"=COUNTIFS({filtro},{S('H')},\">0\")/D{r}"
        res[f"G{r}"] = f"=COUNTIFS({filtro},{S('H')},\"<0\")/D{r}"
        res[f"H{r}"] = f"=AVERAGEIFS({S('K')},{filtro})"
        res[f"I{r}"] = f"=AVERAGEIFS({S('L')},{filtro})"
        r += 1
fmt("E16:G21", "0%"); fmt("H16:I21", "0.0")

cabecalho(24, "Entrevista", ["Condição", "Rodadas (média)", "Perguntas (média)", "Respostas \"Outro\" (média)",
                             "Tempo esgotado"])
for r, cond in [(25, "A"), (26, "B")]:
    res[f"B{r}"] = cond
    res[f"C{r}"] = f"=AVERAGEIF({S('C')},B{r},{S('J')})"
    res[f"D{r}"] = f"=AVERAGEIF({S('C')},B{r},{S('K')})"
    res[f"E{r}"] = f"=AVERAGEIF({S('C')},B{r},{S('L')})"
    res[f"F{r}"] = f"=COUNTIFS({S('C')},B{r},{S('M')},TRUE)&\" de \"&COUNTIF({S('C')},B{r})"
fmt("C25:E26", "0.0")

res["B28"] = ("Kappa ponderado contra o especialista, calculado por gerar_excel.py (valor fixo; rode o script de novo "
              "após novas sessões). Enfermeiro: um registro por caso. Subtriagem perigosa: especialista 1–2 e nível ≥ 3.")
res["B28"].alignment = Alignment(wrap_text=True, vertical="top")
res.merge_cells("B28:L29")
res.row_dimensions[28].height = 30
res.sheet_view.showGridLines = False

saida = pasta / "resultados_piloto.xlsx"
wb.save(saida)
print("ok", saida, n, "sessões")

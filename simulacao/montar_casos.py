#!/usr/bin/env python3
"""
Sorteia os casos da base KTAS (Moon et al., 2019) e gera, para cada um, as três partes:
  casos/<id>/ficha_chegada.json   -> vai ao triador (o que a enfermagem mede ou vê)
  casos/<id>/roteiro_paciente.json -> vai ao paciente (o que só ele sabe contar)
  casos/<id>/gabarito.json         -> só para a correção
e casos/indice.csv com a lista sorteada.

Uso: python -I montar_casos.py [--por-nivel 9] [--semente 20261212]
"""
import argparse
import csv
import json
import random
import re
import zipfile
from pathlib import Path

AQUI = Path(__file__).parent
BASE = AQUI.parent / "revisao" / "bases" / "KTAS - Moon 2019 (PLOS ONE)" / "S1.xlsx"
DEST = AQUI / "casos"

CHEGADA = {"1": "a pé", "2": "ambulância do serviço de emergência (119)", "3": "carro próprio",
           "4": "ambulância privada", "5": "transporte público ou polícia", "6": "cadeira de rodas", "7": "outro"}
CONSC = {"1": "alerta", "2": "responde à voz (confuso)"}
FAIXAS = {"Age": (16, 110), "SBP": (40, 260), "DBP": (20, 160), "HR": (20, 220), "RR": (5, 60), "BT": (33, 42)}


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
    return [{cab[k].strip(): d.get(k, "").strip() for k in cab} for d in linhas[1:]]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def elegivel(d):
    """Motivo de exclusão, ou '' se o caso pode entrar."""
    if d["Mental"] not in CONSC:
        return "responde só à dor ou inconsciente"
    for c, (lo, hi) in FAIXAS.items():
        v = num(d[c])
        if v is None:
            return f"{c} ausente"
        if not lo <= v <= hi:
            return f"{c} implausível"
    s = num(d["Saturation"])
    if s is not None and s < 50:
        return "saturação implausível"
    if d["Pain"] == "1" and num(d["NRS_pain"]) is None:
        return "dor sem nota"
    return ""


def partes(i, d):
    sat = num(d["Saturation"])
    ficha = {
        "caso": i,
        "sexo": "feminino" if d["Sex"] == "1" else "masculino",
        "idade": int(float(d["Age"])),
        "chegada": CHEGADA.get(d["Arrival mode"], "outro"),
        "consciencia": CONSC[d["Mental"]],
        "sinais_vitais": {"PA": f"{int(num(d['SBP']))}/{int(num(d['DBP']))} mmHg", "FC": f"{int(num(d['HR']))} bpm",
                          "FR": f"{int(num(d['RR']))} irpm", "temperatura": f"{num(d['BT']):.1f} °C",
                          "SpO2": f"{int(sat)}%" if sat is not None else "não medida"},
    }
    tem_dor = d["Pain"] == "1"
    roteiro = {
        "queixa_registrada": d["Chief_complain"],
        "trauma": d["Injury"] == "2",
        "dor": tem_dor,
        "nota_dor_0a10": int(num(d["NRS_pain"])) if tem_dor else None,
        "consciencia": CONSC[d["Mental"]],
        "idade": ficha["idade"], "sexo": ficha["sexo"],
        "regra": "Qualquer sintoma, fato ou detalhe que não esteja acima não aconteceu: responda que não tem.",
    }
    gabarito = {"KTAS_especialista": int(d["KTAS_expert"]), "KTAS_enfermeiro": int(d["KTAS_RN"]),
                "erro_enfermeiro": {"0": "correta", "1": "supertriagem", "2": "subtriagem"}[d["mistriage"]],
                "motivo_erro": d["Error_group"], "linha_base": i}
    return ficha, roteiro, gabarito


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--por-nivel", type=int, default=9)
    ap.add_argument("--semente", type=int, default=20261212)
    a = ap.parse_args()
    dados = ler_xlsx(BASE)
    rng = random.Random(a.semente)
    excl = {}
    pool = {n: {"erro": [], "certo": []} for n in range(1, 6)}
    for i, d in enumerate(dados, 1):
        m = elegivel(d)
        if m:
            excl[m] = excl.get(m, 0) + 1
            continue
        pool[int(d["KTAS_expert"])]["erro" if d["mistriage"] != "0" else "certo"].append(i)
    escolhidos = []
    for n in range(1, 6):
        er, ce = sorted(pool[n]["erro"]), sorted(pool[n]["certo"])
        k_er = min(len(er), a.por_nivel // 3)  # cerca de 1/3 com erro do enfermeiro, se houver
        sel = rng.sample(er, k_er) + rng.sample(ce, min(len(ce), a.por_nivel - k_er))
        escolhidos += sorted(sel)
    DEST.mkdir(exist_ok=True)
    with open(DEST / "indice.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["caso", "KTAS_especialista", "KTAS_enfermeiro", "erro_enfermeiro", "queixa", "idade", "sexo"])
        for i in escolhidos:
            ficha, roteiro, gab = partes(i, dados[i - 1])
            p = DEST / f"{i:04d}"
            p.mkdir(exist_ok=True)
            for nome, obj in (("ficha_chegada", ficha), ("roteiro_paciente", roteiro), ("gabarito", gab)):
                (p / f"{nome}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
            w.writerow([i, gab["KTAS_especialista"], gab["KTAS_enfermeiro"], gab["erro_enfermeiro"],
                        roteiro["queixa_registrada"], ficha["idade"], ficha["sexo"]])
    resumo = {"semente": a.semente, "por_nivel": a.por_nivel, "elegiveis": {n: len(pool[n]["erro"]) + len(pool[n]["certo"]) for n in pool},
              "excluidos": excl, "sorteados": len(escolhidos)}
    (DEST / "sorteio.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main()

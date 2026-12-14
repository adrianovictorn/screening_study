#!/usr/bin/env python3
"""
Junta os resultados brutos (resultados/*.json), remove duplicatas e gera triagem.csv,
a planilha em que cada registro recebe as decisões de triagem.

Chave de duplicata, nesta ordem: DOI, PMID/ID da base, título normalizado.
Uso: python deduplicar.py
"""
import csv
import json
import re
import unicodedata
from pathlib import Path

AQUI = Path(__file__).parent


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def main():
    regs = {}
    chaves = {}
    brutos = 0
    for arq in sorted((AQUI / "resultados").glob("B*_*.json")):
        bloco = arq.stem.split("_")[0]
        for r in json.loads(arq.read_text(encoding="utf-8")):
            brutos += 1
            ks = [k for k in (("doi", r["doi"].lower()) if r["doi"] else None,
                              ("id", r["base"] + r["id"]) if r["id"] else None,
                              ("t", norm(r["titulo"]))) if k and k[1]]
            alvo = next((chaves[k] for k in ks if k in chaves), None)
            if alvo is None:
                alvo = len(regs) + 1
                regs[alvo] = {**r, "blocos": set(), "bases": set()}
            for k in ks:
                chaves[k] = alvo
            d = regs[alvo]
            d["blocos"].add(bloco)
            d["bases"].add(r["base"])
            for c in ("doi", "pmcid", "resumo"):
                if not d.get(c) and r.get(c):
                    d[c] = r[c]
    campos = ["rid", "blocos", "bases", "id", "ano", "titulo", "revista", "doi", "pmcid", "tipos",
              "decisao_titulo", "decisao_resumo", "motivo_exclusao", "texto_completo", "incluido_final"]
    with open(AQUI / "triagem.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";", extrasaction="ignore")
        w.writeheader()
        for rid, d in regs.items():
            w.writerow({**d, "rid": rid, "blocos": " ".join(sorted(d["blocos"])), "bases": " ".join(sorted(d["bases"]))})
    (AQUI / "resultados" / "registros.json").write_text(json.dumps(
        {rid: {**d, "blocos": sorted(d["blocos"]), "bases": sorted(d["bases"])} for rid, d in regs.items()},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"brutos={brutos} unicos={len(regs)} duplicatas={brutos - len(regs)}")


if __name__ == "__main__":
    main()

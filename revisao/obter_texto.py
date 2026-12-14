#!/usr/bin/env python3
"""
Baixa o texto completo dos estudos elegíveis (decisoes_resumo.json) e salva em
texto_completo/<rid>.txt, sem a lista de referências.

Fontes, nesta ordem:
  1. Europe PMC fullTextXML (artigos com PMCID e preprints PPR com texto completo)
  2. arXiv (PDF convertido com pdftotext)
Registra a disponibilidade em texto_completo/disponibilidade.csv.
Uso: python obter_texto.py
"""
import csv
import json
import re
import subprocess
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

from buscar import get

AQUI = Path(__file__).parent
DEST = AQUI / "texto_completo"


def xml_para_texto(raw):
    x = ET.fromstring(raw)
    partes = []
    titulo = x.find(".//article-meta//article-title")
    if titulo is not None:
        partes.append("# " + "".join(titulo.itertext()))
    for ab in x.findall(".//article-meta/abstract"):
        partes.append("## Abstract\n" + " ".join("".join(p.itertext()) for p in ab.iter("p")))
    body = x.find(".//body")
    if body is not None:
        for el in body.iter():
            if el.tag == "title":
                partes.append("\n## " + "".join(el.itertext()).strip())
            elif el.tag == "p":
                partes.append("".join(el.itertext()).strip())
            elif el.tag in ("table-wrap",):
                cap = el.find(".//caption")
                if cap is not None:
                    partes.append("[Tabela] " + " ".join("".join(cap.itertext()).split()))
    return "\n".join(p for p in partes if p)


def pmcid_por_pmid(pmid):
    q = urllib.parse.urlencode({"query": f"EXT_ID:{pmid} AND SRC:MED", "format": "json", "resultType": "core"})
    d = json.loads(get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + q))
    res = d.get("resultList", {}).get("result", [])
    return (res[0].get("pmcid", ""), res[0].get("isOpenAccess", ""), res[0].get("doi", "")) if res else ("", "", "")


def europepmc_full(ident):
    try:
        return xml_para_texto(get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{ident}/fullTextXML", tentativas=2))
    except Exception:
        return ""


def arxiv_full(aid):
    pdf = DEST / f"_tmp_{aid}.pdf"
    pdf.write_bytes(get(f"https://arxiv.org/pdf/{aid}"))
    txt = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(pdf), "-"], capture_output=True).stdout.decode("utf-8", "replace")
    pdf.unlink()
    # corta a lista de referências
    m = re.search(r"\n\s*(References|REFERENCES|Bibliography)\s*\n", txt)
    return txt[: m.start()] if m else txt


def main():
    DEST.mkdir(exist_ok=True)
    reg = json.loads((AQUI / "resultados" / "registros.json").read_text(encoding="utf-8"))
    sel = json.loads((AQUI / "decisoes_resumo.json").read_text(encoding="utf-8"))["elegiveis_rid"]
    linhas = []
    for bloco, rids in sel.items():
        for rid in rids:
            r = reg[str(rid)]
            if (DEST / f"{rid}.txt").exists():
                texto = (DEST / f"{rid}.txt").read_text(encoding="utf-8")
                linhas.append({"rid": rid, "bloco": bloco, "base": r["base"], "id": r["id"], "doi": r.get("doi", ""), "fonte": "ja baixado", "caracteres": len(texto), "texto_completo": "sim", "titulo": r["titulo"]})
                continue
            fonte, texto, pmcid, doi = "", "", r.get("pmcid", ""), r.get("doi", "")
            if r["base"] == "PubMed" and not pmcid:
                pmcid, _, doi2 = pmcid_por_pmid(r["id"])
                doi = doi or doi2
            if pmcid:
                texto, fonte = europepmc_full(pmcid), f"EuropePMC {pmcid}"
            elif r["base"] == "EuropePMC":
                texto, fonte = europepmc_full(r["id"]), f"EuropePMC {r['id']}"
            elif r["base"] == "arXiv":
                texto, fonte = arxiv_full(r["id"]), f"arXiv {r['id']}"
            ok = len(texto) > 3000
            if ok:
                (DEST / f"{rid}.txt").write_text(texto, encoding="utf-8")
            linhas.append({"rid": rid, "bloco": bloco, "base": r["base"], "id": r["id"], "doi": doi,
                           "fonte": fonte, "caracteres": len(texto), "texto_completo": "sim" if ok else "nao",
                           "titulo": r["titulo"]})
            print(rid, bloco, fonte or "-", len(texto))
            time.sleep(1)
    with open(DEST / "disponibilidade.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    main()

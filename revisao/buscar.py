#!/usr/bin/env python3
"""
Executa as strings de busca da revisão e salva os resultados brutos.

Bases: PubMed (E-utilities), Europe PMC (preprints e literatura em português), arXiv.
Uso:  python buscar.py            -> resultados/<bloco>_<base>.json + resultados/contagens.csv
As strings estão em strings.json (fonte única, também transcrita em PROTOCOLO_BUSCA.md).
"""
import csv
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

AQUI = Path(__file__).parent
SAIDA = AQUI / "resultados"
UA = {"User-Agent": "revisao-literatura-script/1.0"}


def get(url, tentativas=6):
    for n in range(tentativas):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:  # 503, timeout: a base é instável; espera crescente
            if n == tentativas - 1:
                raise
            print(f"  tentativa {n + 1} falhou ({e}); nova tentativa")
            time.sleep(5 * (n + 1))


def pubmed(q, maxn):
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    s = json.loads(get(base + "esearch.fcgi?" + urllib.parse.urlencode(
        {"db": "pubmed", "term": q, "retmode": "json", "retmax": maxn, "sort": "relevance"})))
    total, ids = int(s["esearchresult"]["count"]), s["esearchresult"]["idlist"]
    regs = []
    for i in range(0, len(ids), 100):
        time.sleep(0.4)
        x = ET.fromstring(get(base + "efetch.fcgi?" + urllib.parse.urlencode(
            {"db": "pubmed", "id": ",".join(ids[i:i + 100]), "retmode": "xml"})))
        for art in x.findall(".//PubmedArticle"):
            g = lambda p: (art.findtext(p) or "").strip()
            abst = " ".join("".join(a.itertext()) for a in art.findall(".//Abstract/AbstractText"))
            aid = {a.get("IdType"): a.text for a in art.findall("./PubmedData/ArticleIdList/ArticleId")}  # só os IDs do próprio artigo, não das referências
            regs.append({
                "base": "PubMed", "id": g(".//PMID"), "titulo": "".join(art.find(".//ArticleTitle").itertext()),
                "ano": g(".//PubDate/Year") or g(".//PubDate/MedlineDate")[:4],
                "revista": g(".//Journal/Title"), "doi": aid.get("doi", ""), "pmcid": aid.get("pmc", ""),
                "tipos": "; ".join(t.text for t in art.findall(".//PublicationType")), "resumo": abst,
            })
    return total, regs


def europepmc(q, maxn):
    brutos, cursor, total = [], "*", 0
    while len(brutos) < maxn:
        url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
            {"query": q, "format": "json", "pageSize": 25, "resultType": "core", "cursorMark": cursor})
        d = json.loads(get(url))
        total = d.get("hitCount", 0)
        pagina = d.get("resultList", {}).get("result", [])
        brutos += pagina
        if not pagina or d.get("nextCursorMark") in (None, cursor):
            break
        cursor = d["nextCursorMark"]
        time.sleep(1)
    regs = [{
        "base": "EuropePMC", "id": r.get("id", ""), "titulo": r.get("title", ""), "ano": r.get("pubYear", ""),
        "revista": (r.get("journalInfo") or {}).get("journal", {}).get("title", "") or r.get("bookOrReportDetails", {}).get("publisher", ""),
        "doi": r.get("doi", ""), "pmcid": r.get("pmcid", ""), "tipos": r.get("source", "") + ("; preprint" if r.get("source") == "PPR" else ""),
        "resumo": r.get("abstractText", ""),
    } for r in brutos[:maxn]]
    return total, regs


def arxiv(q, maxn):
    url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"search_query": q, "max_results": maxn, "sortBy": "relevance"})
    ns = {"a": "http://www.w3.org/2005/Atom", "o": "http://a9.com/-/spec/opensearch/1.1/"}
    x = ET.fromstring(get(url))
    total = int(x.findtext("o:totalResults", "0", ns))
    regs = [{
        "base": "arXiv", "id": e.findtext("a:id", "", ns).rsplit("/", 1)[-1], "titulo": " ".join(e.findtext("a:title", "", ns).split()),
        "ano": e.findtext("a:published", "", ns)[:4], "revista": "arXiv", "doi": "", "pmcid": "", "tipos": "preprint",
        "resumo": " ".join(e.findtext("a:summary", "", ns).split()),
    } for e in x.findall("a:entry", ns)]
    return total, regs


FUN = {"PubMed": pubmed, "EuropePMC": europepmc, "arXiv": arxiv}


def main():
    SAIDA.mkdir(exist_ok=True)
    blocos = json.loads((AQUI / "strings.json").read_text(encoding="utf-8"))
    linhas = []
    for b in blocos:
        for busca in b["buscas"]:
            total, regs = FUN[busca["base"]](busca["string"], busca.get("max", 200))
            (SAIDA / f"{b['bloco']}_{busca['base']}.json").write_text(
                json.dumps(regs, ensure_ascii=False, indent=1), encoding="utf-8")
            linhas.append({"data": date.today().isoformat(), "bloco": b["bloco"], "base": busca["base"],
                           "total_na_base": total, "recuperados": len(regs)})
            print(b["bloco"], busca["base"], total, len(regs))
            time.sleep(1)
    with open(SAIDA / "contagens.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    main()

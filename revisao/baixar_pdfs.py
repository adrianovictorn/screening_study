#!/usr/bin/env python3
"""
Baixa o PDF de cada artigo lido na íntegra (texto_completo/disponibilidade.csv,
texto_completo = sim) e salva em artigos/<NN> - <título>/artigo.pdf, onde NN é
a posição do registro na lista REF abaixo (ordem de citação em uma versão anterior do texto).
Junto do PDF vai a ficha de leitura. PDFs e textos não são redistribuídos no repositório (direitos autorais).

Fontes tentadas, nesta ordem, até vir um arquivo que comece com %PDF:
  1. arXiv / medRxiv / Research Square (PDF do próprio servidor de preprints)
  2. Europe PMC (PMCID, ?pdf=render) e PMC/NCBI
  3. links de PDF informados pelo Crossref
  4. Semantic Scholar (openAccessPdf)
Sem PDF aberto, copia o texto completo extraído (.txt) e registra no índice.
Uso: python baixar_pdfs.py
"""
import csv
import json
import re
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

from obter_texto import pmcid_por_pmid

AQUI = Path(__file__).parent
DEST = AQUI / "artigos"
UA = {"User-Agent": "revisao-literatura-script/1.0", "Accept": "application/pdf,*/*"}

# rids dos 34 artigos lidos na íntegra (ver texto_completo/disponibilidade.csv)
REF = [364, 307, 60, 115, 10, 44, 562, 347, 188, 450, 18, 179, 20, 1142, 1156, 975, 1389,
       1195, 498, 275, 1414, 1424, 928, 945, 949, 192, 416, 1201, 475, 455, 478, 1264, 773, 1048]


def baixar(url):
    # curl, não urllib: algumas editoras só entregam o PDF depois de redirecionar com cookie
    try:
        r = subprocess.run(["curl", "-sL", "--max-time", "90", "-b", "", "-A", UA["User-Agent"],
                            "-H", "Accept: " + UA["Accept"], "-o", "-", url], capture_output=True, timeout=120)
        dados = r.stdout
        return dados if dados[:5] == b"%PDF-" else None
    except Exception:
        return None


def json_de(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"]}), timeout=60) as r:
            return json.loads(r.read())
    except Exception:
        return {}


def candidatos(lin):
    base, ident, doi = lin["base"], lin["id"], lin["doi"]
    if base == "arXiv":
        yield f"https://arxiv.org/pdf/{ident}"
    if doi.startswith("10.64898/") or "medRxiv" in lin["fonte"]:
        yield f"https://www.medrxiv.org/content/{doi}v1.full.pdf"
    m = re.search(r"rs-(\d+)/v(\d+)", doi)
    if m:
        yield f"https://www.researchsquare.com/article/rs-{m.group(1)}/v{m.group(2)}.pdf"
    # PDF direto na editora (o PMC bloqueia download automatizado)
    if doi.startswith("10.1186/"):
        yield f"https://link.springer.com/content/pdf/{doi}.pdf"
    if doi.startswith("10.1038/"):
        yield f"https://www.nature.com/articles/{doi.split('/', 1)[1]}.pdf"
    if doi.startswith("10.1177/"):
        yield f"https://journals.sagepub.com/doi/pdf/{doi}"
    if doi.startswith(("10.2196/", "10.1136/")):
        try:
            req = urllib.request.Request("https://doi.org/" + doi, headers=UA, method="HEAD")
            landing = urllib.request.urlopen(req, timeout=60).geturl().rstrip("/")
            yield landing + "/PDF"
            yield landing + ".full.pdf"
        except Exception:
            pass
    pmcid = ""
    m = re.search(r"PMC\d+", lin["fonte"])
    if m:
        pmcid = m.group(0)
    elif base == "PubMed":
        pmcid = pmcid_por_pmid(ident)[0]
    if pmcid:
        yield f"https://europepmc.org/articles/{pmcid}?pdf=render"
        yield f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={pmcid}&blobtype=pdf"
        yield f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/pdf/"
    if doi:
        cr = json_de("https://api.crossref.org/works/" + urllib.parse.quote(doi))
        for l in cr.get("message", {}).get("link", []):
            if "pdf" in l.get("content-type", "") or l.get("URL", "").endswith(".pdf"):
                yield l["URL"]
        ss = json_de(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}?fields=openAccessPdf")
        url = (ss.get("openAccessPdf") or {}).get("url")
        if url:
            yield url
    if base == "arXiv":
        ss = json_de(f"https://api.semanticscholar.org/graph/v1/paper/arXiv:{ident.split('v')[0]}?fields=openAccessPdf")
        url = (ss.get("openAccessPdf") or {}).get("url")
        if url:
            yield url


def nome_pasta(titulo, n=90):
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", titulo).strip().rstrip(".")
    t = re.sub(r"\s+", " ", t)
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0]


def main():
    DEST.mkdir(exist_ok=True)
    with open(AQUI / "texto_completo" / "disponibilidade.csv", encoding="utf-8-sig") as f:
        disp = {int(l["rid"]): l for l in csv.DictReader(f, delimiter=";")}
    indice = []
    for num, rid in enumerate(REF, 1):
        lin = disp[rid]
        titulo = nome_pasta(lin["titulo"])
        pasta = DEST / f"{num:02d} - {titulo}"
        pasta.mkdir(exist_ok=True)
        pdf = pasta / "artigo.pdf"
        origem = "já existia" if pdf.exists() else ""
        if not pdf.exists():
            for url in candidatos(lin):
                dados = baixar(url)
                time.sleep(1)
                if dados:
                    pdf.write_bytes(dados)
                    origem = url
                    break
        if not pdf.exists():
            shutil.copy(AQUI / "texto_completo" / f"{rid}.txt", pasta / "texto extraído (sem PDF aberto).txt")
            origem = "sem PDF aberto; copiado o texto extraído"
        ficha = AQUI / "fichas" / f"{rid}.md"
        if ficha.exists():
            shutil.copy(ficha, pasta / "ficha de leitura.md")
        indice.append({"ref": num, "rid": rid, "pasta": pasta.name, "pdf": "sim" if pdf.exists() else "nao", "origem": origem})
        print(f"[{num:02d}] rid {rid}: {origem}")
    with open(DEST / "indice.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(indice[0]), delimiter=";")
        w.writeheader()
        w.writerows(indice)


if __name__ == "__main__":
    main()

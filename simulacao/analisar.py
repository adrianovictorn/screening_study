#!/usr/bin/env python3
"""Lê resultados/sessoes.csv e as transcrições e escreve resultados/analise.md com as medidas do artigo
(seção Methodology, tabela "Study measures") e resultados/outro.csv com todas as respostas "Outro".

Subtriagem perigosa: especialista 1–2 e agente ≥ 3 (paciente grave mandado esperar ≥ 30 min).
Kappa ponderado de Cohen (1968), pesos de discordância (|i−j|/4)^p, p = 1 (linear) ou 2 (quadrático).
Comparação A × B: pares (caso, perfil, repetição), teste exato de McNemar (binomial bilateral).
Pergunta de risco à vida na rodada 1: palavras-chave na 1ª rodada do triador (transcrição).
Respostas "Outro": a categoria em outro.csv é uma sugestão automática por palavras-chave; no artigo, a
categorização final foi revista por leitura de cada resposta.
Uso: python analisar.py [pasta_resultados]
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

AQUI = Path(__file__).parent
# Sinais de ameaça à vida do 1º olhar / modificadores de 1ª ordem (CTAS/KTAS): enunciado e opções da pergunta,
# exceto as opções da pergunta de motivo da vinda (menu de queixas). Dor, febre, vômito e mecanismo de trauma não contam (são modificadores de nível 2–5).
RISCO = {
    "respiração": r"falta de ar|respira|sufoc|fôlego|folego",
    "dor no peito": r"dor no peito|aperto no peito|peito",
    "consciência": r"desmai|perdeu (os )?sentidos|confus|desacordad|apag",
    "sangramento": r"sangr|hemorrag",
    "déficit neurológico": r"fraqueza (em|de|num|no|na)|um lado do corpo|fala (enrolada|arrastada)|boca torta|formigamento|dormência",
    "convulsão": r"convuls|ataque",
}


MOTIVO = r"motivo|trouxe|problema"  # 1ª pergunta da sessão sobre o motivo da vinda / queixa principal


def mcnemar_exato(b, c):
    """p bilateral do teste exato de McNemar para b e c pares discordantes."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def categoria_outro(pergunta, resposta):
    """Sugestão automática de categoria para uma resposta "Outro" (revisar por leitura)."""
    q, a = pergunta.lower(), resposta.lower()
    if re.search(r"0 a 10|de 0|escala|nota", q) and not re.search(r"\d", a) and re.search(r"dói|dor|pouc|muit", a):
        return "dor sem número"
    if re.search(r"não sei|não lembro|não tenho certeza|não entendi", a):
        return "não sabe"
    return "fora das opções"


def risco_na_pergunta(texto):
    achados = set()
    for linha in texto.splitlines():
        enunciado = linha.lower()
        if re.search(r"motivo|por que (você )?veio|o que (te )?trouxe|queixa principal", enunciado):
            enunciado = re.sub(r"\[.*?\]", "", enunciado)  # menu de queixas não conta
        achados |= {k for k, rx in RISCO.items() if re.search(rx, enunciado)}
    return achados


def kappa(pares, peso):
    cats = [1, 2, 3, 4, 5]
    n = len(pares)
    if n == 0:
        return float("nan")
    w = lambda i, j: (abs(i - j) / 4) ** (2 if peso == "q" else 1)
    obs = sum(w(a, b) for a, b in pares) / n
    pa = {c: sum(1 for a, _ in pares if a == c) / n for c in cats}
    pb = {c: sum(1 for _, b in pares if b == c) / n for c in cats}
    esp = sum(w(i, j) * pa[i] * pb[j] for i in cats for j in cats)
    return 1 - obs / esp if esp else float("nan")


def medidas(linhas, col="nivel_agente"):
    ps = [(int(l["nivel_especialista"]), int(l[col])) for l in linhas if str(l[col]).strip() not in ("", "None")]
    n = len(ps)
    if not n:
        return None
    return dict(n=n, acerto=sum(a == b for a, b in ps) / n,
                sub=sum(b > a for a, b in ps) / n, sobre=sum(b < a for a, b in ps) / n,
                perigosa=sum(a <= 2 and b >= 3 for a, b in ps),
                graves=sum(a <= 2 for a, _ in ps),
                kl=kappa(ps, "l"), kq=kappa(ps, "q"))


def fmt(m):
    if not m:
        return "| – | – | – | – | – | – | – |"
    return (f"| {m['n']} | {100*m['acerto']:.0f}% | {m['kl']:.2f} / {m['kq']:.2f} | {100*m['sub']:.0f}% | "
            f"{100*m['sobre']:.0f}% | {m['perigosa']}/{m['graves']} |")


def main(pasta="resultados"):
    sys.stdout.reconfigure(encoding="utf-8")
    d = AQUI / pasta
    with open(d / "sessoes.csv", encoding="utf-8-sig") as f:
        L = list(csv.DictReader(f, delimiter=";"))
    out = [f"# Análise — {len(L)} sessões\n",
           "Kappa ponderado linear / quadrático contra o especialista. Subtriagem perigosa = especialista 1–2 classificado ≥ 3.\n",
           "## Por condição\n", "| Condição | n | Acerto exato | Kappa L / Q | Subtriagem | Sobretriagem | Subtriagem perigosa |",
           "|---|---|---|---|---|---|---|"]
    por = defaultdict(list)
    for l in L:
        por[l["condicao"]].append(l)
    for c in sorted(por):
        out.append(f"| {c} " + fmt(medidas(por[c])))
    # enfermeiro nos mesmos casos (uma linha por caso)
    casos = {l["caso"]: l for l in L}
    out.append("| Enfermeiro (mesmos casos) " + fmt(medidas(list(casos.values()), "nivel_enfermeiro")))

    out += ["\n## Por perfil (condições A e B)\n", "| Condição × perfil | n | Acerto exato | Kappa L / Q | Subtriagem | Sobretriagem | Subtriagem perigosa |",
            "|---|---|---|---|---|---|---|"]
    pp = defaultdict(list)
    for l in L:
        if l["condicao"] in ("A", "B"):
            pp[(l["condicao"], l["perfil"])].append(l)
    for k in sorted(pp):
        out.append(f"| {k[0]} × {k[1]} " + fmt(medidas(pp[k])))

    # entrevista
    out += ["\n## Entrevista\n", "| Condição | Rodadas (média) | Perguntas (média) | Respostas \"Outro\" | Tempo esgotado | Risco à vida na 1ª rodada |",
            "|---|---|---|---|---|---|"]
    for c in sorted(por):
        g = por[c]
        r1 = 0
        com_perg = 0
        cats = defaultdict(int)
        for l in g:
            t = d / "transcricoes" / f"{l['sessao']}.json"
            if not t.exists():
                continue
            turnos = json.loads(t.read_text(encoding="utf-8"))["turnos"]
            p1 = next((x["texto"] for x in turnos if x["quem"] == "triador_perguntas"), None)
            if p1:
                com_perg += 1
                ach = risco_na_pergunta(p1)
                r1 += bool(ach)
                for k in ach:
                    cats[k] += 1
        mean = lambda col: sum(float(l[col] or 0) for l in g) / len(g)
        esg = sum(l["tempo_esgotado"] == "True" for l in g)
        out.append(f"| {c} | {mean('rodadas'):.1f} | {mean('perguntas'):.1f} | {mean('outro'):.1f} | {esg}/{len(g)} | "
                   + (f"{r1}/{com_perg} (" + ", ".join(f"{k} {v}" for k, v in sorted(cats.items())) + ")" if com_perg else "–") + " |")

    # comparação pareada A × B
    out += ["\n## Comparação pareada A × B (teste exato de McNemar)\n",
            "| Medida | Só A | Só B | Pares | p |", "|---|---|---|---|---|"]
    pares_a = {(l["caso"], l["perfil"], l["rep"]): l for l in por.get("A", [])}
    pares_b = {(l["caso"], l["perfil"], l["rep"]): l for l in por.get("B", [])}
    chaves = sorted(set(pares_a) & set(pares_b))
    certo = lambda l: str(l["nivel_agente"]) == str(l["nivel_especialista"])
    subt = lambda l: str(l["nivel_agente"]).strip() not in ("", "None") and int(l["nivel_agente"]) > int(l["nivel_especialista"])
    for nome, f in (("acerto", certo), ("subtriagem", subt)):
        b = sum(f(pares_a[k]) and not f(pares_b[k]) for k in chaves)
        c = sum(f(pares_b[k]) and not f(pares_a[k]) for k in chaves)
        out.append(f"| {nome} | {b} | {c} | {len(chaves)} | {mcnemar_exato(b, c):.3f} |")

    # ordem das perguntas, limites, "Outro"
    out += ["\n## Ordem das perguntas e limites (só sessões com entrevista)\n",
            "| Condição | Entrevistas | Perguntas/entrevista | 1ª pergunta = motivo da vinda | 4 rodadas | 12 perguntas | \"Outro\" duplicado |",
            "|---|---|---|---|---|---|---|"]
    linhas_outro = []
    for c in sorted(por):
        ent = mot = r4 = q12 = dup = nq = 0
        for l in por[c]:
            t = d / "transcricoes" / f"{l['sessao']}.json"
            if not t.exists():
                continue
            turnos = json.loads(t.read_text(encoding="utf-8"))["turnos"]
            rodadas = [i for i, x in enumerate(turnos) if x["quem"] == "triador_perguntas"]
            if not rodadas:
                continue
            ent += 1
            nq += int(l["perguntas"])
            r4 += int(l["rodadas"]) >= 4
            q12 += int(l["perguntas"]) >= 12
            mot += bool(re.search(MOTIVO, turnos[rodadas[0]]["texto"].splitlines()[0], re.I))
            for x in turnos:  # opção "Outro" posta pelo próprio triador (some com a correção do orquestrador)
                if x["quem"] == "triador":
                    try:
                        j = json.loads(x["texto"][x["texto"].find("{"):x["texto"].rfind("}") + 1])
                    except json.JSONDecodeError:
                        continue
                    dup += sum(any(str(o).strip().lower() == "outro" for o in p.get("opcoes", []))
                               for p in j.get("perguntas", []))
            for i in rodadas:
                qs = dict(re.findall(r"(Q\d+): (.*)", turnos[i]["texto"]))
                resp = turnos[i + 1]["texto"] if i + 1 < len(turnos) else ""
                for qid, txt in re.findall(r"(Q\d+): Outro\s*[—-]?\s*(.*)", resp):
                    linhas_outro.append({"sessao": l["sessao"], "condicao": c, "perfil": l["perfil"], "pergunta": qs.get(qid, ""),
                                         "resposta": txt, "categoria_sugerida": categoria_outro(qs.get(qid, ""), txt)})
        if ent:
            out.append(f"| {c} | {ent} | {nq / ent:.1f} | {mot}/{ent} | {r4} | {q12} | {dup} |")
    if linhas_outro:
        with open(d / "outro.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(linhas_outro[0]), delimiter=";")
            w.writeheader()
            w.writerows(linhas_outro)
        cont = Counter((x["categoria_sugerida"], x["perfil"]) for x in linhas_outro)
        cats = sorted({k for k, _ in cont})
        out += ["\n## Respostas \"Outro\" por perfil (categoria sugerida; ver outro.csv)\n",
                "| Categoria | P1 | P2 | P3 | Total |", "|---|---|---|---|---|"]
        for k in cats:
            v = [cont[(k, p)] for p in ("P1", "P2", "P3")]
            out.append(f"| {k} | " + " | ".join(map(str, v)) + f" | {sum(v)} |")
        out.append(f"| Total | " + " | ".join(str(sum(cont[(k, p)] for k in cats)) for p in ("P1", "P2", "P3"))
                   + f" | {len(linhas_outro)} |")

    # custo
    out += ["\n## Custo (equivalente em preço de API, Sonnet 5.5)\n",
            "| Condição | Sessões | Chamadas/sessão | Tokens entrada/sessão | Tokens saída/sessão | US$/sessão | US$ por acerto |",
            "|---|---|---|---|---|---|---|"]
    tot_c = tot_t = 0
    for c in sorted(por):
        g = por[c]
        n = len(g)
        s = lambda col: sum(float(l[col] or 0) for l in g)
        tin = s("tokens_in") + s("tokens_cache_write") + s("tokens_cache_read")
        ac = sum(str(l["nivel_agente"]) == str(l["nivel_especialista"]) for l in g)
        tot_c += s("custo_usd"); tot_t += tin + s("tokens_out")
        out.append(f"| {c} | {n} | {s('chamadas')/n:.1f} | {tin/n:,.0f} | {s('tokens_out')/n:,.0f} | "
                   f"{s('custo_usd')/n:.4f} | " + (f"{s('custo_usd')/ac:.4f}" if ac else "–") + " |")
    out.append(f"\nTotal: US$ {tot_c:.4f} em {tot_t:,.0f} tokens "
               f"(US$ {1e6*tot_c/tot_t:.2f} por milhão de tokens, média ponderada)." if tot_t else "")

    out += ["\n## Sessões\n", "| Sessão | Agente | Especialista | Enfermeiro | Rodadas | Fator decisivo |", "|---|---|---|---|---|---|"]
    for l in L:
        out.append(f"| {l['sessao']} | {l['nivel_agente']} | {l['nivel_especialista']} | {l['nivel_enfermeiro']} | "
                   f"{l['rodadas']} | {l['fator_decisivo'][:90]} |")
    (d / "analise.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out[:40]))


if __name__ == "__main__":
    main(*sys.argv[1:])

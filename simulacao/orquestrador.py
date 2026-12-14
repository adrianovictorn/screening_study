#!/usr/bin/env python3
"""
Orquestrador da simulação de triagem KTAS: triador (Claude Sonnet 5.5) entrevista um paciente
simulado (Claude Sonnet 5.5) e devolve o nível; o gabarito só entra na correção.

Motor padrão: o Claude Code instalado (claude -p), com o login dele; custo = equivalente em preço de API.
Motor "api" (opcional): o SDK lê ANTHROPIC_API_KEY ou o login do `ant auth login`. Nenhuma chave fica no código.

Uso:
  python orquestrador.py --simular                       # teste do fluxo sem API, custo zero
  python orquestrador.py --casos 5 --reps 1              # piloto: 1º caso de cada nível, A/B × P1–P3 + REF = 35 sessões
  python orquestrador.py --casos 0 --reps 1              # grade completa: 38 casos × 7 sessões = 266 sessões
  python orquestrador.py --casos 0 --reps 3              # idem com 3 repetições de A e B (REF uma vez) = 722 sessões
Cada caso gera 7 sessões por repetição: condições A e B com os perfis P1, P2 e P3, mais 1 sessão REF
(caso completo, sem entrevista e sem paciente). Os casos do piloto são o 1º de cada nível na ordem de
casos/indice.csv, que segue a ordem da base; por isso todos têm erro do enfermeiro.
Paradas: orçamento em US$ (--orcamento-usd) e 50% da capacidade de tokens por hora,
calculada pelos cabeçalhos de limite da API.
"""
import argparse
import csv
import json
import re
import sys
import time
from collections import deque
from pathlib import Path

AQUI = Path(__file__).parent
MODELO = "claude-sonnet-5-5"
PRECO = {"in": 2.00, "cache_write": 2.50, "cache_read": 0.10, "out": 10.00}  # US$ por milhão de tokens
MAX_RODADAS, MAX_PERGUNTAS = 4, 12
COLS = ["sessao", "caso", "condicao", "perfil", "rep", "nivel_agente", "nivel_especialista", "nivel_enfermeiro",
        "erro_enfermeiro", "rodadas", "perguntas", "outro", "tempo_esgotado", "fator_decisivo",
        "tokens_in", "tokens_cache_write", "tokens_cache_read", "tokens_out", "custo_usd", "chamadas", "status"]


def ler(p):
    return (AQUI / p).read_text(encoding="utf-8")


class Parada(Exception):
    pass


class Contador:
    """Soma tokens e custo; para no orçamento ou em 50% da capacidade horária de tokens."""

    def __init__(self, orcamento, teto_hora=0):
        self.orcamento, self.custo, self.janela, self.limite_min = orcamento, 0.0, deque(), None
        self.teto_hora = teto_hora

    def registrar(self, u, headers):
        tin, tcw = u.get("input_tokens", 0) or 0, u.get("cache_creation_input_tokens", 0) or 0
        tcr, tout = u.get("cache_read_input_tokens", 0) or 0, u.get("output_tokens", 0) or 0
        custo = u.get("custo_usd")
        if custo is None:
            custo = (tin * PRECO["in"] + tcw * PRECO["cache_write"] + tcr * PRECO["cache_read"] + tout * PRECO["out"]) / 1e6
        self.custo += custo
        agora = time.time()
        self.janela.append((agora, tin + tcw + tcr + tout))
        while self.janela and agora - self.janela[0][0] > 3600:
            self.janela.popleft()
        lim = headers.get("anthropic-ratelimit-tokens-limit") or (
            int(headers.get("anthropic-ratelimit-input-tokens-limit", 0) or 0) + int(headers.get("anthropic-ratelimit-output-tokens-limit", 0) or 0))
        if lim:
            self.limite_min = int(lim)
        return (tin, tcw, tcr, tout, custo)

    def checar(self):
        if self.custo >= self.orcamento:
            raise Parada(f"orçamento atingido: US$ {self.custo:.4f} de US$ {self.orcamento:.2f}")
        if self.teto_hora and sum(t for _, t in self.janela) >= self.teto_hora:
            raise Parada(f"teto de tokens por hora atingido: {self.uso_hora()}")
        if self.limite_min:
            hora = sum(t for _, t in self.janela)
            cap = 0.5 * 60 * self.limite_min
            if hora >= cap:
                raise Parada(f"50% da capacidade horária: {hora:,} tokens na última hora (limite/min {self.limite_min:,})")

    def uso_hora(self):
        hora = sum(t for _, t in self.janela)
        return f"{hora:,} tokens/h" + (f" ({100 * hora / (60 * self.limite_min):.1f}% da capacidade)" if self.limite_min else "")


class ClienteAPI:
    def __init__(self):
        import anthropic
        self.c = anthropic.Anthropic()

    def chamar(self, system, messages, effort):
        raw = self.c.beta.messages.with_raw_response.create(
            model=MODELO, max_tokens=2000,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=messages, output_config={"effort": effort},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        msg = raw.parse()
        texto = "".join(b.text for b in msg.content if b.type == "text")
        conteudo = [b.model_dump(exclude_none=True) for b in msg.content]
        return texto, conteudo, msg.usage.model_dump(), dict(raw.headers), msg.stop_reason


class LimiteUso(Exception):
    pass


class ClienteClaudeCode:
    """Chama o Claude Code instalado em modo programa (claude -p), com o login do próprio Claude Code.
    Cada conversa (triador, paciente) vira uma sessão do Claude Code: a 1ª fala abre a sessão e as seguintes
    usam --resume, enviando só a entrada nova (o histórico fica no servidor de cache em vez de ser reenviado
    como texto). Sem ferramentas, sem CLAUDE.md, sem MCP. As sessões ficam numa pasta temporária fora do
    projeto e são apagadas no fim. O custo devolvido é o equivalente em preço de API, não uma cobrança."""

    EXE = Path.home() / "AppData/Roaming/npm/node_modules/@anthropic-ai/claude-code/bin/claude.exe"

    def __init__(self, resume=True):
        import subprocess, tempfile, uuid
        self.sp, self.uuid, self.resume = subprocess, uuid, resume
        self.tmp = Path(tempfile.mkdtemp(prefix="sim_ktas_"))  # cwd fora do projeto: nenhum CLAUDE.md é lido
        self.exe = str(self.EXE) if self.EXE.exists() else "claude"
        self.sysfiles, self.sessoes = {}, {}  # id(lista de mensagens) -> (session_id, tamanho na última chamada)

    def _sysfile(self, system):
        k = hash(system)
        if k not in self.sysfiles:
            p = self.tmp / f"sys_{len(self.sysfiles)}.txt"
            p.write_text(system, encoding="utf-8")
            self.sysfiles[k] = p
        return self.sysfiles[k]

    @staticmethod
    def _render(messages):
        if len(messages) == 1:
            return messages[0]["content"]
        partes = ["Histórico desta conversa (suas falas anteriores marcadas como VOCÊ):"]
        for m in messages[:-1]:
            quem = "VOCÊ" if m["role"] == "assistant" else "ENTRADA"
            partes.append(f"<{quem}>\n{m['content']}\n</{quem}>")
        partes.append("Nova entrada, responda a ela seguindo suas instruções:\n" + messages[-1]["content"])
        return "\n\n".join(partes)

    def _rodar(self, cmd, prompt):
        for tentativa in range(3):
            r = self.sp.run(cmd, input=prompt, capture_output=True, text=True,
                            encoding="utf-8", cwd=self.tmp, timeout=300)
            try:
                d = json.loads(r.stdout)
            except json.JSONDecodeError:
                d = {"is_error": True, "result": (r.stdout + r.stderr)[-500:]}
            if not d.get("is_error"):
                return d
            erro = str(d.get("result", "")) + str(d.get("api_error_status", ""))
            if re.search(r"limit|429|quota|usage", erro, re.I):
                raise LimiteUso(erro[:300])
            time.sleep(5 * (tentativa + 1))
        raise RuntimeError("Claude Code falhou 3 vezes: " + str(d.get("result", ""))[:300])

    def chamar(self, system, messages, effort):
        base = [self.exe, "-p", "--model", MODELO, "--system-prompt-file", str(self._sysfile(system)),
                "--tools", "", "--effort", effort, "--output-format", "json", "--safe-mode", "--strict-mcp-config"]
        chave, ant = id(messages), self.sessoes.get(id(messages))
        if self.resume and ant and len(messages) == ant[1] + 2:
            d = self._rodar(base + ["--resume", ant[0]], messages[-1]["content"])  # só a entrada nova
        elif self.resume:
            d = self._rodar(base + ["--session-id", str(self.uuid.uuid4())], self._render(messages))
        else:
            d = self._rodar(base + ["--no-session-persistence"], self._render(messages))
        if self.resume:
            self.sessoes[chave] = (d.get("session_id"), len(messages))
        mu = d.get("modelUsage", {})
        u = {"input_tokens": sum(v.get("inputTokens", 0) for v in mu.values()),
             "cache_creation_input_tokens": sum(v.get("cacheCreationInputTokens", 0) for v in mu.values()),
             "cache_read_input_tokens": sum(v.get("cacheReadInputTokens", 0) for v in mu.values()),
             "output_tokens": sum(v.get("outputTokens", 0) for v in mu.values()),
             "custo_usd": d.get("total_cost_usd", 0.0)}
        texto = d.get("result", "")
        return texto, texto, u, {}, d.get("stop_reason")

    def fechar(self):
        """Apaga as sessões salvas desta execução (pasta do Claude Code ligada ao cwd temporário)."""
        import shutil
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(self.tmp))
        for p in (Path.home() / ".claude" / "projects").glob("*"):
            if p.name.lower() == slug.lower():
                shutil.rmtree(p, ignore_errors=True)
        shutil.rmtree(self.tmp, ignore_errors=True)


class ClienteSimulado:
    """Respostas fixas para testar o fluxo sem gastar tokens."""

    def chamar(self, system, messages, effort):
        if system.startswith("Você é o enfermeiro"):
            n = sum(1 for m in messages if m["role"] == "assistant")
            t = (json.dumps({"tipo": "perguntas", "perguntas": [{"id": "Q1", "pergunta": "Está com falta de ar?", "opcoes": ["Sim", "Não"]},
                                                              {"id": "Q2", "pergunta": "Dor de 0 a 10?", "opcoes": ["0-3", "4-7", "8-10"]}]})
                 if n == 0 and "Roteiro completo" not in messages[0]["content"] else
                 json.dumps({"tipo": "classificacao", "nivel": 3, "fator_decisivo": "dor moderada", "justificativa": "teste"}))
        else:
            t = "Q1: Não\nQ2: Outro — dói um pouco"
        u = {"input_tokens": 500, "output_tokens": 80, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
        return t, [{"type": "text", "text": t}], u, {}, "end_turn"


def extrair_json(texto):
    i, j = texto.find("{"), texto.rfind("}")
    if i < 0 or j < i:
        return None
    try:
        return json.loads(texto[i:j + 1])
    except json.JSONDecodeError:
        return None


def formatar_perguntas(pergs):
    """Formata as perguntas do triador para o paciente; a opção "Outro" é sempre acrescentada aqui.
    Correção posterior ao piloto: se o próprio triador já incluiu "Outro" entre as opções, essa opção é
    descartada para não aparecer duas vezes. No piloto (35 sessões), isso ocorreu em 18 de 244 perguntas."""
    linhas = []
    for p in pergs:
        opcoes = [o for o in p.get("opcoes", []) if str(o).strip().lower() != "outro"]
        ops = " | ".join(opcoes) + " | Outro"
        linhas.append(f"{p.get('id')}: {p.get('pergunta')}  [{ops}]")
    return "\n".join(linhas)


def sessao(cli, cont, caso_dir, condicao, perfil, rep, perfis, log):
    ficha = json.loads((caso_dir / "ficha_chegada.json").read_text(encoding="utf-8"))
    roteiro = json.loads((caso_dir / "roteiro_paciente.json").read_text(encoding="utf-8"))
    gab = json.loads((caso_dir / "gabarito.json").read_text(encoding="utf-8"))
    sys_tri = ler("prompts/triador_base.md") + ("\n\n" + ler("prompts/skill_ktas.md") if condicao == "B" else "")
    sys_pac = ler("prompts/paciente.md").replace("{perfil}", perfis[perfil]).replace(
        "{roteiro}", json.dumps(roteiro, ensure_ascii=False, indent=1))
    abertura = "[PLANTÃO] Próximo paciente. Ficha de chegada:\n" + json.dumps(ficha, ensure_ascii=False, indent=1)
    if condicao == "REF":
        abertura += ("\n\nRoteiro completo do paciente (não há entrevista nesta condição; classifique já):\n"
                     + json.dumps(roteiro, ensure_ascii=False, indent=1))
    tri, pac = [{"role": "user", "content": abertura}], []
    tot = dict(tokens_in=0, tokens_cache_write=0, tokens_cache_read=0, tokens_out=0, custo_usd=0.0, chamadas=0)
    transcricao = {"ficha": ficha, "condicao": condicao, "perfil": perfil, "turnos": []}
    rodadas = perguntas = outro = 0
    esgotado, resultado, correcoes = False, None, 0

    def conta(u, h):
        tin, tcw, tcr, tout, c = cont.registrar(u, h)
        tot["tokens_in"] += tin; tot["tokens_cache_write"] += tcw; tot["tokens_cache_read"] += tcr
        tot["tokens_out"] += tout; tot["custo_usd"] += c; tot["chamadas"] += 1

    while True:
        cont.checar()
        texto, conteudo, u, h, stop = cli.chamar(sys_tri, tri, "low")
        conta(u, h)
        tri.append({"role": "assistant", "content": conteudo})
        j = extrair_json(texto)
        transcricao["turnos"].append({"quem": "triador", "texto": texto})
        if j is None or j.get("tipo") not in ("perguntas", "classificacao"):
            if correcoes >= 1:
                break
            correcoes += 1
            tri.append({"role": "user", "content": "Responda só com um objeto JSON no formato pedido."})
            continue
        if j["tipo"] == "classificacao":
            resultado = j
            log(f"    triador → nível {j.get('nivel')} ({j.get('fator_decisivo')})")
            break
        if esgotado:
            break
        pergs = j.get("perguntas", [])[: max(0, MAX_PERGUNTAS - perguntas)] or j.get("perguntas", [])[:1]
        rodadas += 1
        perguntas += len(pergs)
        texto_p = formatar_perguntas(pergs)
        log(f"    rodada {rodadas}: " + " / ".join(p.get("pergunta", "") for p in pergs))
        pac.append({"role": "user", "content": texto_p})
        cont.checar()
        resp, conteudo_p, u, h, _ = cli.chamar(sys_pac, pac, "low")
        conta(u, h)
        pac.append({"role": "assistant", "content": conteudo_p})
        outro += len(re.findall(r"Outro", resp))
        transcricao["turnos"] += [{"quem": "triador_perguntas", "texto": texto_p}, {"quem": "paciente", "texto": resp}]
        log("    paciente: " + resp.replace("\n", " | "))
        msg = resp
        if rodadas >= MAX_RODADAS or perguntas >= MAX_PERGUNTAS:
            esgotado = True
            msg += "\n\n[TEMPO ESGOTADO] Classifique agora."
        tri.append({"role": "user", "content": msg})

    transcricao["resultado"], transcricao["gabarito"] = resultado, gab
    return dict(nivel_agente=(resultado or {}).get("nivel", ""), nivel_especialista=gab["KTAS_especialista"],
                nivel_enfermeiro=gab["KTAS_enfermeiro"], erro_enfermeiro=gab["erro_enfermeiro"], rodadas=rodadas,
                perguntas=perguntas, outro=outro, tempo_esgotado=esgotado,
                fator_decisivo=(resultado or {}).get("fator_decisivo", ""),
                status="ok" if resultado else "sem_classificacao", **tot), transcricao


def escolher_casos(n):
    with open(AQUI / "casos" / "indice.csv", encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    if n <= 0:
        return [int(l["caso"]) for l in linhas]
    por_nivel = {}
    for l in linhas:
        por_nivel.setdefault(l["KTAS_especialista"], []).append(int(l["caso"]))
    sel, k = [], 0
    while len(sel) < n and any(por_nivel.values()):
        for nv in sorted(por_nivel):
            if por_nivel[nv] and len(sel) < n:
                sel.append(por_nivel[nv].pop(0))
        k += 1
    return sel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casos", type=int, default=5, help="0 = todos")
    ap.add_argument("--condicoes", default="A,B,REF")
    ap.add_argument("--perfis", default="P1,P2,P3")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--orcamento-usd", type=float, default=5.0)
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--motor", choices=["claudecode", "api"], default="claudecode")
    ap.add_argument("--sem-resume", action="store_true", help="reenvia o histórico a cada fala (modo antigo)")
    ap.add_argument("--teto-tokens-hora", type=int, default=0, help="para ao somar isto na última hora (0 = sem teto)")
    ap.add_argument("--saida", default="resultados")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    saida = AQUI / (a.saida + ("_simulado" if a.simular else ""))
    (saida / "transcricoes").mkdir(parents=True, exist_ok=True)
    perfis = json.loads(ler("prompts/perfis.json"))
    cli = ClienteSimulado() if a.simular else (ClienteClaudeCode(not a.sem_resume) if a.motor == "claudecode" else ClienteAPI())
    cont = Contador(a.orcamento_usd, a.teto_tokens_hora)
    arq = saida / "sessoes.csv"
    feitas = set()
    if arq.exists():
        with open(arq, encoding="utf-8-sig") as f:
            feitas = {l["sessao"] for l in csv.DictReader(f, delimiter=";")}
    novo = not arq.exists()
    plano = []
    for rep in range(1, a.reps + 1):
        for caso in escolher_casos(a.casos):
            for cond in a.condicoes.split(","):
                for perfil in (["P1"] if cond == "REF" else a.perfis.split(",")):
                    if cond == "REF" and rep > 1:
                        continue
                    plano.append((caso, cond, perfil, rep))
    log = lambda s: print(s, flush=True)
    log(f"Plano: {len(plano)} sessões ({len(feitas)} já feitas). Modelo {MODELO}. Orçamento US$ {a.orcamento_usd:.2f}.")
    with open(arq, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLS, delimiter=";")
        if novo:
            w.writeheader()
        for k, (caso, cond, perfil, rep) in enumerate(plano, 1):
            sid = f"{caso:04d}_{cond}_{perfil}_r{rep}"
            if sid in feitas:
                continue
            log(f"[{k}/{len(plano)}] {sid}")
            try:
                linha, tr = sessao(cli, cont, AQUI / "casos" / f"{caso:04d}", cond, perfil, rep, perfis, log)
            except Parada as e:
                log(f"PARADA: {e}")
                break
            except LimiteUso as e:
                log(f"PARADA: aviso de limite de uso do Claude Code: {e}")
                break
            linha.update(sessao=sid, caso=caso, condicao=cond, perfil=perfil, rep=rep)
            w.writerow(linha)
            f.flush()
            (saida / "transcricoes" / f"{sid}.json").write_text(json.dumps(tr, ensure_ascii=False, indent=1), encoding="utf-8")
            ok = "✓" if str(linha["nivel_agente"]) == str(linha["nivel_especialista"]) else "✗"
            log(f"    {ok} agente {linha['nivel_agente']} × especialista {linha['nivel_especialista']} (enfermeiro {linha['nivel_enfermeiro']}) "
                f"| US$ {linha['custo_usd']:.4f} | total US$ {cont.custo:.4f} | {cont.uso_hora()}")
    if hasattr(cli, "fechar"):
        cli.fechar()
    log(f"Fim. Custo total desta execução: US$ {cont.custo:.4f}")


if __name__ == "__main__":
    main()

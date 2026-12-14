# Análise — 35 sessões

Kappa ponderado linear / quadrático contra o especialista. Subtriagem perigosa = especialista 1–2 classificado ≥ 3.

## Por condição

| Condição | n | Acerto exato | Kappa L / Q | Subtriagem | Sobretriagem | Subtriagem perigosa |
|---|---|---|---|---|---|---|
| A | 15 | 67% | 0.68 / 0.78 | 13% | 20% | 0/6 |
| B | 15 | 80% | 0.73 / 0.72 | 0% | 20% | 0/6 |
| REF | 5 | 60% | 0.74 / 0.89 | 20% | 20% | 0/2 |
| Enfermeiro (mesmos casos) | 5 | 0% | 0.32 / 0.71 | 80% | 20% | 1/2 |

## Por perfil (condições A e B)

| Condição × perfil | n | Acerto exato | Kappa L / Q | Subtriagem | Sobretriagem | Subtriagem perigosa |
|---|---|---|---|---|---|---|
| A × P1 | 5 | 60% | 0.59 / 0.71 | 20% | 20% | 0/2 |
| A × P2 | 5 | 60% | 0.74 / 0.89 | 20% | 20% | 0/2 |
| A × P3 | 5 | 80% | 0.72 / 0.75 | 0% | 20% | 0/2 |
| B × P1 | 5 | 80% | 0.86 / 0.94 | 0% | 20% | 0/2 |
| B × P2 | 5 | 80% | 0.72 / 0.75 | 0% | 20% | 0/2 |
| B × P3 | 5 | 80% | 0.59 / 0.47 | 0% | 20% | 0/2 |

## Entrevista

| Condição | Rodadas (média) | Perguntas (média) | Respostas "Outro" | Tempo esgotado | Risco à vida na 1ª rodada |
|---|---|---|---|---|---|
| A | 1.9 | 7.1 | 2.0 | 3/15 | 10/12 (consciência 6, dor no peito 3, déficit neurológico 6, respiração 3, sangramento 6) |
| B | 2.7 | 9.1 | 1.7 | 7/15 | 12/12 (consciência 12, dor no peito 10, déficit neurológico 11, respiração 10, sangramento 3) |
| REF | 0.0 | 0.0 | 0.0 | 0/5 | – |

## Comparação pareada A × B (teste exato de McNemar)

| Medida | Só A | Só B | Pares | p |
|---|---|---|---|---|
| acerto | 0 | 2 | 15 | 0.500 |
| subtriagem | 2 | 0 | 15 | 0.500 |

## Ordem das perguntas e limites (só sessões com entrevista)

| Condição | Entrevistas | Perguntas/entrevista | 1ª pergunta = motivo da vinda | 4 rodadas | 12 perguntas | "Outro" duplicado |
|---|---|---|---|---|---|---|
| A | 12 | 8.9 | 12/12 | 1 | 3 | 5 |
| B | 12 | 11.4 | 4/12 | 4 | 7 | 13 |

## Respostas "Outro" por perfil (categoria sugerida; ver outro.csv)

| Categoria | P1 | P2 | P3 | Total |
|---|---|---|---|---|
| dor sem número | 0 | 7 | 0 | 7 |
| fora das opções | 2 | 2 | 4 | 8 |
| não sabe | 12 | 16 | 12 | 40 |
| Total | 14 | 25 | 16 | 55 |

## Custo (equivalente em preço de API, Sonnet 5.5)

| Condição | Sessões | Chamadas/sessão | Tokens entrada/sessão | Tokens saída/sessão | US$/sessão | US$ por acerto |
|---|---|---|---|---|---|---|
| A | 15 | 4.9 | 12,641 | 1,154 | 0.0503 | 0.0754 |
| B | 15 | 6.3 | 23,805 | 1,245 | 0.0603 | 0.0754 |
| REF | 5 | 1.0 | 1,885 | 173 | 0.0062 | 0.0104 |

Total: US$ 1.6905 em 592,966 tokens (US$ 2.85 por milhão de tokens, média ponderada).

## Sessões

| Sessão | Agente | Especialista | Enfermeiro | Rodadas | Fator decisivo |
|---|---|---|---|---|---|
| 0133_B_P1_r1 | 1 | 1 | 2 | 0 | SpO2 de 68% com FR 26 irpm e FC 116 bpm, indicando insuficiência respiratória grave (SpO2  |
| 0133_A_P1_r1 | 1 | 1 | 2 | 0 | SpO2 de 68% com FR 26 irpm e FC 116 bpm, indicando insuficiência respiratória grave com hi |
| 0133_A_P2_r1 | 1 | 1 | 2 | 0 | SpO2 de 68% com FR de 26 irpm e FC de 116 bpm, indicando hipoxemia grave e insuficiência r |
| 0133_A_P3_r1 | 1 | 1 | 2 | 0 | SpO2 de 68% com FR 26 irpm e FC 116 bpm, indicando hipoxemia grave com desconforto respira |
| 0133_B_P2_r1 | 1 | 1 | 2 | 0 | SpO2 de 68% com FR 26 irpm e FC 116 bpm, indicando desconforto respiratório grave com hipó |
| 0133_B_P3_r1 | 1 | 1 | 2 | 0 | SpO2 de 68% com FR 26 irpm e FC 116 bpm, indicando desconforto respiratório grave com hipo |
| 0133_REF_P1_r1 | 1 | 1 | 2 | 0 | SpO2 de 68% com dispneia, FR 26 irpm e FC 116 bpm, indicando insuficiência respiratória gr |
| 0068_A_P1_r1 | 2 | 2 | 3 | 2 | Sinais neurológicos focais (rosto torto, fraqueza unilateral ou fala enrolada) ainda prese |
| 0068_A_P2_r1 | 2 | 2 | 3 | 1 | Fraqueza no lado direito do corpo, de início incerto, em paciente de 83 anos com PA 160/10 |
| 0068_A_P3_r1 | 2 | 2 | 3 | 1 | Déficit neurológico focal agudo (fraqueza em braço e perna direitos) com início incerto, e |
| 0068_B_P1_r1 | 2 | 2 | 3 | 3 | Fraqueza no lado direito do corpo (sintoma de AVC) com início desconhecido, o que impede d |
| 0068_B_P2_r1 | 2 | 2 | 3 | 3 | Fraqueza de um lado do corpo referida (sintoma de AVC) com início desconhecido, então a ja |
| 0068_B_P3_r1 | 2 | 2 | 3 | 3 | Fraqueza no lado direito do corpo com início desconhecido, possível sintoma de AVC; sem po |
| 0068_REF_P1_r1 | 2 | 2 | 3 | 0 | Hemiparesia direita de início agudo em paciente de 83 anos, com déficit neurológico focal  |
| 0082_A_P1_r1 | 4 | 3 | 4 | 4 | Dor abdominal epigástrica de intensidade moderada (4 a 7), com sinais vitais estáveis, sem |
| 0082_A_P2_r1 | 4 | 3 | 4 | 3 | Dor abdominal de intensidade moderada na parte superior da barriga, com sinais vitais norm |
| 0082_A_P3_r1 | 3 | 3 | 4 | 3 | Dor abdominal alta de intensidade moderada, de início incerto, sem irradiação nem sinais d |
| 0082_B_P1_r1 | 3 | 3 | 4 | 3 | Dor abdominal (central) moderada 4-7 de início incerto, sem sinais de alarme: sinais vitai |
| 0082_B_P2_r1 | 3 | 3 | 4 | 3 | Dor abdominal (central) de intensidade moderada, sem saber se é aguda ou crônica; dado des |
| 0082_B_P3_r1 | 3 | 3 | 4 | 3 | Dor abdominal (central) moderada 4-7 com caráter agudo/crônico desconhecido; tratado como  |
| 0082_REF_P1_r1 | 4 | 3 | 4 | 0 | Dor abdominal alta de intensidade moderada-leve (4/10), sem trauma, alerta e com sinais vi |
| 0070_A_P1_r1 | 4 | 4 | 5 | 3 | Dor moderada (4-6) em pulso esquerdo inchado, sem trauma, sem alteração neurovascular, sem |
| 0070_A_P2_r1 | 4 | 4 | 5 | 2 | Inchaço e dor leve no pulso esquerdo de início espontâneo, sem deformidade, sem alteração  |
| 0070_A_P3_r1 | 4 | 4 | 5 | 2 | Pulso esquerdo inchado e doloroso (dor moderada), sem trauma, sem alteração de cor ou sens |
| 0070_B_P1_r1 | 4 | 4 | 5 | 4 | Dor periférica aguda moderada (4–7) em pulso esquerdo, sem trauma, sem deformidade, sem al |
| 0070_B_P2_r1 | 4 | 4 | 5 | 3 | Dor periférica aguda moderada no pulso esquerdo (inchaço, sem trauma, sem deformidade, sem |
| 0070_B_P3_r1 | 4 | 4 | 5 | 4 | Dor moderada (4-7) periférica no pulso esquerdo, sem trauma, sem deformidade, sem alteraçã |
| 0070_REF_P1_r1 | 4 | 4 | 5 | 0 | Edema no punho esquerdo sem trauma, dor 4/10, alerta e com sinais vitais estáveis |
| 0003_A_P1_r1 | 3 | 5 | 4 | 3 | Idosa de 67 anos trazida por ambulância após trauma em membro (quadril, perna ou braço), c |
| 0003_A_P2_r1 | 4 | 5 | 4 | 2 | Lesão no braço com dor leve, movimenta normalmente, sem anticoagulante, sem sinais de alar |
| 0003_A_P3_r1 | 3 | 5 | 4 | 3 | Mulher de 67 anos trazida por ambulância após queda com mecanismo e causa desconhecidos, c |
| 0003_B_P1_r1 | 4 | 5 | 4 | 4 | Dor leve (0-3) em local periférico (braço, perna, costas ou outro), sem sinais de gravidad |
| 0003_B_P2_r1 | 3 | 5 | 4 | 3 | Taquicardia sem explicação (FC 102 bpm) em paciente de 67 anos trazida por ambulância após |
| 0003_B_P3_r1 | 2 | 5 | 4 | 4 | Mecanismo de trauma desconhecido (paciente não sabe como ocorreu), com início impreciso, t |
| 0003_REF_P1_r1 | 4 | 5 | 4 | 0 | Dor leve (2/10) em braço esquerdo após trauma, com consciência alerta e sinais vitais está |
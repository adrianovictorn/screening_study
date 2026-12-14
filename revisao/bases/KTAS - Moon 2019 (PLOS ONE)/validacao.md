# Validação da base KTAS (Moon et al., 2019)

Arquivo: S1.xlsx do material suplementar. 1267 registros, 24 colunas.

## 1. Conferência com o artigo

| Item | Artigo | Base | Confere |
|---|---|---|---|
| Registros | 1267 | 1267 | sim |
| Discordâncias | 186 | 186 | sim |
| Subtriagem | 131 | 131 | sim |
| Supertriagem | 55 | 55 | sim |
| Kappa ponderado | 0,83 | linear 0.830; quadrático 0.875 | ver nota |

Nota: o artigo não diz qual peso usou no kappa.

## 2. Consistência do rótulo de erro

Regra: igual → 0; enfermeiro mais urgente (nível menor) → 1, supertriagem; menos urgente → 2, subtriagem.

- Linhas que violam a regra: 0
- Erros sem motivo registrado: 0

## 3. Faltantes e valores implausíveis

| Coluna | Vazios ou não numéricos | Fora da faixa | Faixa usada | Exemplos |
|---|---|---|---|---|
| Age | 0 | 2 | 16–110 | 15.5, 15.6 |
| SBP | 25 | 1 | 40–260 | 275, 측불 |
| DBP | 29 | 0 | 20–160 | 측불 |
| HR | 20 | 0 | 20–220 | 측불 |
| RR | 22 | 0 | 5–60 | 측불 |
| BT | 18 | 0 | 33–42 | 측불 |
| Saturation | 697 | 1 | 50–100 | , 20, 측불 |
| NRS_pain | 556 | 0 | 0–10 | #NULL! |

Colunas com células vazias: Saturation (688), Diagnosis in ED (2)

## 4. Códigos fora do dicionário (S2)

- Group: ok
- Sex: ok
- Arrival mode: ok
- Injury: ok
- Mental: ok
- Pain: ok
- Disposition: ok
- Error_group: ok
- mistriage: ok

Interpretação: em Pain, o código 0 aparece em todos os 553 casos sem nota de dor, então foi lido como "sem dor" (o S2 diz 2). Em Error_group, 0 = sem erro (os 1.081 casos corretos). Nos sinais vitais, "측불" é coreano para "não mensurável".

## 5. Distribuição dos níveis

| Nível | Enfermeiro | Especialista |
|---|---|---|
| 1 | 18 | 26 |
| 2 | 214 | 220 |
| 3 | 447 | 487 |
| 4 | 501 | 459 |
| 5 | 87 | 75 |

Matriz enfermeiro (linhas) × especialista (colunas):

| | E1 | E2 | E3 | E4 | E5 |
|---|---|---|---|---|---|
| N1 | 15 | 3 | 0 | 0 | 0 |
| N2 | 11 | 183 | 16 | 4 | 0 |
| N3 | 0 | 27 | 400 | 20 | 0 |
| N4 | 0 | 6 | 63 | 420 | 12 |
| N5 | 0 | 1 | 8 | 15 | 63 |

Motivos de erro (Error_group):

- Dor: 64
- Exame físico: 47
- Sinais vitais: 22
- Consciência: 13
- Doença de base: 9
- Início dos sintomas: 9
- Registro de outro PS: 9
- Outros: 7
- Psiquiátrico: 6

## 6. Utilidade para o paciente simulado

- Queixas com até 3 palavras: 1227 de 1267.
- Queixas distintas: 422.
- Diagnóstico, destino e permanência são posteriores à triagem: não podem entrar na ficha do paciente.

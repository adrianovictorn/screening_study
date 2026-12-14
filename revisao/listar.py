"""Lista registros para triagem. Uso: python listar.py <bloco> [inicio] [fim] [--resumo rid,rid,...]"""
import json, sys
r = json.load(open('resultados/registros.json', encoding='utf-8'))
if '--resumo' in sys.argv:
    for k in sys.argv[sys.argv.index('--resumo') + 1].split(','):
        v = r[k]
        print(f"### {k} | {v['ano']} | {v['revista']} | {v['tipos'][:60]} | pmcid={v['pmcid']}\n{v['titulo']}\n{v['resumo'][:int(__import__('os').environ.get('N','1100'))]}\n")
    sys.exit()
b = sys.argv[1]; ini = int(sys.argv[2]) if len(sys.argv) > 2 else 0; fim = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
for k, v in r.items():
    if b in v['blocos'] and ini <= int(k) < fim:
        t = v['tipos'].lower()
        f = 'L' if any(x in t for x in ('letter', 'comment', 'editorial')) else ('P' if 'preprint' in t else '')
        print(k, v['ano'], f, v['titulo'][:140])

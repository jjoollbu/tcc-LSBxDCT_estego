"""Embaralha e salva as 540 combinações em ordem_execucao.csv. Tarefa T3.4 (Luiz).

Monta as 540 combinações do experimento — 90 imagens (uso="experimento" no
manifesto) x 2 técnicas (lsb, dct) x 3 taxas (baixa, media, alta) — numa ordem
canônica e as embaralha UMA vez com o fluxo RNG_ORDEM (derivado da seed mestra
2026, em sementes.py). A ordem embaralhada distribui qualquer deriva térmica /
turbo da medição entre as duas técnicas, em vez de medir todo o LSB antes de
todo o DCT. Como a seed é fixa, o ordem_execucao.csv sai idêntico a cada geração.

O executar.py experimento lê este arquivo (colunas tecnica, taxa, id) e mede as
combinações exatamente nesta ordem.
Uso: python scripts/gerar_ordem.py
"""
import sys, pathlib
import pandas as pd
RAIZ = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from sementes import RNG_ORDEM

TECNICAS, TAXAS = ("lsb", "dct"), ("baixa", "media", "alta")

man = pd.read_csv(RAIZ / "dataset/manifest.csv", dtype={"id": str})
exp = man[man.uso == "experimento"]
if len(exp) != 90:
    sys.exit(f"Esperava 90 imagens de experimento no manifesto, encontrei {len(exp)}.")

# Ordem canônica (determinística, independe da ordem das linhas do manifesto):
# imagens por id crescente e, para cada imagem, técnica x taxa em ordem fixa.
ids = sorted(exp["id"], key=int)
combos = pd.DataFrame([{"tecnica": t, "taxa": x, "id": i}
                       for i in ids for t in TECNICAS for x in TAXAS])
assert len(combos) == 540, len(combos)

# Embaralha UMA vez com o fluxo dedicado à ordem (não consome os outros fluxos).
combos = combos.iloc[RNG_ORDEM.permutation(len(combos))].reset_index(drop=True)

destino = RAIZ / "ordem_execucao.csv"
combos.to_csv(destino, index=False, lineterminator="\n")  # LF: mesmo SHA-256 no Windows e na VM
print(f"{len(combos)} combinacoes salvas em {destino.name} "
      f"({combos['id'].nunique()} imagens x {len(TECNICAS)} tecnicas x {len(TAXAS)} taxas)")
print("primeiras 5 da ordem de execucao:")
print(combos.head().to_string(index=False))

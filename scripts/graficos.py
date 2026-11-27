"""Gráficos dos resultados, para o README e o artigo.

Só lê CSVs que os outros scripts já gravaram: nenhum número é digitado à mão e nada é medido de
novo. O script calcula apenas medianas e contagens para desenhar e rotular. Fontes, todas versionadas:
resultados/experimento/ (coleta congelada, commit a8ef486: resultados.csv e tabela_custo.csv),
resultados/experimento_lim099/ e resultados/reanalise_pos_feedback/. O resultados.csv lido tem de ter o
SHA-256 registrado no diário de decisões; caso contrário o script para.

Uso:  python scripts/graficos.py                    (lê a coleta de resultados/experimento/)
      python scripts/graficos.py <pasta da coleta>  (outra cópia da coleta, com os mesmos arquivos)
Saída: resultados/graficos/*.png e resultados/graficos/proveniencia_graficos.json

Cores: azul = LSB e a capa PNG; laranja = DCT e a capa JPEG; cinza = capas limpas (slots 1 e 2 da
paleta categórica, os mesmos de histograma_dct.png).
"""
import sys, json, hashlib, pathlib, datetime, subprocess, platform
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = pathlib.Path(__file__).parents[1]
LIM = RAIZ / "resultados" / "experimento_lim099"
REAN = RAIZ / "resultados" / "reanalise_pos_feedback"
SAIDA = RAIZ / "resultados" / "graficos"

TAXAS = ("baixa", "media", "alta")
ROT_TAXA = {"baixa": "Baixa\n0,004 bpp", "media": "Média\n0,03 bpp", "alta": "Alta\n0,06 bpp"}
COR = {"lsb": "#2a78d6", "dct": "#eb6834", "limpa": "#898781", "tinta": "#52514e", "fundo": "#fcfcfb"}
COR["png"], COR["jpeg"] = COR["lsb"], COR["dct"]
NOME = {"lsb": "LSB (PNG)", "dct": "DCT (JPEG)", "png": "Capas PNG", "jpeg": "Capas JPEG"}
SHA256_RESULTADOS = "12da2baf74be36774113af828197238d6f27df42147fdc3ac6c27a077f980022"   # coleta a8ef486
DESLOC = {"lsb": -0.13, "dct": 0.13, "png": -0.13, "jpeg": 0.13}

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"], "font.size": 9.5,
    "figure.facecolor": COR["fundo"], "axes.facecolor": COR["fundo"], "savefig.facecolor": COR["fundo"],
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.edgecolor": "#c3c2b7", "axes.labelcolor": COR["tinta"], "text.color": "#0b0b0b",
    "xtick.color": COR["tinta"], "ytick.color": COR["tinta"], "ytick.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e1e0d9", "grid.linewidth": 0.8,
    "axes.axisbelow": True, "legend.frameon": False, "axes.titlesize": 10.5, "axes.titleweight": "semibold",
    "axes.titlelocation": "left", "figure.titlesize": 12, "figure.titleweight": "semibold",
})

lidos, gerados = [], []


def ler(caminho, **kw):
    lidos.append(pathlib.Path(caminho)); return pd.read_csv(caminho, **kw)


def br(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def pc(x, d=1):
    return br(100 * x, d) + "%"


def pval(p):
    return "p BH < 0,001" if p < 0.001 else f"p BH = {br(p, 3)}"


def salvar(fig, nome, nota):
    fig.get_layout_engine().set(rect=(0, 0.045, 1, 0.955))        # reserva a faixa de baixo para a nota
    fig.text(0.01, 0.008, nota, fontsize=8, color="#898781", ha="left", va="bottom")
    fig.savefig(SAIDA / nome, dpi=160, metadata={"Software": None}); plt.close(fig)
    gerados.append(nome); print("gravado", nome)


def ponto_ic(ax, x, y, lo, hi, cor, rotulo=None, ms=7, rot_valor=None, lado="right"):
    """Ponto com intervalo; o anel da cor do fundo separa pontos sobrepostos."""
    y, lo, hi = map(np.asarray, (y, lo, hi))
    ax.errorbar(x, y, yerr=[y - lo, hi - y], fmt="o", color=cor, ms=ms, mec=COR["fundo"], mew=1.8,
                elinewidth=2, capsize=0, label=rotulo, zorder=3)
    if rot_valor is not None:
        dx = 0.07 if lado == "right" else -0.07
        for xi, yi, t in zip(np.atleast_1d(x), np.atleast_1d(y), rot_valor):
            ax.text(xi + dx, yi, t, fontsize=8, color=COR["tinta"], va="center",
                    ha="left" if lado == "right" else "right")


def eixo_taxas(ax):
    ax.set_xticks(range(3), [ROT_TAXA[t] for t in TAXAS]); ax.set_xlim(-0.55, 2.55)
    ax.set_xlabel("Taxa de inserção")


def pct(ax, lo=0, hi=100):
    ax.set_ylim(lo, hi); ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")


# ------------------------------------------------------------------------------------------------
def fig_custo(fonte, res):
    """Razão de tempo DCT/LSB (com IC por bootstrap) e memória de pico, da coleta."""
    cu = ler(fonte / "tabela_custo.csv")
    fig, ax = plt.subplots(1, 3, figsize=(12.5, 4.3), constrained_layout=True)
    for a, op, tit in ((ax[0], "esconder", "Esconder: tempo da DCT ÷ tempo do LSB"),
                       (ax[1], "extrair", "Extrair: tempo da DCT ÷ tempo do LSB")):
        g = cu[cu.metrica == f"tempo_{op}"].set_index("taxa").loc[list(TAXAS)]
        ponto_ic(a, np.arange(3), g.razao, g.ic_inf, g.ic_sup, COR["tinta"],
                 rot_valor=[f"{br(v, 0)}×" for v in g.razao])
        a.set_title(tit); a.set_ylim(0, max(cu[cu.metrica.str.startswith("tempo")].ic_sup) * 1.12)
        a.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}×"); eixo_taxas(a)
    ax[0].set_ylabel("Quantas vezes a DCT é mais lenta")
    m = res.groupby(["tecnica", "taxa"]).mem_pico_esconder.median() / 1024
    for tc in ("lsb", "dct"):
        v = m.loc[tc].loc[list(TAXAS)]
        ax[2].bar(np.arange(3) + DESLOC[tc], v, width=0.24, color=COR[tc], label=NOME[tc])
        for xi, yi in zip(np.arange(3) + DESLOC[tc], v):
            ax[2].text(xi, yi + 15, f"{br(yi, 0)}", ha="center", va="bottom", fontsize=8, color=COR["tinta"])
    ax[2].set_title("Memória de pico ao esconder (mediana)"); ax[2].set_ylabel("KiB")
    ax[2].legend(loc="upper left"); eixo_taxas(ax[2]); ax[2].set_ylim(0, m.max() * 1.4)
    fig.suptitle("Custo computacional: a DCT é dezenas de vezes mais lenta e usa mais memória")
    salvar(fig, "01_custo.png", "Tempo: mediana de 30 repetições por imagem (blocos de 100 chamadas); razão = média geométrica "
           "das razões por imagem, IC 95% por bootstrap, n = 90 pares por taxa. Fonte: resultados/experimento/ (tabela_custo.csv e resultados.csv).")


def caixas(ax, dados, rotulo_mediana):
    """dados: {tecnica: [array por taxa]}; caixas finas lado a lado e os pontos de cada imagem."""
    rng = np.random.default_rng(0)                                  # só o espalhamento horizontal dos pontos
    for tc, series in dados.items():
        pos = np.arange(3) + DESLOC[tc]
        b = ax.boxplot(series, positions=pos, widths=0.2, patch_artist=True, showfliers=False,
                       medianprops=dict(color=COR[tc], lw=2), whiskerprops=dict(color=COR[tc], lw=1.2),
                       capprops=dict(color=COR[tc], lw=1.2), boxprops=dict(edgecolor=COR[tc], lw=1.2))
        for p in b["boxes"]:
            p.set_facecolor(COR[tc] + "22")
        for xi, s in zip(pos, series):
            ax.scatter(xi + rng.uniform(-0.07, 0.07, len(s)), s, s=7, color=COR[tc], alpha=0.35, lw=0, zorder=2)
            ax.text(xi + (-0.14 if tc in ("lsb", "png") else 0.14), np.median(s), rotulo_mediana(np.median(s)),
                    fontsize=8, color=COR["tinta"], va="center", ha="right" if tc in ("lsb", "png") else "left")
    ax.set_xticks(range(3), [ROT_TAXA[t] for t in TAXAS]); ax.set_xlim(-0.6, 2.6); ax.set_xlabel("Taxa de inserção")


def fig_qualidade(res):
    """PSNR e SSIM por imagem; mais alto = estego mais parecida com a capa."""
    psnr, ssim = ({tc: [res[(res.tecnica == tc) & (res.taxa == t)][col].to_numpy() for t in TAXAS]
                   for tc in ("lsb", "dct")} for col in ("psnr", "ssim"))
    fig, ax = plt.subplots(1, 2, figsize=(12.8, 4.4), constrained_layout=True)
    caixas(ax[0], psnr, lambda m: f"{br(m)} dB")
    ax[0].set_title("PSNR (capa × estego)"); ax[0].set_ylabel("dB (maior = menos distorção)")
    ax[0].legend([plt.Rectangle((0, 0), 1, 1, fc=COR[t] + "22", ec=COR[t]) for t in ("lsb", "dct")],
                 [NOME["lsb"], NOME["dct"]], loc="upper right")
    caixas(ax[1], ssim, lambda m: br(m, 4))
    ax[1].set_title("SSIM (capa × estego)"); ax[1].set_ylabel("SSIM (1 = idêntica)")
    ax[1].yaxis.set_major_formatter(lambda v, _: br(v, 3))
    fig.suptitle("Qualidade: as duas técnicas ficam muito acima de 40 dB, mas o LSB distorce bem menos")
    salvar(fig, "02_qualidade.png", "Cada ponto é uma imagem (90 por caixa). LSB: capa PNG × estego PNG; DCT: capa JPEG × "
           "estego JPEG decodificadas (D-19). Fonte: resultados/experimento/resultados.csv.")


def fig_deteccao():
    """Sensibilidade das estego e falso positivo das capas limpas, nos limiares 0,95 e 0,99."""
    fn = ler(LIM / "tabela_fn_lim099.csv"); fp = ler(LIM / "tabela_fp_lim099.csv")
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.5), constrained_layout=True, gridspec_kw={"width_ratios": [3, 3, 2.2]})
    for a, L in ((ax[0], 0.95), (ax[1], 0.99)):
        for tc in ("lsb", "dct"):
            g = fn[(fn.limiar == L) & (fn.tecnica == tc)].set_index("taxa").loc[list(TAXAS)]
            ponto_ic(a, np.arange(3) + DESLOC[tc], 100 * g.sensibilidade, 100 * g.sens_ic_inf, 100 * g.sens_ic_sup,
                     COR[tc], NOME[tc], rot_valor=[pc(s, 0) for s in g.sensibilidade],
                     lado="left" if tc == "lsb" else "right")
        a.set_title(f"Estego detectadas, limiar {br(L, 2)}" + (" (pré-registrado)" if L == 0.95 else " (sensibilidade)"))
        pct(a); eixo_taxas(a)
    ax[0].set_ylabel("Sensibilidade"); ax[0].legend(loc="upper left")
    for fmt in ("png", "jpeg"):
        g = fp[fp.formato == fmt].set_index("limiar").loc[[0.95, 0.99]]
        ponto_ic(ax[2], np.arange(2) + DESLOC[fmt], 100 * g.fp, 100 * g.fp_ic_inf, 100 * g.fp_ic_sup, COR[fmt], NOME[fmt],
                 rot_valor=[f"{n}/{t}" for n, t in zip(g.fp_n, g.n)], lado="left" if fmt == "png" else "right")
    ax[2].set_title("Capas limpas acusadas (falso positivo)"); pct(ax[2], 0, 40)
    ax[2].set_xticks([0, 1], ["Limiar 0,95", "Limiar 0,99"]); ax[2].set_xlim(-0.6, 1.6); ax[2].legend(loc="upper right")
    fig.suptitle("Detecção pelo qui-quadrado: as duas técnicas são achadas nas taxas média e alta; o PNG gera falsos positivos")
    salvar(fig, "03_deteccao.png", "Detectado/acusado se p_max ≥ limiar (D-12). n = 90 imagens por ponto; barras = IC 95% de "
           "Wilson. Fonte: tabela_fn_lim099.csv e tabela_fp_lim099.csv.")


def fig_mcnemar():
    """Pares em que só uma das técnicas foi detectada (os que o McNemar compara)."""
    d = ler(LIM / "tabela_deteccao_lim099.csv")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.3), constrained_layout=True, sharey=True)
    topo = d[["so_lsb", "so_dct"]].to_numpy().max()
    for a, L in zip(ax, (0.95, 0.99)):
        g = d[d.limiar == L].set_index("taxa").loc[list(TAXAS)]
        for tc, col in (("lsb", "so_lsb"), ("dct", "so_dct")):
            x = np.arange(3) + DESLOC[tc]
            a.bar(x, g[col], width=0.24, color=COR[tc], label=f"Só o {tc.upper()} foi detectado")
            for xi, yi in zip(x, g[col]):
                a.text(xi, yi + 0.4, str(yi), ha="center", va="bottom", fontsize=8.5, color=COR["tinta"])
        for xi, (p, s, h) in enumerate(zip(g.p_bh, g.significativo_bh, g[["so_lsb", "so_dct"]].max(axis=1))):
            a.text(xi, h + 2.5, pval(p) + ("" if s else "\n(sem diferença)"), ha="center", va="bottom",
                   fontsize=8, color=COR["tinta"])
        a.set_title(f"Limiar {br(L, 2)}"); eixo_taxas(a); a.set_ylim(0, topo * 1.6)
    ax[0].set_ylabel("Pares discordantes (de 90)"); ax[0].legend(loc="upper left")
    fig.suptitle("Teste de McNemar (LSB × DCT na mesma imagem): nenhuma diferença significativa nos dois limiares")
    salvar(fig, "04_mcnemar.png", "McNemar exato pareado; p ajustado por Benjamini-Hochberg na família de detecção. "
           "Os pares em que as duas ou nenhuma foram detectadas não entram no teste. Fonte: tabela_deteccao_lim099.csv.")


def fig_pmax():
    """Distribuição do p_max: capas limpas × estego, para ver onde o limiar corta."""
    pm = ler(REAN / "p_max_absoluto.csv", dtype={"id": str})
    rng = np.random.default_rng(0)                                  # só o espalhamento vertical dos pontos
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), constrained_layout=True, sharey=True)
    linhas = [("limpa", None, "Capas limpas")] + [("estego", t, f"Estego, taxa {ROT_TAXA[t].split(chr(10))[0].lower()}")
                                                   for t in TAXAS]
    for a, tc in zip(ax, ("lsb", "dct")):
        for i, (grp, tx, nome) in enumerate(linhas):
            s = pm[(pm.grupo == grp) & (pm.tecnica == tc) & ((pm.taxa == tx) if tx else True)].p_max_coleta.to_numpy()
            y = len(linhas) - 1 - i
            a.scatter(s, y + rng.uniform(-0.25, 0.25, len(s)), s=12, lw=0, alpha=0.55,
                      color=COR["limpa"] if grp == "limpa" else COR[tc], zorder=2)
            k = int((s >= 0.95).sum())
            a.text(1.04, y, f"{k}/{len(s)} ≥ 0,95", va="center", fontsize=8.5, color=COR["tinta"])
        a.axvline(0.95, color="#0b0b0b", lw=1, zorder=1)
        a.text(0.94, len(linhas) - 0.45, "limiar 0,95", ha="right", fontsize=8, color=COR["tinta"])
        a.set_yticks(range(len(linhas)), [n for _, _, n in reversed(linhas)]); a.set_ylim(-0.6, len(linhas) - 0.2)
        a.set_xlim(-0.02, 1.012); a.grid(axis="x"); a.xaxis.set_major_formatter(lambda v, _: br(v, 1)); a.grid(axis="y", visible=False)
        a.set_xlabel("p_max do qui-quadrado (perto de 1 = pares equilibrados, sinal de esteganografia)")
        a.set_title(f"{NOME[tc]}")
    fig.suptitle("p_max por imagem: as estego se acumulam perto de 1; algumas capas PNG limpas também")
    salvar(fig, "05_pmax.png", "Cada ponto é uma imagem (90 por linha); o espalhamento vertical é só visual. "
           "Fonte: p_max_absoluto.csv (coluna p_max_coleta, idêntica à coleta).")


def fig_auc():
    """AUC do p_max com IC 95% por bootstrap: separação entre estego e capas limpas em todos os limiares."""
    au = ler(REAN / "auc_bootstrap.csv")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.3), constrained_layout=True, sharey=True)
    for a, regra, tit in ((ax[0], "original_1pct", "Janelas pré-registradas (1% a 100%)"),
                          (ax[1], "absoluta_256", "Janelas absolutas de 256 amostras (reanálise)")):
        for tc in ("lsb", "dct"):
            g = au[(au.regra == regra) & (au.tecnica == tc)].set_index("taxa").loc[list(TAXAS)]
            ponto_ic(a, np.arange(3) + DESLOC[tc], g.auc, g.ic_inf, g.ic_sup, COR[tc], NOME[tc],
                     rot_valor=[br(v, 4 if v > 0.999 else 3) for v in g.auc], lado="left" if tc == "lsb" else "right")
        a.axhline(0.5, color="#c3c2b7", lw=1); a.text(2.5, 0.505, "0,5 = acaso", ha="right", fontsize=8, color="#898781")
        a.set_title(tit); eixo_taxas(a); a.set_ylim(0.45, 1.03)
        a.yaxis.set_major_formatter(lambda v, _: br(v, 1))
    ax[0].set_ylabel("AUC (1 = separação perfeita)"); ax[0].legend(loc="lower center", bbox_to_anchor=(0.5, 0.1))
    fig.suptitle("AUC: o detector separa melhor as estego DCT das capas limpas do que as estego LSB")
    salvar(fig, "06_auc.png", "AUC = P(p_estego > p_limpa), 90 estego × 90 capas limpas do mesmo formato; IC 95% por "
           "bootstrap estratificado (2.000 reamostragens). Análise exploratória. Fonte: auc_bootstrap.csv.")


def fig_janelas():
    """Sensibilidade das conclusões ao tamanho das janelas do qui-quadrado."""
    fp = ler(REAN / "janelas_absolutas_fp.csv"); se = ler(REAN / "janelas_absolutas_sensibilidade.csv")
    mc = ler(REAN / "janelas_absolutas_mcnemar.csv")
    regras = ["original_1pct", "absoluta_128", "absoluta_256", "absoluta_512"]
    rot = ["Pré-registrada\n(1% a 100%)", "Passo 128", "Passo 256", "Passo 512"]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.4), constrained_layout=True)
    x = np.arange(len(regras))
    for fmt in ("png", "jpeg"):
        g = fp[fp.formato == fmt].set_index("regra").loc[regras]
        ponto_ic(ax[0], x + DESLOC[fmt], 100 * g.fp, 100 * g.fp_ic_inf, 100 * g.fp_ic_sup, COR[fmt], NOME[fmt],
                 rot_valor=[f"{n}/{t}" for n, t in zip(g.fp_n, g.n)], lado="left" if fmt == "png" else "right")
    ax[0].set_title("Capas limpas acusadas (falso positivo)"); pct(ax[0], 0, 45); ax[0].legend(loc="upper left")
    for tc in ("lsb", "dct"):
        g = se[(se.tecnica == tc) & (se.taxa == "baixa")].set_index("regra").loc[regras]
        ponto_ic(ax[1], x + DESLOC[tc], 100 * g.sensibilidade, 100 * g.sens_ic_inf, 100 * g.sens_ic_sup, COR[tc],
                 NOME[tc], rot_valor=[pc(s, 0) for s in g.sensibilidade], lado="left" if tc == "lsb" else "right")
    m = mc[mc.taxa == "baixa"].set_index("regra").loc[regras]
    for xi, p in zip(x, m.p_bh):
        ax[1].text(xi, 96, pval(p).replace("p BH", "McNemar p BH"), ha="center", fontsize=7.5, color=COR["tinta"])
    ax[1].set_title("Estego detectadas na taxa baixa"); pct(ax[1]); ax[1].legend(loc="lower right")
    for a in ax:
        a.set_xticks(x, rot); a.set_xlim(-0.6, len(regras) - 0.4); a.set_xlabel("Janelas do qui-quadrado")
    fig.suptitle("Janelas de tamanho absoluto: detectam mais LSB na taxa baixa, mas também acusam mais capas limpas")
    salvar(fig, "07_janelas_absolutas.png", "Limiar 0,95; n = 90 por ponto; IC 95% de Wilson. Reanálise de sensibilidade "
           "posterior à coleta. Fonte: janelas_absolutas_fp/sensibilidade/mcnemar.csv.")


def fig_parseval():
    """MSE da DCT medido × previsto pelo teorema de Parseval."""
    v = ler(REAN / "verif_parseval.csv", dtype={"id": str})
    r = ler(REAN / "verif_parseval_resumo.csv").set_index("taxa").loc["todas"]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.8), constrained_layout=True, sharex=True, sharey=True)
    lim = [min(v.mse_previsto.min(), v.mse_medido.min()) * 0.8, max(v.mse_modelo_arredondado.max(), v.mse_medido.max()) * 1.25]
    for a, col, tit, rr, razao in ((ax[0], "mse_previsto", "Parseval: Σ(Δ·q)² / N", r.pearson_previsto, r.razao_mediana_previsto),
                                   (ax[1], "mse_modelo_arredondado", "Parseval + arredondamento e corte 0–255",
                                    r.pearson_arredondado, r.razao_mediana_arredondado)):
        a.plot(lim, lim, color="#c3c2b7", lw=1, zorder=1); a.text(0.065, 0.065 / 1.35, "medido = previsto",          # num trecho sem pontos
                                                                   fontsize=8, color="#898781", ha="left", rotation=0)
        a.scatter(v[col], v.mse_medido, s=14, color=COR["dct"], alpha=0.6, lw=0, zorder=2)
        a.set_xscale("log"); a.set_yscale("log"); a.set_xlim(lim); a.set_ylim(lim); a.grid(axis="both")
        a.set_title(tit); a.set_xlabel("MSE previsto")
        a.text(0.03, 0.95, f"r = {br(rr, 3 if rr < 0.999 else 6)}\nmedido/previsto (mediana) = {br(razao, 3)}",
               transform=a.transAxes, va="top", fontsize=8.5, color=COR["tinta"])
    ax[0].set_ylabel("MSE medido (capa JPEG × estego JPEG)")
    fig.suptitle("A distorção da DCT é explicada pelos passos de quantização mais o arredondamento dos pixels")
    salvar(fig, "08_parseval.png", "Cada ponto é uma estego DCT (n = 270). Δ = alteração do coeficiente, q = passo de "
           "quantização, N = 262.144 pixels. Fonte: verif_parseval.csv e verif_parseval_resumo.csv.")


def fig_assimetria():
    """Assimetria dos pares 2k/2k+1 dos coeficientes DCT, capa × estego (objetivo e)."""
    h = ler(REAN / "histograma_dct_resumo.csv")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.3), constrained_layout=True, sharey=True)
    for a, reg, tit in ((ax[0], "inserida", "Nas posições usadas pela inserção"),
                        (ax[1], "global", "Em todas as posições elegíveis")):
        g = h[h.regiao == reg].set_index("taxa").loc[list(TAXAS)]
        for papel, cor, d, nome in (("capa", COR["limpa"], -0.13, "Capa"), ("estego", COR["dct"], 0.13, "Estego DCT")):
            ponto_ic(a, np.arange(3) + d, g[f"{papel}_mediana"], g[f"{papel}_q1"], g[f"{papel}_q3"], cor, nome,
                     rot_valor=[br(m, 3) for m in g[f"{papel}_mediana"]], lado="left" if papel == "capa" else "right")
        a.set_title(tit); eixo_taxas(a); a.set_ylim(0, 0.8)
        a.yaxis.set_major_formatter(lambda v, _: br(v, 1))
    ax[0].set_ylabel("Assimetria A dos pares (0 = equilíbrio total)"); ax[0].legend(loc="upper right")
    fig.suptitle("Histograma da DCT: a inserção equilibra os pares de valores, o sinal que o qui-quadrado procura")
    salvar(fig, "09_assimetria_dct.png", "A = Σ|h(2k) − h(2k+1)| / Σ(h(2k) + h(2k+1)); mediana e intervalo interquartil, "
           "n = 90 por ponto. Fonte: histograma_dct_resumo.csv (o histograma completo está em histograma_dct.png).")


# ------------------------------------------------------------------------------------------------
def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    fonte = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else RAIZ / "resultados" / "experimento"
    for arq in ("resultados.csv", "tabela_custo.csv"):
        if not (fonte / arq).exists():
            sys.exit(f"PARE: {fonte / arq} não existe (a coleta é versionada em resultados/experimento/).")
    if hashlib.sha256((fonte / "resultados.csv").read_bytes()).hexdigest() != SHA256_RESULTADOS:
        sys.exit("PARE: resultados.csv não é o da coleta congelada (SHA-256 diferente do diário).")
    res = ler(fonte / "resultados.csv", dtype={"id": str})
    assert len(res) == 540, "resultados.csv inesperado"
    fig_custo(fonte, res)
    fig_qualidade(res); fig_deteccao(); fig_mcnemar(); fig_pmax(); fig_auc(); fig_janelas(); fig_parseval()
    fig_assimetria()

    sha = lambda q: hashlib.sha256(q.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    rel = lambda q: str(q.relative_to(RAIZ)).replace("\\", "/") if q.is_relative_to(RAIZ) else str(q)
    git = lambda *a: subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, text=True).stdout.strip()
    prov = {"gerado_em": datetime.datetime.now(datetime.timezone.utc).isoformat(), "script": "scripts/graficos.py",
            "commit_repositorio": git("rev-parse", "HEAD"), "sha256_script_lf": sha(pathlib.Path(__file__)),
            "nota": "SHA-256 com fim de linha LF (= blob no Git)", "coleta": rel(fonte),
            "entradas_sha256_lf": {rel(q): sha(q) for q in dict.fromkeys(lidos)}, "graficos": gerados,
            "ambiente": {"sistema": platform.platform(), "python": platform.python_version(),
                         "matplotlib": matplotlib.__version__, "pandas": pd.__version__, "numpy": np.__version__}}
    (SAIDA / "proveniencia_graficos.json").write_text(json.dumps(prov, indent=2, ensure_ascii=False) + "\n",
                                                     encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

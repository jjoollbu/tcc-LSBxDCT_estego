# tcc-stegware — LSB × DCT

Comparação experimental entre duas técnicas de esteganografia em imagens: **LSB** (domínio
espacial, imagem PNG) e **DCT** (domínio da frequência, JPEG com fator de qualidade 95). As duas
escondem os mesmos artefatos simulados e inertes (bytes pseudoaleatórios, sem nenhum código
executável) nas mesmas imagens da BOSSBase 1.01, e são comparadas em quatro frentes:

1. **Custo computacional**: tempo, CPU e memória para esconder e extrair.
2. **Qualidade**: quanto a imagem estego difere da capa (PSNR, SSIM e MSE).
3. **Recuperação**: se o artefato sai idêntico (SHA-256 e taxa de erro de bits).
4. **Detecção**: se o ataque qui-quadrado de Westfeld e Pfitzmann encontra o conteúdo escondido,
   e quantas capas limpas ele acusa por engano.

- Repositório: https://github.com/jjoollbu/tcc-LSBxDCT_estego
- Equipe: Jonmar, Oséias, Osmar, Luiz e Ana.
- Commit da coleta do experimento: `a8ef486` (a8ef486b9ca8c77c2e7f0efc53856d5527879d8f). Os dados
  da coleta (`resultados.csv`, 540 linhas; `limpas.csv`, 180 linhas; `tempos.csv`; as tabelas do
  `analise.py` e o `ambiente.json`) estão versionados em `resultados/experimento/`, sem alteração;
  o SHA-256 de cada arquivo está em `docs/diario-decisoes.md`.
- Codificador das capas JPEG: jpeglib 1.0.2 (libjpeg), `jpeglib.from_spatial(img).write_spatial(arquivo, qt=95)`
  em `scripts/preparar_capas.py`, com a tabela de quantização padrão da libjpeg escalada para QF 95.
  A estego DCT é gravada com `write_dct`, sem recompressão.
- Reanálises de sensibilidade posteriores à coleta (nov/2026): `resultados/reanalise_pos_feedback/`
  (resumo em `RESUMO.md`). **Os resultados pré-registrados continuam sendo os principais.**

---

## Resultados em resumo

| Frente | LSB (PNG) | DCT (JPEG) | Leitura |
|---|---|---|---|
| Tempo para esconder | referência | 55× a 61× mais lento | a DCT custa dezenas de vezes mais |
| Tempo para extrair | referência | 113× a 203× mais lento | idem, com a maior diferença na taxa baixa |
| Memória de pico ao esconder (mediana) | 260 a 303 KiB | 1.013 a 1.041 KiB | a DCT usa 3,4× a 3,9× mais |
| PSNR (mediana, taxa baixa → alta) | 75,1 → 63,4 dB | 64,0 → 51,7 dB | as duas são imperceptíveis (> 40 dB); o LSB distorce menos |
| Recuperação do artefato | 270/270 idênticos | 270/270 idênticos | taxa de erro de bits 0 nas 540 estego |
| Estego detectadas (limiar 0,95; taxa baixa / média / alta) | 31% / 82% / 83% | 36% / 87% / 93% | sem diferença significativa (McNemar, p BH ≥ 0,19) |
| Capas limpas acusadas (falso positivo) | 16/90 PNG (17,8%) | 0/90 JPEG | o detector erra nas capas PNG |
| AUC do detector (taxa baixa / média / alta) | 0,62 / 0,88 / 0,89 | 0,95 / 0,999 / 0,9996 | estego DCT se separam melhor das capas limpas |

Todos os números vêm dos CSVs gerados pelos scripts (ver [Gráficos](#gráficos-dos-resultados)).
Tempo e memória foram medidos no ambiente da coleta e só valem como comparação entre as técnicas
(ver DESVIO-03 em `docs/diario-decisoes.md`).

---

## Desenho do experimento

| Item | Escolha | Decisão |
|---|---|---|
| Base | BOSSBase 1.01: 10.000 imagens 512×512, tons de cinza, sem compressão; nada é redimensionado | D-04, D-05 |
| Imagens | 90 no experimento (30 por textura) + 30 no piloto, sorteadas com seed 2026 | D-10 |
| Textura | gradiente médio de Sobel; categorias = quintis 1 (baixa), 3 (média) e 5 (alta) | D-06 |
| Filtro | capacidade DCT ≥ 17.301 bits (110% da taxa alta) | D-10 |
| LSB | substituição do último bit, 1 bit por pixel, sequencial em ordem de varredura; estego em PNG | D-01, D-02 |
| DCT | troca do LSB dos coeficientes quantizados (estilo Jsteg) em 26 posições de média frequência (i + j de 4 a 7), só nos coeficientes ≠ 0 e ≠ 1; lidos e gravados com jpeglib, sem recompressão | D-03 |
| JPEG | QF 95, tabela padrão, um canal | D-07 |
| Artefatos | bytes pseudoaleatórios (PCG64, seed 2026): 131, 983 e 1.966 bytes | D-08 |
| Taxas | 0,004 · 0,03 · 0,06 bits por pixel (baixa, média e alta), iguais para as duas técnicas | D-09 |
| Custo | 30 repetições medidas + 5 de aquecimento, cada uma com 100 chamadas; a observação é a mediana | D-11 |
| Qualidade | LSB: capa PNG × estego PNG; DCT: capa JPEG × estego JPEG, ambas decodificadas | D-19 |
| Detector | qui-quadrado em janelas acumuladas de 1% a 100% da amostra; `p_max` = maior p-valor; detectado se `p_max ≥ 0,95` | D-12, D-18 |
| Leitura do detector | na mesma ordem usada para esconder (princípio de Kerckhoffs) | D-18 |
| Estatística | a imagem é a unidade; testes pareados (t pareado ou Wilcoxon, McNemar exato); α = 0,05 com Benjamini-Hochberg por família | D-15 a D-17 |

Cada decisão, com justificativa e alternativas descartadas, está em
[`docs/diario-decisoes.md`](docs/diario-decisoes.md), junto com os desvios do protocolo.

> No qui-quadrado deste trabalho, **p alto** significa pares de valores equilibrados, que é o
> sinal de esteganografia. Por isso a regra é `p_max ≥ 0,95`, e não `p < 0,05`.

---

## Estrutura do repositório

```
tcc-LSBxDCT_estego/
├── src/                      técnicas, métricas, detector, custo e estatística
│   ├── lsb.py                esconder_lsb / extrair_lsb
│   ├── dct.py                esconder_dct / extrair_dct / capacidade_dct (banda de 26 posições)
│   ├── quiquadrado.py        detector qui-quadrado (p_max e, na reanálise, p_max_absoluto)
│   ├── qualidade.py          MSE, PSNR e SSIM
│   ├── custo.py              tempo, CPU e memória
│   └── estatistica.py        testes pareados, McNemar, IC de Wilson, bootstrap e BH
├── scripts/                  preparação, execução, análise e gráficos (rodar da raiz)
├── tests/test_tecnicas.py    13 testes: ida e volta, alteração mínima e capacidade
├── dataset/
│   ├── payloads/             os três artefatos (.bin) versionados
│   ├── selecao.csv           as 120 imagens sorteadas (experimento + piloto)
│   ├── todas_imagens.csv     textura e capacidade das 10.000 imagens
│   ├── manifest.csv          SHA-256 de cada imagem original e capa
│   ├── imagens/              (fora do Git) os 10.000 .pgm da BOSSBase
│   └── capas/                (fora do Git) 120 PNG + 120 JPEG
├── resultados/
│   ├── piloto/               coleta e tabelas do piloto
│   ├── experimento/          coleta congelada do experimento (commit a8ef486); não editar
│   ├── experimento_lim099/   reanálise com limiar 0,99 e FP estrutural em PNG
│   ├── reanalise_pos_feedback/  reanálises de nov/2026 (RESUMO.md)
│   └── graficos/             gráficos dos resultados (scripts/graficos.py)
├── docs/diario-decisoes.md   decisões D-01 a D-20, registros e desvios
└── COMO_RODAR.md             roteiro passo a passo para a equipe
```

---

## Como rodar

O roteiro completo, com problemas comuns, está em [`COMO_RODAR.md`](COMO_RODAR.md). Em resumo
(Python **3.12**, a partir da raiz do repositório):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q          # esperado: 13 passed (não precisa de imagens)
```

### Pipeline completo

As etapas 2 em diante precisam das imagens em `dataset/imagens/` (fora do Git).

| Etapa | Comando | Saída |
|---|---|---|
| 1. Artefatos | `python scripts/gerar_payloads.py` | `dataset/payloads/*.bin` |
| 2. Sorteio | `python scripts/selecionar_imagens.py` | `dataset/selecao.csv`, `todas_imagens.csv` |
| 3. Capas | `python scripts/preparar_capas.py` | `dataset/capas/`, `manifest.csv` |
| 4. Ambiente e ordem | `python scripts/coletar_ambiente.py` · `python scripts/gerar_ordem.py` | `ambiente.json`, `ordem_execucao.csv` |
| 5. Execução | `python scripts/executar.py piloto` (ou `experimento`) | `resultados.csv`, `tempos.csv` |
| 6. Capas limpas | `python scripts/analisar_limpas.py piloto` (ou `experimento`) | `limpas.csv` |
| 7. Tabelas | `python scripts/analise.py piloto` (ou `experimento`) | `tabela_custo/qualidade/deteccao/fn/fp.csv` |
| 8. Limiar 0,99 e FP | `python scripts/reanalise_limiar.py resultados/experimento` · `python scripts/fp_estrutural.py resultados/experimento` | `resultados/experimento_lim099/` |
| 9. Reanálises | `python scripts/<script>.py resultados/experimento` para `diag_fp_janelas`, `reanalise_janelas_absolutas`, `verif_parseval`, `auc_bootstrap`, `histograma_dct` | `resultados/reanalise_pos_feedback/` |
| 10. Gráficos | `python scripts/graficos.py` | `resultados/graficos/` |

A coleta do experimento já vem no clone, em `resultados/experimento/`, então as etapas 8 e 10 rodam
sem nenhuma imagem; a etapa 9 regenera as estego e precisa de `dataset/capas/`. Não rode as etapas
5 a 7 com `experimento`: elas regravariam a coleta congelada. `executar.py` recusa rodar com código
sem commit e retoma de onde parou se for interrompido.

---

## Gráficos dos resultados

Gerados por `scripts/graficos.py` a partir dos CSVs (nenhum número digitado à mão). Em todos,
**azul = LSB / capa PNG** e **laranja = DCT / capa JPEG**; as barras verticais são intervalos de
confiança de 95%, salvo indicação.

### 1. Custo computacional

![Razão de tempo DCT/LSB e memória de pico](resultados/graficos/01_custo.png)

A DCT é 55× a 61× mais lenta para esconder e 113× a 203× mais lenta para extrair, e usa 3,4× a
3,9× mais memória. Os intervalos de confiança são tão estreitos que mal aparecem. A vantagem do LSB
é maior na taxa baixa e diminui à medida que a taxa sobe.

### 2. Qualidade

![PSNR e SSIM por imagem](resultados/graficos/02_qualidade.png)

As duas técnicas ficam muito acima do limiar usual de imperceptibilidade (40 dB), mas o LSB
distorce bem menos: cerca de 11 a 12 dB a mais de PSNR em todas as taxas. A diferença é
significativa em todas as métricas e taxas (`resultados/experimento/tabela_qualidade.csv`). A causa está no gráfico 8.

### 3. Detecção e falsos positivos

![Sensibilidade por taxa e falsos positivos](resultados/graficos/03_deteccao.png)

Na taxa baixa, o detector encontra só cerca de um terço das estego das duas técnicas; nas taxas
média e alta, mais de 80%. O limiar 0,99 (calibração prevista na D-12, aqui como análise de
sensibilidade) reduz o falso positivo em PNG de 16 para 12 em 90, mas derruba a detecção, sobretudo
na DCT. Nas capas JPEG não houve nenhum falso positivo.

### 4. Comparação pareada (McNemar)

![Pares discordantes por taxa](resultados/graficos/04_mcnemar.png)

O McNemar compara só as imagens em que uma técnica foi detectada e a outra não. Com 0,95 a DCT tem
mais pares "só ela detectada" nas três taxas; com 0,99 a direção se inverte nas taxas baixa e média.
Nenhuma diferença é significativa: **no ponto de corte fixo, nenhuma das técnicas é mais
detectável que a outra.**

### 5. Onde o limiar corta

![Distribuição do p_max por imagem](resultados/graficos/05_pmax.png)

As estego se acumulam perto de `p_max = 1`, mais concentradas na DCT. Nas capas PNG limpas, 16
passam do limiar e se misturam com as estego, o que explica o falso positivo; nas capas JPEG
limpas, o maior `p_max` fica abaixo de 0,95.

### 6. AUC: separação independente do limiar

![AUC com IC por bootstrap](resultados/graficos/06_auc.png)

A AUC compara estego e capas limpas em todos os limiares de uma vez. Nas três taxas a DCT separa
melhor (0,95 a 0,9996 contra 0,62 a 0,89 no LSB), e os intervalos não se sobrepõem, nem com as
janelas originais nem com as janelas absolutas. É uma análise exploratória: complementa o McNemar,
sem substituí-lo.

### 7. Sensibilidade ao tamanho das janelas

![FP e detecção com janelas absolutas](resultados/graficos/07_janelas_absolutas.png)

Trocar as janelas de 1% a 100% por janelas de tamanho fixo (128, 256 ou 512 amostras) faz o LSB
ser bem mais detectado na taxa baixa (62% a 72%, contra 31%), e o McNemar passa a apontar o LSB
como mais detectável nessa taxa. Mas o falso positivo também sobe (21 a 25 em 90 no PNG). A
comparação na taxa baixa depende, portanto, do tamanho das janelas, e isso entra como limitação.

### 8. Por que a DCT distorce mais (Parseval)

![MSE medido × previsto](resultados/graficos/08_parseval.png)

Trocar o LSB de um coeficiente quantizado muda o pixel em Δ·q, em que q é o passo de quantização
(2 a 7 nesta banda, com QF 95). Pelo teorema de Parseval, o MSE previsto acompanha o medido
(r = 0,990), mas fica abaixo dele; incluindo o arredondamento e o corte dos pixels em 0–255, a
previsão fica praticamente exata (razão mediana 1,001). O passo de quantização explica a maior parte
da diferença de qualidade entre as técnicas.

### 9. Histograma dos coeficientes da DCT

![Assimetria dos pares 2k/2k+1](resultados/graficos/09_assimetria_dct.png)

Nas posições usadas, a inserção iguala as frequências dos pares de valores (2k, 2k+1): a
assimetria cai de 0,33–0,50 para 0,02–0,06. É exatamente o efeito que o qui-quadrado procura. No
histograma global o efeito se dilui, porque o payload ocupa só as primeiras posições. O histograma
completo está em
[`resultados/reanalise_pos_feedback/histograma_dct.png`](resultados/reanalise_pos_feedback/histograma_dct.png).

---

## Limitações e desvios

- **Falso positivo em PNG.** O qui-quadrado acusa 17,8% das capas PNG limpas no limiar 0,95. O
  problema está ligado às primeiras janelas (as cinco primeiras linhas da imagem) e não se resolve
  com limiar: levar o FP a ≤ 5% exige um limiar colado em 1, que derruba a detecção
  (`resultados/experimento_lim099/fp_estrutural.md`).
- **DESVIO-02.** O piloto atingiu a condição de calibração da D-12 (8 de 30 FP em PNG), mas o
  limiar 0,95 foi mantido na coleta; o 0,99 aparece como análise de sensibilidade.
- **DESVIO-03.** A coleta rodou em Docker sobre WSL2 (Intel Core i5-12450H), e não na VM dedicada
  prevista na D-20. Os tempos absolutos só valem para esse ambiente; a comparação válida é a razão
  entre as técnicas.
- **Textura baixa.** O filtro de capacidade elimina 60% do quintil 1; a categoria "baixa" representa
  a parte mais texturizada desse quintil.
- **Escopo.** Só tons de cinza, uma base (BOSSBase), um detector (qui-quadrado) e inserção
  sequencial; LSB matching, inserção pseudoaleatória e detectores como RS/SPA ficam como
  trabalhos futuros.

---

## Reprodutibilidade

- Uma única seed mestra (2026) gera fluxos independentes para payloads, sorteio, ordem de execução
  e bootstrap (`scripts/sementes.py`).
- `manifest.csv` guarda o SHA-256 de cada imagem; rodar de novo `selecionar_imagens.py` e
  `preparar_capas.py` gera `selecao.csv` e `manifest.csv` idênticos.
- A coleta do experimento está versionada sem alteração em `resultados/experimento/`; rodar
  `python scripts/analise.py` sobre uma cópia dela reproduz as cinco tabelas (diferença relativa
  máxima de 2·10⁻¹¹, só arredondamento entre Linux e Windows). `graficos.py` confere o SHA-256 do
  `resultados.csv` antes de desenhar.
- Cada reanálise grava um `proveniencia_*.json` com o SHA-256 das entradas e do código e o ambiente
  usado. As 540 estego foram regeneradas em memória e conferidas bit a bit contra a coleta
  (detalhes em `resultados/reanalise_pos_feedback/RESUMO.md`).

## Regras da equipe

- Todos os scripts rodam a partir da raiz do repositório: `python scripts/<nome>.py`.
- Todo código vai para o repositório com commit antes de qualquer medição.
- Nenhum número é digitado à mão: tudo sai dos CSVs gerados pelos scripts.
- Qualquer mudança em relação às decisões é registrada em `docs/diario-decisoes.md` antes de ser aplicada.
- As imagens (`dataset/imagens/`, `dataset/capas/`) ficam fora do Git; o `dataset/manifest.csv` traz o SHA-256 de cada uma.

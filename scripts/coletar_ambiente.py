"""Grava o ambiente de execução em ambiente.json. Tarefa T0.4 (Luiz).

Coleta o que a Seção 3.2.3 / D-20 pedem para tornar os tempos comparáveis e a
medição reprodutível: CPU, memória, SO, versão do Python, versões travadas das
bibliotecas, governor/turbo (quando o SO expõe), virtualização e o commit do
repositório. Rode no SERVIDOR de medição (o i7 do CasaOS), com a venv ativa,
logo antes do piloto e do experimento — é o registro da máquina onde os tempos
valem.
Uso: python scripts/coletar_ambiente.py
"""
import sys, os, json, platform, subprocess, datetime, pathlib
RAIZ = pathlib.Path(__file__).parents[1]


def _cmd(args):
    try:
        return subprocess.run(args, cwd=RAIZ, capture_output=True, text=True).stdout.strip() or None
    except Exception:
        return None


def _ler(caminho):
    try:
        return pathlib.Path(caminho).read_text().strip()
    except Exception:
        return None


def versao(pacote):
    try:
        from importlib.metadata import version
        return version(pacote)
    except Exception:
        return None


# --- CPU ---
cpu = {"descricao_platform": platform.processor() or None, "arquitetura": platform.machine()}
modelo = None
cpuinfo = _ler("/proc/cpuinfo")                      # Linux (servidor CasaOS)
if cpuinfo:
    for linha in cpuinfo.splitlines():
        if "model name" in linha:
            modelo = linha.split(":", 1)[1].strip()
            break
if modelo is None and platform.system() == "Windows":
    modelo = _cmd(["wmic", "cpu", "get", "name"])    # fallback; pode vir com o cabecalho "Name"
cpu["modelo"] = modelo

ram_total = None
try:
    import psutil
    cpu["nucleos_fisicos"] = psutil.cpu_count(logical=False)
    cpu["nucleos_logicos"] = psutil.cpu_count(logical=True)
    freq = psutil.cpu_freq()
    if freq:
        cpu["freq_mhz"] = {"atual": freq.current, "min": freq.min, "max": freq.max}
    ram_total = psutil.virtual_memory().total
except Exception:
    cpu["nucleos_logicos"] = os.cpu_count()

# --- governor / turbo (só o Linux expõe estes caminhos) ---
energia = {
    "governor": _ler("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
    "intel_no_turbo": _ler("/sys/devices/system/cpu/intel_pstate/no_turbo"),  # "1" = turbo desligado
}

# --- virtualização / contêiner ---
virt = _cmd(["systemd-detect-virt"])
if pathlib.Path("/.dockerenv").exists():
    virt = f"{virt or 'desconhecido'} (/.dockerenv presente)"

# --- git ---
commit = _cmd(["git", "rev-parse", "HEAD"])
sujo = _cmd(["git", "status", "--porcelain", "src", "scripts"])

ambiente = {
    "gerado_em": datetime.datetime.now().astimezone().isoformat(),
    "hostname": platform.node(),
    "sistema_operacional": {
        "sistema": platform.system(),
        "release": platform.release(),
        "versao": platform.version(),
        "plataforma": platform.platform(),
    },
    "python": platform.python_version(),
    "cpu": cpu,
    "ram_total_bytes": ram_total,
    "ram_total_gb": round(ram_total / 1024 ** 3, 2) if ram_total else None,
    "energia": energia,
    "virtualizacao": virt,
    "bibliotecas": {p: versao(p) for p in
                    ("numpy", "pandas", "scipy", "scikit-image",
                     "statsmodels", "jpeglib", "Pillow", "psutil")},
    "git": {"commit": commit, "arvore_limpa_src_scripts": sujo is None},
}

destino = RAIZ / "ambiente.json"
destino.write_text(json.dumps(ambiente, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"ambiente salvo em {destino.name}")
print(json.dumps(ambiente, indent=2, ensure_ascii=False))

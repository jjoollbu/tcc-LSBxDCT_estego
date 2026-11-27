FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONPATH="/app"

RUN apt-get update && apt-get install -y \
    python3 python3-pip python3-venv \
    ffmpeg libgl1-mesa-glx libglib2.0-0 \
    time git && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Cria o ambiente virtual Python
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Instala as dependências oficiais do seu grupo
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia todo o projeto para dentro da VM
COPY . .

# Abre o terminal do Linux por padrão
CMD ["/bin/bash"]
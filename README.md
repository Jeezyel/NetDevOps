# Infraestrutura de Rede Segmentada com SDN, Docker e IA Local (DMZ-IA)

Este repositório documenta a arquitetura, configuração e os testes realizados na preparação de um ambiente de laboratório voltado para virtualização de redes (SDN), segmentação de zonas com **Open vSwitch**, containerização com **Docker** e implantação de um serviço local de **Inteligência Artificial (Ollama)** isolado em uma **DMZ-IA**.

---

## 📋 Visão Geral da Arquitetura

O projeto foi estruturado para simular uma rede corporativa segmentada, onde serviços sensíveis e pesados — como a inferência de modelos de IA — operam em uma zona isolada (DMZ-IA) com recursos computacionais limitados e controle de tráfego programável via OpenFlow.

### Principais Componentes
* **Sistema Operacional:** Ubuntu Server / Desktop
* **Virtualização de Rede:** Open vSwitch (`br0`) + Docker `macvlan`
* **Controlador SDN:** Ryu (`sdn_controller.py` / `startSDN.sh`) via OpenFlow
* **Containerização:** Docker & Docker Compose (limites de CPU/RAM e isolamento de portas)
* **Serviço de IA Local:** Ollama (`llama3.2` e `lfm2.5-thinking:latest`) + Open WebUI

---

## 🛠️ Etapas de Implementação

### 1. Preparação do Ambiente Base
Após a recuperação e formatação do sistema operacional para garantir um ambiente limpo, foram instalados os pacotes essenciais para o laboratório:
* `git`, `curl`, `jq`
* `docker-ce`, `docker-compose-plugin`
* `openvswitch-switch`
* `openssh-server` (acesso remoto e gerência)

---

### 2. Segmentação de Zonas e Configuração de Rede (`br0` e `macvlan`)
Para isolar as zonas sem depender de hardware físico dedicado, utilizou-se o **Open vSwitch** integrado à rede **Macvlan** do Docker.

* **Adaptação de Interface de Saída:** Inicialmente testou-se o vínculo da bridge com a interface Wi-Fi (`wlp1s0`) via `macvtap` (`wlan0-ovs`). Devido às limitações de modo bridge em interfaces sem fio, a saída foi migrada para a interface cabeada (`enp3s0`).
* **Configuração da Bridge (`br0`):** O IP da interface física foi removido e transferido diretamente para a bridge virtual (`192.168.10.220/24` com gateway `192.168.10.1`).

```bash
# Criação da bridge e vínculo com a interface física
sudo ovs-vsctl add-br br0
sudo ovs-vsctl add-port br0 enp3s0

# Configuração de rede na bridge
sudo ip addr flush dev enp3s0
sudo ip addr add 192.168.10.220/24 dev br0
sudo ip link set dev br0 up
sudo ip route replace default via 192.168.10.1 dev br0

# Criação da rede Docker Macvlan atrelada à bridge OVS
sudo docker network create -d macvlan \
  --subnet=192.168.10.0/24 \
  --gateway=192.168.10.1 \
  -o parent=br0 rede-local-ovs

# comandos da configuração e instalação da IA

curl -fsSL https://ollama.com/install.sh | sh

systemctl status ollama
sudo systemctl edit ollama
sudo systemctl edit ollama.service
sudo nano /etc/systemd/system/ollama.service
sudo rm -rf /etc/systemd/system/ollama.service.d
sudo systemctl daemon-reload
sudo systemctl restart ollama

journalctl -u ollama -e --no-pager
sudo journalctl -u ollama -n 20 --no-pager
ss -tulpn | grep 11434
ss -tlnp | grep ollama
sudo ufw allow 11434/tcp
export OLLAMA_HOST="http://192.168.10.114:11434"

mkdir -p /home/jeezyelserver/Ollama
sudo chown -R ollama:ollama /home/jeezyelserver/Ollama
sudo chmod -R 777 /home/jeezyelserver/Ollama
sudo chmod o+rx /home/jeezyelserver

ollama list
ollama pull lfm2.5-thinking:latest

ollama run llama3.2
ollama run lfm2.5-thinking:latest

curl http://localhost:11434/api/generate -d '{
  "model": "lfm2.5-thinking:latest",
  "prompt": "Why is the sky blue?",
  "stream": true
}' | jq -r '.response'

curl http://localhost:11434/api/generate -d '{
  "model": "lfm2.5-thinking:latest",
  "prompt": "Why is the sky blue?",
  "stream": false
}' | jq -r '.response'
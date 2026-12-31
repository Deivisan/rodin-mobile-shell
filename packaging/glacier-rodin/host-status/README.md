# Glacier-Rodin: indicadores nativos, somente leitura

O Glacier padrão pressupõe os provedores do Nemo: MCE, ConnMan, ofono etc. No Arch do Rodin, obter um número/ícone desses modelos sem o provedor correto não prova bateria ou conectividade. O novo perfil usa o [contrato host-readonly congelado em 4d75332](https://github.com/Deivisan/rodin-mobile-shell/blob/4d7533226026ce39920d0e8d9b225347a771b4ba/docs/adaptacao-hardware-rodin.md). Não inventa um novo serviço de hardware nem usa Android como proxy.

- **Bateria:** valor inteiro de 0–100% de `power.battery_level` vindo de `power_supply:bms/capacity`. 0% é leitura válida; ausência/range inválido oculta o indicador. Não presume carga USB, potência, autonomia ou medição de corrente.
- **Wi-Fi:** texto “Wi-Fi” apenas com `wifi.link` verdadeiro e observado via `nl80211:iw/wlan0/link`. Significa **associação**, não internet, alcance, intensidade, SSID nem lista de APs. Não inicia scan ou conexão. Não transforma desconhecido em “desconectado”.
- No perfil Arch os demais indicadores (modem, Bluetooth, NFC, localização, USB etc.) continuam ocultos enquanto não estiverem integrados ao contrato. O relógio e os status notifiers de aplicações continuam normais; o recorte do painel permanece o do primeiro patch. A versão Nemo fora desse perfil conserva seus indicadores originais. Não altera câmera, bloqueio, atalhos ou shade/quick settings; esses componentes têm seus próprios backends e precisam ser auditados separadamente.

O receptor C++ chama o script canônico pela localização instalada pelo [staging](https://github.com/Deivisan/rodin-mobile-shell/blob/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin/stage.sh):

```
/usr/bin/python3 -E -s -B /usr/share/rodin-host-capabilities/export.py --wifi-link
```

Sem shell, argumentos de QML ou carregamento da configuração Python do usuário. Atualiza a cada 5 s via QProcess assíncrono; falha/timeout de 2,5 s limpa o resultado; resposta acima de 128 KiB é rejeitada. Aceita apenas snapshot host-readonly da coorte 015870cf3f8a4237, observações de origem/unidade/tipo corretos, boot epoch atual e validade de até 15 s em CLOCK_BOOTTIME (inclui suspensão). O temporizador invalida as leituras na primeira verificação após expirar. Não há ações/requisições de escrita. Se o código canônico ainda não estiver instalado ou a identidade mudou, os dois indicadores ficam vazios.

A identificação da **UI** é separada da validação do dado: DT explícito xiaomi,rodin ou marcador de persistência Rodin ativa o perfil Arch. Em bancada isolada, `GLACIER_RODIN_HOST_STATUS=1` seleciona o perfil; `=0` conserva Nemo. Mesmo em modo explícito, é o exportador que verifica o host/coorte. O marcador por si só **não** habilita nenhuma leitura. Para uma coorte nova, auditar e atualizar em conjunto os pinos do exportador e consumidor.

## Testes em bancada e integração

Aplicar `glacier-2.1-rodin-host-status.patch` em Glacier Home 2.1 commit `d155aeaefae6724adc5818a5560adfaf3af5b6fe`, seguido de `../glacier-2.1-rodin-panel.patch`. A receita ARM64 inclui ambos, mas não instala o exportador nem um serviço no aparelho. Na árvore patched:

```sh
P="$PWD/packaging/glacier-rodin/host-status"
G=/caminho/glacier-home-patched
C=/caminho/contrato-4d75332/hardware/rodin
"$P/qa/run.sh" "$G" "$C"    # Qt6Core, C++17, moc, pkg-config, Python
python "$P/qa/test-statusbar.py" "$G" -v   # Qt6 Quick via PySide6 Essentials
```

- **7/7** grupos nativos x86_64 Qt 6.8.2: processo filho real do receptor compilado lê a saída do produtor canônico via fixture (0% e 100%, fonte ausente, coorte, origem, tipo, epoch, validade, JSON, tamanho, tempo limite e códigos de saída). Um registro positivo que expira volta ao estado desconhecido.
- **1/1** teste da Statusbar.qml verdadeira + patch de recorte no Qt 6.12.1, offscreen/software, com contexto controlado: ausência não desenha indicadores; 0% e 100% aparecem, 101% não; associação aparece só quando confirmada; os objetos Nemo são criados apenas fora do perfil Arch.
- Aplicação limpa dos quatro patches (host-status, painel, cartões #68 e primeiro launcher #79) no mesmo upstream: **PASS**. Novo binário ARM64/DSI não produzido/testado por este PR.

Próximo teste: instalar apenas a camada de exportação canônica e variante Glacier em sessão de userspace privada após aceite de integração; comparar BMS e associação emitidos com a UI no POCO e desligar o serviço/retirar camada para testar estado desconhecido. Não ativar os comandos da shade até cada serviço ter sua interface específica e uma prova real.

# Plasma Mobile 6.8.4 — etapa nativa no Rodin (.166)

**Estado: KWin nativo iniciou socket Wayland; sessão visual ainda BLOQUEADA por pico térmico.** Não é QEMU, APK, desktop remoto de outro PC ou prova de GPU. O compositor de uso diário Umbriel continua intacto.

## Evidência

| Verificação | Resultado |
|---|---|
| Identidade ARM64 do dispositivo, kernel 6.6.166 | PASS |
| Recepção do EROFS LZ4, 381.071.360 bytes | PASS |
| Mount de loop RO privado e união RO de bibliotecas | PASS |
| 4 SHA-256 de executáveis nativos | PASS (2 tentativas) |
| KWin virtual com socket Wayland privativo | PASS (log de inicialização, não um frame) |
| Primeiro frame/launcher/settings/gestos/teclado no Rodin | NOT_TESTED: parada térmica |
| Tela física DSI, KWin standalone, GPU Mali G720/GBM | NOT_TESTED/BLOCKED |
| Capturas realmente nativas | **0**, sem usar frames da bancada PC como substitutos |

O artefato da shell é o CI Mobile 6.8.4 de 31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0. Dependências foram preparadas e validadas offline sob a chave de pacotes ALARM. A comparação com os 643 pacotes realmente presentes no Rodin identificou 570 pacotes de fechamento declarativo, 354 versões exatas reutilizáveis e 216 no nível superior privativo. Não se instalou pacote global nem substituiu Mesa-kbase/driver do aparelho. O overlay software não expõe /dev/dri, /dev/mali0, /dev/kvm ou /dev/input; o único dispositivo de gráfica permitido nesta prova era /dev/udmabuf sob grupo restrito ao processo.

## Método de baixo custo de staging

- A imagem EROFS foi construída no PC com LZ4 (cluster 4096, sem xattrs), superbloco e fsck.erofs validados no PC, SHA256 em [recibo](../visual-qa/plasma-native-20261231/runtime-erofs-lz4.sha256). O kernel em uso tem EROFS + ZIP + LZ4_DECOMPRESS. O mount é só do novo arquivo regular, não de partição.
- Transferência SSH autenticada limitada a 4 MiB/s; receptor no CPU0 little, prioridade baixa. Não se descompactaram dezenas de milhares de arquivos nem recalculou o hash do arquivo inteiro no dispositivo. Quatro hashes críticos foram verificados após mount RO ([hashes](../visual-qa/plasma-native-20261231/critical-runtime.sha256)).
- Mount namespace privado; bind RO de esqueleto e união `lowerdir=<upper-de-pacotes>:/usr` somente leitura. DBus, HOME, Wayland socket, runtime e /dev separados. KWin Wayland usando `--virtual --socket rodin-plasma-native --width 610 --height 1356 --output-count 1 --no-lockscreen --no-global-shortcuts --inputmethod /usr/bin/plasma-keyboard`, sem XWayland. Renderização solicitada software/LP_NUM_THREADS=1; o aviso de Mesa-EGL torna a identificação efetiva do rasterizador **não comprovada**, não se alegou aceleração.
- Primeira tentativa: erro de nome do ponto de bind (`/lab-session-native-image.sh` em root RO que contém `/lab-session-native.sh`); corrigido no launcher sem reconstruir/retransferir. Segunda tentativa: SHA dos quatro executáveis OK, kbuildsycoca6 iniciou, log registrou `NATIVE_WAYLAND_SOCKET_READY`. O supervisor independente parou a sessão antes de captura.
- Guard local a cada 2 s, critério operacional conservador herdado da bancada GNOME: dado inválido aborta; SoC ≥ min(55 °C, baseline + 8 °C) ou battery ≥39 °C aborta. Não é prova de proteção térmica OEM.
- Ao transferir/preparar a primeira tentativa, 47 amostras: SoC 43,092–47,668 °C, bateria ≤36,0 °C. Na segunda, SoC 46,898→55,662 °C em 2 s; supervisor encerrou exatamente o runner próprio com rc9, antes de imagem. Não houve ação em DSI, driver, slot, reboot ou sessão principal. Artefato isolado permanece para continuar após liberação térmica.

Evidências: [manifesto do delta](../visual-qa/plasma-native-20261231/runtime-package-plan.json), [leituras de temperatura](../visual-qa/plasma-native-20261231/thermal-samples.csv), [extrato do startup](../visual-qa/plasma-native-20261231/native-startup-evidence.txt).

## Próximo gate

1. Determinar causa do pico e confirmar telemetria independente em repouso; não repetir startup/capturas em loop.
2. Usar mesma imagem pronta, uma operação curta com budget de CPU e monitor local. Observar primeiro shell renderizado antes de testar captura, gestos e configurações. Não compilar no telefone.
3. Separar KWin Wayland virtual nativo, nested fullscreen sob Umbriel (fallback reversível) e KWin DRM standalone. O último ainda não tem seat logind válido (Seat vazio/VT0 observado), nem renderD disponível. Não derrubar Umbriel para adivinhar uma rota.
4. A galeria só recebe capturas distintas, reais, visíveis. Não equivaler ao estado de QEMU já documentado [separadamente](plasma-mobile-virtual-20261231.md).

## Atualização: primeiro frame nativo confirmado

**PASS em 31/12/2026 01:51 UTC.** Após autorização explícita da nova janela operacional de teste do usuário (teto SoC 90 °C, sem alteração de proteção do kernel, bateria 39 °C/dado inválido/parada em subida abrupta sustentada), o primeiro lote amplo encerrou sem PNG: runuser/PAM deslocava processos para escopos logind fora do cgroup, portanto a medição de 12,1 MiB do invólucro não representava Plasma.

A hipótese corrigida usou `setpriv --reuid=1001 --regid=990 --clear-groups` para manter o processo no cgroup exclusivo, `AllowedCPUs=0`, `CPUQuota=50%`, `LP_NUM_THREADS=1`, resolução proporcional 450×1000 e captura D-Bus **dentro do namespace privado**. A sessão aplicou BreezeDark e wallpaper Arch; ScreenShot2 retornou tela Virtual-0, QImage format16, 450×1000/stride1800. PNG inspecionado visualmente (barra/status/navegação reais; launcher ainda não aberto). Não é o painel físico DSI, nem teste de touch/GPU hardware.

- Unidade: sucesso e encerrada; ActiveState inactive, MainPID0. Runtime 15,511 s, CPU acumulada 4,610 s, memória máxima do cgroup 427,6 MiB, swap 0. Este número é conta de cgroup do teste e cache associado, não PSS exclusivo nem RAM de uma sessão diária.
- Máximo SoC 60,343 °C, bateria ≤36,2 °C. Sem parada térmica nesta execução. [Amostras](../visual-qa/plasma-native-20261231/gallery-b-thermal.csv).
- A imagem é produzida pelo Rodin real aarch64 kernel .166. O arquivo EROFS de estágio permanece; mount namespace encerrado; Umbriel, drivers, partições intactos.

![Plasma Mobile Home nativo em monitor virtual no Rodin](../visual-qa/plasma-native-20261231/01-home.png)

[PNG](../visual-qa/plasma-native-20261231/01-home.png) · [SHA256](../visual-qa/plasma-native-20261231/screenshots.sha256) · [metadados ScreenShot2](../visual-qa/plasma-native-20261231/01-home.json). Contagem agora: **1 captura nativa**; apps, tiling, gestos, KCMs e DSI continuam pendentes.

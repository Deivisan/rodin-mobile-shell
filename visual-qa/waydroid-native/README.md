# Waydroid no Rodin · gates nativos do primeiro contêiner

**Arco desta branch: executar Android dentro do Arch nativo (.166), não o Arch chroot do Android.** Sem QEMU, instalação de pacotes globais, driver novo, flash, painel físico ou ponte de rede.

| Resultado no POCO X7 Pro | Evidência | Não prova |
|---|---|---|
| **PASS**: .166 ARM64 real, configuração idêntica ao checkpoint PSCI v2 | [Inventário físico](receipt-inventory.txt): SHA de IKCONFIG, cgroup v2, controladores, namespaces e sistemas de arquivos. Sem Waydroid/LXC global e sem nós Binder preexistentes. | A configuração, sozinha, não inicializa Android. |
| **PASS**: três contextos Binder privados, cada um no protocolo 8; memfd escreve, sela e mapeia | [Recibo físico](receipt-uapi.txt), [teste](uapi-private.py). Binderfs isolado foi desmontado. Mount, IPC e rede distintos, sem interface externa ativa nem rota padrão. | Não prova RPC do gestor de serviços Android. Não é o [teste antigo em QEMU](https://github.com/Deivisan/rodin-mobile-shell/blob/c3ca609b9816818ec96874aa468cdda96d0e5bde/visual-qa/waydroid/receipt-guest-uapi.txt). |
| **PASS**: LXC 7.0.0 ARM64 criou um namespace PID e executou init como PID 1, sem GPU/input | [Recibo](receipt-lxc.txt), [configuração](lxc-native-smoke.sh), [PID 1 mínimo](mini-init.c). liblxc e binário privados; unidade temporária com cgroup delegado. Processo terminou e raiz temporária descartada. | Esse init é o nosso canário estático, **não** o init Android. |
| **NOT_TESTED até este checkpoint**: Android pronto, launcher/aplicativos e aceleração GPU | Requer init Android e servicemanager reais, property service com `sys.boot_completed=1`; posteriormente captura e interação em saída virtual nativa. | Não existem FPS, imagem de jogo nem prova de SurfaceFlinger nesta rodada. |

Apenas leituras da telemetria; verificações de ensaio falham com sensores inválidos ou acima dos tetos operacionais, sem editar limites do kernel. A rede privada recebeu somente loopback e os túneis padrão **DOWN** criados pelo kernel Android; não houve Ponte, NAT nem firewall global.

### Pinos e preparação

| Entrada | SHA-256 |
|---|---|
| [Android 13 Vanilla ARM64 · ZIP system](https://ota.waydro.id/system/lineage/waydroid_arm64/VANILLA.json), 912267974 B | `5fb8179ed4455f45919c5a2bfbfdd1591619295994ad321217f03bb1dcfc53a7` |
| system.img original (1.994.985.472 bytes, ext4) | `ba4da2882999bc09a63eab5f2b02a77cdce13df0b72b98fea58a4d7ccb125f4d` |
| [Android 13 MAINLINE ARM64 · ZIP vendor](https://ota.waydro.id/vendor/waydroid_arm64/MAINLINE.json), 147676229 B | `89d5fb9a5c977adcc9fc7755483d3762c397b9c8579524f9d1df052b51c83fb3` |
| vendor.img original (421.629.952 bytes, ext4) | `6dbf79ef655804c3f5d6eebbcac13108fe3bb8c2448bae4c04528a63920ff533` |
| [Arch Linux ARM LXC](https://archlinuxarm.org/packages/aarch64/lxc) `1:7.0.0-3`, pacote assinado pelo builder no chaveiro ALARM | `f21a847015ac8eb5a1908426cf322aec843125772517140c7fa2df752e015db8` |

Os dois ZIPs foram verificados contra os IDs SHA-256 oficiais antes de extração no PC. A assinatura do LXC foi validada pelo fingerprint do builder na lista de confiança `archlinuxarm-trusted`; nada de `SigLevel=Never`. EROFS privado somente leitura conserva as imagens originais. Mesma [bancada APK/replay](https://github.com/Deivisan/rodin-mobile-shell/tree/e547b2b97cb07d1b90a04066577e40c2f969b0b0/visual-qa/waydroid-stk) será usada somente após prova de boot.

**Isolamento:** não usar o serviço Waydroid padrão sobre o Arch durante os ensaios dos drivers: o [gerador oficial de LXC](https://github.com/waydroid/waydroid/blob/c75abd082a028ab58d0cba1d450ebe919dde8dc0/tools/helpers/lxc.py) encaminha debugfs, /dev/input, DRM e outros dispositivos quando presentes. A próxima etapa usa imagens privadas somente leitura, UID mapeado, Binder dedicado, sem dispositivos gráficos/input reais, sem porta ADB, sem clock global nem HAL do Android B. Não reivindicar aceleração Mali por usar SwiftShader.

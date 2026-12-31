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

### Resultado do piloto com o Android oficial (atualização)

**O Android chegou ao primeiro estágio, mas não terminou o boot.** O kernel executou o `/init` do **system.img oficial** no Rodin como PID 1 de LXC. A raiz Android e vendor foram montadas somente leitura, com mapeamento de UID/GID (root do Android **não** é root do Arch); nenhuma partição do telefone foi montada para o Android. O [recibo do piloto](receipt-android-init.txt) substitui o “não testado” do primeiro checkpoint apenas quanto à entrada no init. Não houve `sys.boot_completed=1`, servicemanager, saída visual ou FPS.

O [primeiro estágio do Waydroid para Android 13](https://github.com/waydroid/android_vendor_waydroid/blob/4dced17d9528ba07f6a6eab11b78a8ed38a36067/waydroid-patches/base-patches-33/system/core/0001-waydroid-init-start-inside-LXC-container-without-SEL.patch) pressupõe que certos nós serão **criados pelo próprio init**. No perfil com UID mapeado, criar `kmsg`, `kmsg_debug`, `random` e `urandom` retornou `EPERM`, mesmo com permissão de criação específica na lista de dispositivos. Se esses nós forem entregues prontos, a versão original também trata `EEXIST` como erro. O arquivo **privado** de bootconfig, montado somente leitura na última prova, ainda recusou o chmod; a cmdline privada deixou de falhar. O log do próprio init confirmou o aborto do primeiro estágio. **Não é, nesta etapa, problema da Mali nem motivo para recompilar o kernel.**

**Próximo delta, sem afrouxar o host:** adaptar o *userspace* do primeiro estágio para aceitar (após verificar tipo e dispositivo) nós randômicos pré-fornecidos e usar um log exclusivo do guest em vez de `/dev/kmsg` global; dar ao init somente suas cópias alteráveis de cmdline/bootconfig. Testar os casos positivos e de nó errado. Não conceder `CAP_SYSLOG`, clock, reboot, host root, dispositivos gráficos ou acesso ao kernel log do Arch. Não trocar simplesmente o comando pelo segundo estágio e contar isso como boot.

**Reuso:** [preparo da cápsula no PC](prepare-capsule.sh), [piloto isolado no telefone](android-native-stage.py). O arquivo verificado no telefone tem **1.339.002.880 bytes**, SHA `8f91121ed542e297569bd868cb75c46df6372486295260b900cb18c0dd213d10`; ele pode ser reutilizado sem baixar ou extrair nada no Rodin. Executar o piloto somente em unidade transitória com mount/rede/IPC/tmp privados, cgroup delegado, CPU/memória/tempo limitados, proteção dos módulos, logs, relógio e tunables do kernel e sob o lock vigente. A remontagem ocorre apenas dentro dela. A passagem opcional `trace-own-init` restringe a coleta à árvore do LXC criado para este teste. Uma amostra inicial e as subsequentes aplicam os tetos de ensaio; isso não valida proteção térmica OEM nem desempenho sustentado. A unidade foi removida; não restou mount, loop do teste, LXC ou Binder no host.

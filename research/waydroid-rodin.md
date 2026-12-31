# Waydroid no Rodin nativo · pré-voo e plano de validação

**Conclusão:** o kernel .166 do checkpoint PSCI v2 já inclui os recursos centrais
para Waydroid. Não há evidência de que seja preciso recompilá-lo para Binder,
memfd, namespaces ou cgroups. **Ainda não houve boot do Android em LXC no
Rodin**. O primeiro alvo é Waydroid Vanilla ARM64 em software dentro de uma VM
isolada; aceleração Mali e apps são provas separadas.

Waydroid é Android dentro do Arch, usando o kernel Linux que já está ativo.
Não é o [ArchLinux 0.1 no Android](https://github.com/Deivisan/android-temp/releases/tag/v0.1),
que faz o caminho inverso, e não exige nem inspeciona o Android instalado em
B. Também não depende do Android AppSupport proprietário do Sailfish.

## O que ficou comprovado

| Camada | Resultado | Evidência e limite |
|---|---|---|
| Identidade do .166 | **PASS offline** | Boot Image de PSCI v2, tag `015870cf3f8a4237`: SHA-256 `83f8257477ab0d461351a76eb8b165d3edc051cc3121c51fc876f01acc120d84`. Kernel descomprimido `50908755e97aa00d5d52856c466feff27434f472454e425918ffd2ea4703c87a`. IKCONFIG extraído do kernel e config canônica do build deram o mesmo SHA `722d5675421de350b16d76947d564610ba8ce9ffab4d98257cafc47b80456ef4`. [Recibo de origem](https://github.com/Deivisan/arch-linux-rodin/blob/main/docs/swarm/kernel-release-psci-v2-20261229.md). |
| Binder e memória | **CONFIG_OK .166** | Binder C e binderfs embutidos, `binder,hwbinder,vndbinder`, ashmem e memfd embutidos. Config não comprova nós criados no boot, permissões, contexto Binder nem Android servicemanager. |
| Base LXC | **CONFIG_OK .166** | Namespaces, cgroups/BPF, seccomp/filter, loop, ext4, overlayfs, veth, bridge e NAT presentes; `NF_TABLES=m`, iptables/NAT também configurados. Cgroup v2 e delegação, network backend, integração SELinux e módulos instalados/autoload seguem por medir. |
| Binder/memfd em execução | **PASS VM ARM64** | Kernel `virt` de bancada **diferente do .166 físico**, QEMU TCG 11.2.0, 1 vCPU/512 MiB, sem disco/rede/DRI. Montou binderfs, alocou três nós de teste e consultou protocolo Binder 8 nos três. `memfd_create` com gravação, selos e mapeamento compartilhado PASS. [Recibo sanitizado](../visual-qa/waydroid/receipt-guest-uapi.txt); não houve RPC Android ou LXC. |
| Pacotes ALARM | **Disponíveis upstream** | [waydroid 1.6.3-1](https://archlinuxarm.org/packages/any/waydroid), [lxc aarch64](https://archlinuxarm.org/packages/aarch64/lxc), [python-gbinder aarch64](https://archlinuxarm.org/packages/aarch64/python-gbinder). A resolução de dependências, assinatura e instalação no rootfs de teste ainda não foram executadas. |
| Android, janelas, GPU, toque | **NOT_TESTED** | Sem container Android inicializado, sem capturas artificiais ou inferência de compatibilidade por prints do GNOME/Plasma. Nenhum arquivo, serviço, driver ou partição do aparelho foi alterado nesta frente. |

[Recibo de Kconfig](../visual-qa/waydroid/receipt-psci-v2.json). O pré-voo não
faz escrita, não abre dispositivos, não usa rede, não chama systemctl e não
executa comandos administrativos. `CONFIG_OK` indica somente configuração;
receita sem SHA esperado aparece como `UNPINNED`. Um módulo configurado
como `m` ainda precisa estar no kit e ter ABI válido. Modo `--running`
inventaria apenas o host no qual roda; executar no PC não mede o Rodin.

## Imagens e gráficos: primeiro software, depois Mali

Em 30/12/2026 os manifests oficiais [Vanilla ARM64](https://ota.waydro.id/system/lineage/waydroid_arm64/VANILLA.json)
e [vendor MAINLINE ARM64](https://ota.waydro.id/vendor/waydroid_arm64/MAINLINE.json)
ofereciam LineageOS 20 (Android 13), não Android 17. Metadados registrados,
sem baixar nem instalar as imagens:

| Artefato | Tamanho ZIP | ID SHA-256 do manifesto |
|---|---:|---|
| `lineage-20.0-20260927-VANILLA-waydroid_arm64-system.zip` | 912.267.974 B | `5fb8179ed4455f45919c5a2bfbfdd1591619295994ad321217f03bb1dcfc53a7` |
| `lineage-20.0-20261022-MAINLINE-waydroid_arm64-vendor.zip` | 147.676.229 B | `89d5fb9a5c977adcc9fc7755483d3762c397b9c8579524f9d1df052b51c83fb3` |

**Não confundir ~1,06 GB de download com espaço instalado.** Medir imagens
descompactadas, overlay, dados Android e cache de APKs antes de dimensionar
a edição Full. Preferir distribuição opcional, não embutir GAPPS/conta ou
duplicar rootfs para cada compositor.

O [seletor DRM do Waydroid](https://github.com/waydroid/waydroid/blob/c75abd082a028ab58d0cba1d450ebe919dde8dc0/tools/helpers/gpu.py)
enumera `/dev/dri/renderD*` automaticamente, ou usa configuração DRM
explícita. No Rodin documentado, DSI/VKMS têm cards DRM, mas a GPU é
`/dev/mali0` (Kbase) e não há render node DRM. O PanVK/Panfrost do Arch
comprovado no [checkpoint](https://github.com/Deivisan/arch-linux-rodin/blob/main/docs/swarm/kernel-release-psci-v2-20261229.md)
é userspace Linux/glibc; disponibilizar o nó Mali, apontar o seletor para
`/dev/mali0` ou reaproveitar o ICD do Arch não cria um driver Android Bionic.

O [fallback oficial](https://docs.waydro.id/faq/get-waydroid-to-work-through-a-vm)
é `ro.hardware.gralloc=default` e `ro.hardware.egl=swiftshader`. A lógica
[MAINLINE](https://github.com/waydroid/waydroid/blob/c75abd082a028ab58d0cba1d450ebe919dde8dc0/tools/helpers/lxc.py)
também escolhe essa rota sem DRM/HAL elegível. Isso testa pixels, entrada e
janelas, não comprova GLES/Vulkan em hardware ou decodificação. Para Mali
acelerada, requer prova em outra etapa de driver Android compatível,
gralloc/GBM, DMA-BUF/modifiers/sync, compositor e Vulkan/GL funcionais.
**Não habilitar heat/stress nem trocar Mesa global para fazer o primeiro teste.**

## Matriz de aceite, em ordem

1. **Bancada ARM64:** usar VM de sistema, não apenas `qemu-user + bwrap`
   (esses compartilham o kernel do PC). Kernel de VM já aprovado no smoke de
   UAPI. Criar rootfs descartável com LXC, imagem Vanilla verificada, rede
   isolada da máquina real, D-Bus e Wayland próprios; iniciar primeiro com
   software. Não iniciar o serviço no DeiviHome: o [script de rede
   upstream](https://github.com/waydroid/waydroid/blob/c75abd082a028ab58d0cba1d450ebe919dde8dc0/data/scripts/waydroid-net.sh)
   gerencia bridge, encaminhamento e nftables/iptables do namespace de execução.
2. **Android pronto:** verificar `sys.boot_completed=1`, user 0 e
   servicemanager/serviços Binder; loop/overlay ext4, DHCP/DNS no ambiente
   isolado e ausência de erros de montagem, seccomp ou D-Bus. Registrar
   stop/cleanup e ausência de listeners, mounts e regras residuais.
3. **Prova visual:** janela Android primeiro em compositor virtual dedicado
   (por exemplo, `rodin-waydroid-lab`), sem DSI. Capturar launcher e app
   offline de referência em full-screen/multiwindow; medir clique/toque,
   teclado, resize, rotação, retorno à home, foco e impacto no idle.
   Estado por compositor: Umbriel, Plasma Mobile/KWin, GNOME Mobile/Mutter
   **NOT_TESTED**; [multiwindow suportado upstream](https://docs.waydro.id/usage/waydroid-prop-options)
   não garante paridade entre eles. Não lançar três containers no mesmo
   `/var/lib/waydroid` ou compartilhar socket de entrada.
4. **Rodin físico:** janela exclusiva depois dos workers de driver. Começar
   com inventário passivo e comparar tag, hash de config, binderfs, nodes,
   `lxc-checkconfig`, D-Bus/Wayland e baseline de temperatura. Só então
   piloto reversível de software com critérios térmicos e duração definidos
   pelo operador. Não iniciar montagem, serviço, ponte, módulo ou escrita
   enquanto os testes físicos estiverem em andamento. Nenhuma alteração
   em Android B, boot, partições ou Mesa é necessária para o próximo pré-voo.
5. **Apps:** testar primeiro APK/ABI ARM64 e app simples sem conta. `CONFIG_COMPAT`
   não assegura userspace 32-bit. Google Play, DRM/Widevine, Play Integrity,
   apps bancários, push em standby, câmera e microfone são gates distintos,
   não promessas; não contornar requisitos dos apps.

## Reproduzir a bancada não privilegiada

A verificação de Kconfig recebe como entrada a configuração já extraída,
sem copiar o boot cru. Para VM, use Image `virt` ARM64 e BusyBox ARM64
estático de origem confiável. O script não usa nenhuma partição,
interface de rede ou GPU do hospedeiro. Compila somente o teste C pequeno.

```sh
cd visual-qa/waydroid
python -B -m unittest -v
python -B preflight.py --config "$CONFIG" \
  --expect-config-sha256 722d5675421de350b16d76947d564610ba8ce9ffab4d98257cafc47b80456ef4
./run-guest-smoke.sh "$VIRT_IMAGE" "$STATIC_AARCH64_BUSYBOX"
```

Seis testes estáticos/CLI passaram (incluindo SHA inválido, config incompleta,
nó de dispositivo falso e distinção de Binder Rust). O smoke do guest produz
somente marcador de UAPI, não um selo de Waydroid funcional.

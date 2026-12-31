# Sxmo-Rodin — sessão Sway de bancada para POCO X7 Pro

Port de perfil para Arch Linux ARM. A sessão normal do Sxmo usa Sway, o daemon de gestos usa **lisgd**, e a OSK Wayland é **wvkbd**. Nossos ajustes só valem quando se escolhe **Sxmo-Rodin**; não tomam o lugar da sessão existente. Não se instala imagem do Nura/Alpine no Arch.

## O que muda

- **Tela:** encontra uma única saída Sway DSI ativa no modo nativo de 1220×2712. Escala inicial 3 (aprox. 407×904 lógicos; prevalece o rect do compositor). O teclado não ganha um segundo fator GTK/Qt. Uma barra Sxmo de 44 px lógicos embaixo (em 180°, em cima) deixa o centro superior livre do recorte. Texto claro sobre azul-ardósia; relógio, notificações e estado continuam com o serviço upstream.
- **Toque:** no upstream, o monitor que recebe a escala e o monitor que recebe o toque podem divergir: o segundo segue o foco e inclui todo tablet. No Rodin, nem saída virtual focada, nem monitor externo recebem o Goodix do celular. A regra usa o identificador real de um único Goodix tipo touch; se houver zero ou dois, não altera saída/entrada alguma. O lisgd recebe o nó legível que o udev identificou como touchscreen Goodix, não um event0 fixo.
- **Gestos de fábrica:** borda esquerda/direita navega entre áreas; deslizar para cima **a partir da borda inferior** abre o teclado; puxar para baixo a partir do topo abre o menu contextual. Não se inventa um segundo reconhecedor nem se promete que o gesto cru foi percebido no POCO. Sxmo não é uma réplica do launcher Android.
- **Sessão:** O DT explícito xiaomi,rodin é aceito; DT genérico MT6899 só entra mediante `native_identity` e `boot_epoch` do exportador compartilhado 4d75332, com root, kernel, tag e coorte correspondentes. Sem produtor central no rootfs, o genérico é bloqueado. SoC por si só nunca basta. O primeiro ensaio usa dirs XDG separados, sem idle/suspend automático do Sxmo. Não condiciona a segurança do host a essa opção de software: é o perfil de bancada, não um veto a suspensão externa. Não pressuponha modem, brilho, áudio, vibração ou botões de outro telefone. Não altera greetd, Mesa, kernel, slot, grupos ou udev.

## Fontes e empacotamento

[Upstream sxmo-utils, árvore pinada](https://git.sr.ht/~mil/sxmo-utils/tree/910d05d995d4eba7049a00f99d4bdcf92cdf0da0); [manual de perfis e gestos](https://sxmo.org/docs/user/sxmo.7.html); [componentes/licenças](https://sxmo.org/source/). O trecho extraído de `scripts/core/sxmo_swayinitconf.sh` é verificado por SHA-256 antes do patch. O pacote distribui essa cópia com licença upstream, privada à sessão. Não copia uma API de outro telefone.

O PKGBUILD produz **o perfil**, não um rootfs. A perfil 0.1.0-5 (runtime 0.1.0-3) usa o [runtime irmão compilado para Arch ARM64](../sxmo-rodin-runtime/README.md), com Sxmo, lisgd, wvkbd e superd reais. Sway, bibliotecas de sistema, fontes e menu continuam sendo dependências no rootfs. A disponibilidade dos pacotes e a resolução sem Mesa/LLVM stock no Arch do aparelho ainda não foram provadas. Quem não tiver o runtime não deve instalar com dependências ignoradas. O artefato não inicia processos de sessão em pós-instalação.

Para reproduzir em checkout de bancada:
```sh
git clone https://git.sr.ht/~mil/sxmo-utils
git -C sxmo-utils checkout --detach 910d05d995d4eba7049a00f99d4bdcf92cdf0da0
# Em buildroot Arch ARM com as dependências resolvidas: makepkg -C
# Sobre um staging produzido por package() antes da instalação:
python3 test-profile.py "$pkgdir" "$PWD/sxmo-utils"
# Opcional no Linux que permita socket Unix em XDG_RUNTIME_DIR:
python3 test-headless.py "$pkgdir"
```

**Cobertura disponível:** 7 regressões do hook/configuração: dupla saída com VKMS focado, painel ausente/ambíguo, Goodix ausente/ambíguo, barra ambígua, argumentos do lisgd upstream e quatro despachos feitos pelo inputhandler upstream. As consultas IPC e os destinos dos gestos nesses testes são dublês, não um aparelho. O teste headless separado usa Sway e consulta a posição/altura/cores efetivamente retornadas pela IPC; ele recusa promover HEADLESS a DSI.

**Próxima prova única:** no seat do Arch, com lease e runtime íntegros: confirmar primeiro DT compatible, saída/rect Sway, identidade e acesso ao Goodix pelo udev, e provider kbase; no mesmo login registrar mapeamento do touch, foto DSI e quatro gestos/OSK sem Android, sem captura de entrada global. Se ligar monitor externo, verificar que mudar o foco não envia o toque do celular a ele. Confirmar leitura da barra em retrato/paisagem e abertura dos apps mantidos. Nenhum gesto, scanout físico ou consumo medido nesta entrega.

**Recibo desta rodada (nuvem x86-64):** fontes íntegras, patch aplicado sem fuzz, estágio da receita, `makepkg 7.0.0 --printsrcinfo`, `desktop-file-validate` e 6 testes passaram. Sway 1.10.1 + wlroots 0.18.2 headless inicializaram o renderer Pixman, mas o executor não permitiu abrir o socket Unix (`EPERM`); a confirmação visual/IPC não foi obtida aqui. Recibo histórico do primeiro perfil, antes do runtime local: sem instalação ou sessão física. A revisão atual já tem pacote runtime ALARM arm64, sem alterar esse limite de teste. O APK arm64 do Nura é referência de arquitetura, **não** binário para copiar para o Arch.

Perfil -5: requer nominalmente rodin-host-capabilities>=0.1.0, pacote único do contrato central 4d75332; binários, comportamento e runtime -3 intactos. -4 substituído.

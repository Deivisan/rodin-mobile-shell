# Bancada nativa móvel: Phosh no Rodin (.166)

Usa Phoc **headless** com uma única saída virtual própria; não assume o painel,
não captura a tela do Umbriel, não carrega módulos e não instala Mesa no host.
Um resultado headless no telefone prova execução ARM64 nativa no MT6899, mas não
valida aceleração Mali, DSI, touch Goodix, áudio, telefonia ou consumo.

## Materiais pinados

- [CI Phosh Stack ARM64 #4](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52778976078), build no commit
  `7ae2bc30018742489e42827f25876ace33a1e0d5`. ZIP SHA-256
  `ed6ad129b9c7797e37a351707bc78439818ea9b485de19b07506af094f760e58`, tar.zst interno
  `cf97f413fea9b28e780404f7ba4729dad040c82f0e988e5cc004cf45aac53cef`.
- Phoc 0.59.0 `caebbe49fc18ae34af73e8517ced4313000ab65c`, Phosh 0.59.0
  `d587ead710b22c3f318df60ac457f44684ae0493`, Stevia 0.59.0
  `810aba74e86109f08f34af6d32632ac4d6eaaeda`, refs marcadas latest no CI, conferidas
  no [upstream](https://gitlab.gnome.org/World/Phosh).
- Pacotes ALARM de [runtime](runtime-packages.txt), verificados com assinatura na
  preparação: Phosh Mobile Settings e Tour 0.59.0, GNOME Settings 51.2.1,
  Nautilus 51.2, Foot 1.29.0, Grim e utilitários Wayland.
- Wallpaper Arch comum das sessões: SHA-256
  `11695aaa06c474f56a7da4023af34a69621ffe6d18f7956c9b6cbae68087cd58`, arte baseada
  no [SVG do projeto Rodin](https://github.com/Deivisan/arch-linux-rodin/blob/main/docs/assets/archlinux.svg)
  (blob `5a80cc4dcb8ffbe68c3ae1b058f88f1efddcf278`).
- O [protocolo de ponteiro](wlr-virtual-pointer.xml) vem de [wlr-protocols](https://github.com/swaywm/wlr-protocols/blob/b010a03648b88d143236de193bddbfea0c08bc84/unstable/wlr-virtual-pointer-unstable-v1.xml),
  com sua licença original. A entrada injetada é somente no socket de QA.

## Reconstituição da pasta de execução

No PC, preparar um rootfs descartável ALARM com as versões do manifesto. Usar
assinaturas do pacman; não atualizar o telefone para fazer o teste. Este rootfs é
somente fonte de arquivos, nunca um diretório pessoal ou uma imagem privada de
Android/Arch. A partir dele, rodar
`python3 materialize-root.py ROOTFS runtime-root runtime-packages.txt` e
expandir o tar.zst do CI **em runtime-root**, sem extrair em `/`. Incluir
arquivos de pacotes extras (Phosh Mobile Settings/Tour, cellbroadcastd e
libyaml), gerar `gschemas.compiled` integrado e cache de ícones/MIME no próprio
rootfs. O script não copia `/home`, estado de rede, banco de serviços ou
credenciais; o `/etc` básico usa dados sintéticos.

Gerar a ferramenta de toque/ponteiro de bancada com `wayland-scanner
client-header` e `private-code` sobre o XML pinado e compilar `pointer.c` para
AArch64 com os cabeçalhos Wayland e libwayland-client da mesma ABI. Copiar o
resultado como `phosh-pointer`, o wallpaper original como
`arch-rodin-navy.png` e os scripts para `bench/`, ao lado de
`runtime-root/` e `results/`. Guardar o hash do tar privado, sem versionar
binários do ambiente ou logs crus.

## Prova no telefone, não no PC

Com transporte verificado e janela física coordenada, copiar para um diretório
privado do usuário de laboratório do aparelho. Rodar `bench/run.sh` sob sessão
limitada, com `bwrap` e user namespaces ativos; ele recusa x86 e não recebe
`DISPLAY`, socket Wayland real, DBus do sistema real, `/dev/dri`,
`/dev/input` ou `/dev/mali0`. Em um segundo canal usar
`bench/control.sh /phosh-bench/capture-baseline.sh` para a primeira captura.
Ajustar posições somente após inspecionar a captura anterior, sem misturar
arquivos de testes de outros agentes. `HEADLESS-1` utiliza 1080×2400, escala 2.
A sessão encerra pelo timeout ou pelo grupo de processos privado.

Um PNG por caso aprovado: Home com wallpaper, atalhos rápidos, configuração
móvel, arquivos, recentes com dois clientes e teclado no campo de texto. Só
declarar divisão vertical se as duas janelas forem simultaneamente visíveis na
mesma saída real e configuradas pelo próprio compositor. Um clique sintético
no app não valida o gesto físico. Sem evidência positiva, rótulo
**NOT_TESTED** ou **BLOCKED** em vez de simulação.

### Perfil reduzido para não aquecer na extração

O tar completo é opção de bancada, não padrão para o telefone. Após um pico
térmico em outra sessão durante a preparação de conteúdo, pausamos todas as
transferências/testes físicos. Preparei um pacote **não comprimido** de
329.297.920 bytes (SHA-256
`880901911358b948a89b3087804e78eb2d1d7a62b34908791b2843a28b938cb7`) para
eliminar descompressão no MT6899. Reúne Phoc, Phosh, Stevia, Phosh Mobile
Settings, Nautilus e Foot, mas não GNOME Shell, WebKit ou LLVM. O
[materializador mínimo](materialize-visual-min.py) parte do runtime sem
GNOME Control Center e sem os processos de sessão do GNOME, mantendo dados
de configuração e GNOME schemas compatíveis. A montagem percorreu 596
objetos ELF e estruturas de módulos; isso é verificação estática,
**não** um boot ou validação de renderização.

Uma janela futura depende do responsável pelo Rodin confirmar que o aparelho
está estável e reservado. Transmitir tar sem compressão pela conexão já
validada em baixa taxa, extrair como usuário sem privilégios, em laboratório
separado, com limite de tempo e observação térmica. Não usar o painel
físico, nem iniciar mais de um ambiente de prova por vez.

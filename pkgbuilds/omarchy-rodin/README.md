# omarchy-rodin: reconstrução do perfil

Pacote `any` de preparador e configuração, não o runtime ARM64 de Hyprland,
Quickshell ou a área de trabalho stock. Instalá-lo não registra nem inicia uma
sessão. O produtor comum é opcional para o preparador; no shell nativo,
campos sem evidência continuam indisponíveis. O pacote não é dono de nenhum
arquivo em `/usr/share/rodin-host-capabilities`.

## Checkout Git → arquivo de fontes → nova raiz vazia

A revisão -16 empacotava a partir do checkout, mas seu srcpkg continha apenas
PKGBUILD e .SRCINFO. Fora dele, `makepkg` falhava (rc=4). A revisão -17 exige
uma distfile de 25 arquivos do commit completo `eef047526d18df644509294cb4da592cb7b25af6`.
O preparador abaixo usa os objetos Git, não o estado modificado da árvore.
Não empacota um repositório inteiro, wallpaper, modelo ou binário upstream.

Em buildroot Arch que já tenha `base-devel`, Python e patch:

```sh
cd pkgbuilds/omarchy-rodin
./prepare-source.sh ../.. .
makepkg --verifysource
makepkg --source
```

Copie **apenas** `omarchy-rodin-0.1.0-17.src.tar.*` para um diretório vazio
e descompacte com `bsdtar -xf`. No diretório `omarchy-rodin` extraído, rode
`makepkg -C`. A receita lê os arquivos somente de `$srcdir`; não precisa de
checkout, rede, acesso USB, raiz do telefone, fontes do compositor ou modelos.
O srcpkg autossuficiente reconstrói o pacote de perfil, não o compositor.

Para verificar a reprodução sem instalar nada, use
`./test-source-package.sh /caminho/checkout /etc/makepkg.conf`. O teste
isola os arquivos de entrada, HOME, pacotes e caches numa área temporária
e reutiliza o mesmo *caminho lógico* de build para a segunda compilação.
Uma alteração de um byte no tar deve falhar na checagem, antes do pacote.
`SOURCE_DATE_EPOCH`, config e versão do makepkg precisam ser iguais para
comparar o arquivo inteiro: makepkg 7 grava builddir/startdir no .BUILDINFO.
Rodadas que usam caminhos diferentes mantiveram o payload mas **não** deram
o mesmo arquivo ALPM.

## Recibo do ensaio em duas raízes isoladas

- makepkg 7.0.0, epoch 1798704000. Dois builds em raízes independentes, com o
  checkout oculto e `/tmp/rodin-build/{recipe,build}` dentro de ambas, geraram
  o mesmo `omarchy-rodin-0.1.0-17-any.pkg.tar.zst`, 53.799 B, SHA-256
  `59a8efd855f466916d130dc90a5b05ec56826f301c213249cba3d7bf15dc46eb`.
- Srcpkg medido: `omarchy-rodin-0.1.0-17.src.tar.gz`, 52.885 B; SHA-256
  `3b49ae66e9a95c592f981916eca24287d9c42fda4105354edf26e502b83c32d7`.
  A distfile interna tem 235.520 B; hash em SOURCE.sha256. Replay sem cache
  aceitou o original e recusou a cópia adulterada.
- Na comparação com -16, os 27 caminhos incluindo symlink, modos e bytes
  instaláveis são idênticos; só metadata e origem do build mudaram. O preparador
  do -17 extraído aplicou a série completa e o qmlcachegen 6.8.2 compilou
  os 20 arquivos QML registrados. Sem ativação, fallback stock ou prova DSI.

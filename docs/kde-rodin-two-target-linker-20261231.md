# KDE-Rodin: corrigir somente o vínculo de Settings e Colors

Run [52981647505](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52981647505), HEAD `67f01984d62ed5ba4a2b1ca979a17206a2070130`: cinco ELFs AArch64 compilados, ZIP artifact 18336417458 SHA-256 `53d49588606b5171167eb5646c044e646e2be97c904d90e730ac1109bd4a649e`. O gate independente contra o rootfs privado histórico (somente leitura, não enviado ao CI) admitiu Navigation (47 imports, 105 libs, baseline SHA `c09a2fb7cbedab0b8f9b430a8bc1ecc483b9acdd4a881c38e8498535f545e4da`) e Folio (543 imports, 133 libs, baseline SHA `1bf8bc1fdc9167665b7d7c9319d64355efa02e857368e89515398a7978274030`). Esses dois artefatos permanecem intactos.

Settings contém 8 entradas DT_NEEDED extras; Colors contém 17. Nenhuma dependência antiga desapareceu e nenhuma das 25 novas é fornecedora de versão em `readelf -W --version-info`. Isso é consistente com o CI chamar CMake diretamente, sem o `--as-needed` da [configuração oficial de makepkg do ALARM](https://github.com/archlinuxarm/PKGBUILDs/blob/master/core/pacman/makepkg.conf). O [manual oficial do linker GNU](https://sourceware.org/binutils/docs/ld/Options.html) explica a emissão condicional de DT_NEEDED. É uma hipótese testável, não uma licença para reduzir o gate de ABI.

A variante manual `kde-rodin-components-linker` aplica apenas `-Wl,--as-needed` aos tipos EXE/SHARED/MODULE em duas configurações CMake; preserva os dois commits upstream, patches QML, imagem ARM64 e 18 versões ALARM anteriores, registra o comando de link e emite dois tar.zst. Compara o DT_NEEDED de cada ao conjunto histórico fornecido pelo recibo real do proprietário em `packaging/ci/kde-rodin-baseline-needed-{settings,colors}.txt`; divergência marca o job incompleto e preserva os dois artefatos. Não execute a variante de cinco targets novamente. Não alterou KWin, Folio, Navigation, QRC, Mesa ou EROFS.

```sh
gh workflow run build-plasma-mobile.yml --repo Deivisan/rodin-mobile-shell \
  --ref deivsub/kde-rodin-linker-two-20261231 \
  -f mode=pinned -f custom_ref=kde-rodin-components-linker \
  -f build_actiondrawer_qrc=false -f build_kwin_linear_fallback=false
```

About Device continua candidato compilado separado: KInfoCenter não está presente no rootfs histórico; não deve ser substituído/instalado por este overlay. Para admiti-lo, validar o pacote original KInfoCenter e sua árvore/ABI real primeiro. Mesmo que ambos novos DT_NEEDED coincidam, a troca ainda depende do gate original de exports/imports e do carregamento real. Não é um novo provider de runtime. DSI/Tela/toque: NOT_TESTED.

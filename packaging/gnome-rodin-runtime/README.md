# GNOME-Rodin: runtime ARM64 a partir do CI real

Recorte de empacotamento, não recompilação e não instalação: o run GitHub Actions 52980658836 (rodin=true, mode=pinned, recipe 7e611b58c456ddc8ad782f5e65627d6f022a4197) produziu o artefato 18335423541. SHA256 do ZIP: 57653e6773e5668e95e44ed322e4158c33e31915b70ea87fb32fa110dd726c7d. O tar nele tem SHA d13d72546527fbd410d8292a3e45ecaf1c970d075046273372e864de5cb91359. Pinos efetivos: mutter de2880b1d52ed13ab6db3492738be6cb8d3ca683; Shell a5f4520d6237747c8503a5f018e977dc5b6ada44. BUILDINFO registrou recipe vazio; a proveniência é comprovada pelo head do run, SHA do ZIP publicado e arquivos/resource compilados. O build script passa a recusar recipe vazio, sem rerun do build histórico.

O pacote gnome-rodin-runtime 51.2.mobile.27.r129-1 aarch64 contém 20 ELF aarch64 e 542 entradas runtime verificadas byte a byte (incluindo licenças e symlinks), importações dinâmicas iguais a NEEDED.txt e libmutter-51.so.0. O companion gnome-rodin-profile da mesma versão é o pacote existente, com os nove arquivos idênticos aos do CI, separados do runtime. O runtime conflita com gnome-shell/mutter e declara soname/provides sem equivalência de versões stock. Não declara replaces. Os únicos paths comuns aos pacotes stock são os pertencentes a GNOME Shell/Mutter; aqueles de Settings/session/libglvnd e do perfil não colidem. Não embute Mesa ou GLVND. O gnome-control-center modificado (#111) ainda precisa de seu próprio build/pacote, não faz parte do tar.

## Reprodução offline

Obter o ZIP original pelo run acima e extrair os quatro arquivos numa pasta separada. Usar o perfil ALPM original SHA256 4e2c7be55f20598b4253b27aa3903293b82e9a0cb0ae76d211a39ea587c00d44. Preparar diretório donors vazio e usar --fetch-donors uma vez para baixar apenas os archives/licenças oficiais pinados em prepare.py (os hashes são verificados). Com Python 3.12+, zstd, readelf, gresource, makepkg e tools libalpm reais:

    python3 packaging/gnome-rodin-runtime/test-gates.py
    python3 packaging/gnome-rodin-runtime/prepare.py --artifact CI_DIR --zip CI_ZIP --profile PROFILE_PKG --donors donors --out stage --fetch-donors
    cd stage && makepkg --nodeps

--nodeps é usado apenas na máquina de empacotamento, não compila código e não autoriza implantação. A receita gerada exige os providers exatos rodin-libglvnd e mesa-kbase-provider. A receita de provider Mesa representa o /opt/mesa-kbase já existente no telefone; NÃO inclui seus DSOs. Usar os dois providers reais das receitas do repositório e os snapshots ALARM core.db, extra.db e alarm.db (hashes pinados no verificador); não criar placeholders. A validação usa ALPM real em raiz vazia e imprime apenas o plano, sem sync nem instalar:

    python3 packaging/gnome-rodin-runtime/verify.py --receipt stage/receipt.json --runtime RUNTIME_PKG --profile PROFILE_PKG --glvnd GLVND_PKG --mesa MESA_PROVIDER_PKG --donors donors --db ALARM_DB_DIR --out closure

## Recibo desta execução

* runtime payload SHA 8c4549e7673b37c0514cf008be3cc6401d53fb369bcfbb6606f19f7003e524a9; ALPM zstd SHA 53baa9c3208f6fc84c8a2c501e73a9aa8876a0a3d50ece95aa28ed09517a5eaa.
* libalpm real: 477 pacotes, 475686789 bytes comprimidos, sem fallback stock mesa/mesa-amber/libglvnd/llvm-libs/gnome-shell/mutter. SHA do plano a416bb0d83034e98692a2e60c065439238aec3ddebc49f35fe517e48c81fc790. ALPM real não significa sessão real.
* O gate recusa archive sem proveniência, caminhos perigosos, duplicatas, symlinks que escapam, setuid e colisões; testa resources específicos dos patches, imports ELF e ownership; os negativos do gate são testes locais sem sessão.
* Aceite físico DSI, Mutter/EGL com o provider instalado, gestos, OSK, shade, privacy, grid, lock, Wayland e fallback: NOT_TESTED. Uma futura transação no aparelho exige identidade e hashes do Mesa-kbase real, backup e gate de sessão #82 (incluindo #129). Nenhum comando deste recorte instala ou toca o aparelho.

# DeviceInfo ARM64 cross-build · somente diagnóstico

O primeiro provedor indispensável para Lomiri-Rodin foi agora **compilado em ARM64**, não apenas obtido de Debian. A fonte Debian DeviceInfo 0.2.4-3 verificada no #109 foi recompilada com cross GCC 14.2.0 e binutils 2.47.50 da Debian (binários de **host x86_64** autenticados por índices assinados), usando **headers/libc/libgcc/libstdc++/yaml-cpp de ALARM** em sysroot privado. Build CMake Release com exatamente `--parallel 2`. Nenhuma instalação no computador, nenhuma inicialização do binário no telefone, nenhum build Mir/QtMir.

- Nova divisão GCC 16 de ALARM: gcc-libs é metapacote; os providers reais agora são **libgcc / libstdc++ / libatomic**. Acrescentados ao seed e piso ABI, com regressão que rejeita libstdc++ divergente mesmo quando gcc-libs coincide.
- O primeiro linker 2.44 descartava SFrame dos CRT do ALARM. Foi substituído pelo binutils 2.47.50 autenticado. O build final não mostrou tal diagnóstico.
- Isolamento: `-nostdinc` e `-nostdinc++` não deixam a libc target Debian entrar; os headers do compilador C++14 são entradas do compiler, não a libc. O trace de `ld -t` confirmou CRT, libc, libstdc++, libgcc_s e yaml-cpp de **ALARM**. O build não tem RPATH/RUNPATH.
- O primeiro binário mudou entre diretórios diferentes devido ao RPATH temporário do CMake. A receita final fixa SOURCE_DATE_EPOCH, faz prefix-map e desabilita RPATH; repetida em dois diretórios distintos: **ELFs byte-a-byte iguais**.
- Scanner AArch64 da árvore privada passou; o novo auditor percorreu DT_NEEDED e nós de versão da **closure transitiva** toda no sysroot — sem `ldd`, `qemu` ou execução do ELF. [Manifesto exato](elf-evidence.json) e [inputs fixados](toolchain-lock.json). A ABI exigida inclui GLIBC_2.38 e GLIBCXX_3.4.32; conferir o host físico antes de tentar rodar. A prova de versão/SONAME não resolve todas as diferenças semânticas ou de hardware.

O pacote em Library contém o prefixo privado compilado, source correspondente (.dsc, orig.tar.bz2 e debian.tar.xz), a receita, os locks e o recibo. **Não é pacote pacman final**. Não redistribui libc, Mesa, GCC ou outra biblioteca target do sysroot. A fonte GPL-3 e seus avisos estão preservados. Não aplicar automaticamente a /opt do telefone.

## Reproduzir em computador x86_64 com CMake, binutils readelf, pkg-config, Python e dpkg-source

```sh
P="$PWD/packaging/lomiri-rodin/native"
C="$P/cross-deviceinfo"
IN=$(mktemp -d)
S=$(mktemp -d)
W=$(mktemp -d)
python "$C/prepare-cross.py" "$IN"
python "$P/prepare-sources.py" "$S" deviceinfo
"$C/build.sh" "$S/source/deviceinfo" "$IN/sysroot" "$IN/gcc/usr" "$IN/binutils/usr" "$W"
```

O lock de ALARM registra digests do banco oficial HTTPS e dos bytes baixados (não foi verificada assinatura individual desses pacotes neste diagnóstico). O lock Debian registra a cadeia InRelease assinada e SHA dos índices/packages. Caso o mirror não retenha o pacote exato, a preparação deve falhar, não resolver versão posterior. Próximo passo: [providers QtMir](../qt-provider-queue.md), sem declarar o shell pronto.

### Recibo do arquivo preservado

`lomiri-rodin-deviceinfo-arm64-cross.tar.gz` (159.438 bytes): SHA-256 **c2feb6b5a5b722bab1f112984989615e32240ec4b9467e0cecd56a19ffecd2f6**. O manifesto interno registra os ELFs finais `device-info=f602313928a088f48cf5c17622691e6835b6de12f69a7b771b87ad76c377e363` e `libdeviceinfo.so.0.2.0=d47711e47d15698588c8e80fa1bb7ffd6ff8cf8bbc2fd2206c791c67ecb1f221`. Recebido e preservado como artefato offline; **NOT_TESTED no Rodin**.

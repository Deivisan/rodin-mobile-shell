# Dois providers indispensáveis do QtMir · properties/process C++

Fechamos o caminho mais leve da fila sem reconstruir DeviceInfo, Mir, Qt5 ou GPU. Sources verificados do mesmo índice Debian autenticado: **properties-cpp 0.0.4-1** (LGPL-3), **process-cpp 3.1.1-1** (LGPL-3.0, alguns arquivos GPL-3). Versões, hashes e patch Debian do source continuam em [sources-lock](../evidence/sources-lock.json).

- **Properties CPP**: CMake original, com cmake-extras ALARM 1.10-1, sem Doxygen/GTest. Instalou os três headers reais e gerou `properties-cpp.pc` (versão interna 0.0.3). Smoke C++17 nativo: valor, notificações de mudança, não emissão de duplicados, disconnect e sinal — PASS. Não inventamos uma biblioteca dinâmica para um provider header-only.
- **Process CPP**: cross-build em **AArch64** usando a mesma toolchain/sysroot já preparados para DeviceInfo. Estágio privado adicional com Boost 1.93.0 e libs de compressão reais ALARM (zlib, bzip2, xz, zstd), [lock de arquivos](archive-lock.json). CMake -j2 e sem mudança de flags de host; link contra headers properties reais e libboost_iostreams.so.1.93.0. Produziu `libprocess-cpp.so.3.0.0` (SHA256 **14ab710b71bc3de3187f7039e6d4b37b0ebd06ccc8c502877ade2c9b2e751cce**). Recompilação em outra pasta gerou **a mesma biblioteca byte-a-byte**. CMake também gerou `process-cpp.pc` versão 3.0.0 (version interna do source, QtMir usa módulo sem restrição de versão).
- **Consumidor real**: C++ com os dois módulos via pkg-config, Signal + this_process::instance/parent PID, compilou e linkou ELF64 AArch64 contra libprocess-cpp.so.3; o cliente ARM não foi executado. Scanner AArch64 da árvore privada e auditor de closure DT_NEEDED/nós de versão passaram. [Recibo ELF](elf-evidence.json).
- Incluímos as dependências de compressão ao piso ABI do gate; não embutimos Boost, glibc, libstdc++ ou outra biblioteca de sistema no runtime. O prefixo privado contém apenas headers, .pc, biblioteca cross recompilada e binário diagnóstico QA. Nenhuma instalação/pacman no host.

## Reproduzir sem recompilar a base

Use as entradas de compilador/sysroot do [DeviceInfo](../cross-deviceinfo/README.md). Preparar source verificado e diretórios privados, cache pequeno reaproveitável:

```sh
P="$PWD/packaging/lomiri-rodin/native"
W=$(mktemp -d)
S=$(mktemp -d)
CACHE=$(mktemp -d)
python "$P/prepare-sources.py" "$S" properties-cpp process-cpp
"$P/process-providers/build.sh" "$S/source" "$IN/sysroot" "$IN/gcc/usr" "$IN/binutils/usr" "$CACHE" "$W"
```

`$IN` é o staging cross já pronto (não cria nova toolchain). Todos os downloads adicionais conferem SHA256 e tamanho do snapshot oficial ALARM; não foram verificadas assinaturas individuais nesse build diagnóstico. O sysroot original é somente lido/copied; Boost e compress libs entram apenas na cópia privada. A fase properties usa o compilador x86 local para o smoke de headers; Process CPP e seu consumidor usam ARM64.

**Aceite pendente:** executar process-probe-arm64 só em sessão privada com ABI ALARM reconciliada e bibliotecas corretas, no futuro. A lista crítica de QtMir ainda exige QtSensors, GSettings-Qt, Lomiri API28, AppLaunch, URL dispatcher e Click, que não foram falsamente marcados como entregues. Ainda não há build completo Mir/QtMir ou DSI.

Arquivo offline preservado: `lomiri-rodin-process-providers-arm64.tar.gz` (252.240 bytes), SHA-256 **868f430ac55cda31a03247258589fa5c56aa2621bc8cbdfc79b8052543d7b224**; inclui fontes correspondentes, receita, locks, prova, headers e biblioteca ARM64. Não inclui bibliotecas de sistema/Boost e não é pacote de instalação. O probe ARM64 diagnóstico SHA **0d9f91c7aba1343b417ab665c8713936a308f56beb94b4a052628cd2ab121965** não foi executado.

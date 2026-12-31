# Lomiri API28 (ALARM Qt5) real

Provider necessário ao QtMir fixado. O source Debian forky **lomiri-api
0.3.2-2** (LGPL-3 e GPL-3, copyright completo junto da fonte) foi baixado/extraído
do lock assinado anterior. CMake upstream com ENABLE_QT6=OFF, NO_TESTS=ON
instala **liblomiri-api.so.0.2** e os headers Qt5; sem inventar um .pc:
lomiri-shell-application.pc tem VERSION 28 pelo CMake original, requer
Qt5Core e liblomiri-api (versão interna 0.2.0, diferente da versão Debian).
A receita não gera Qt6, plugins falsos ou serviços no sistema.

Reusamos sysroot ALARM Qt5.15.19/GIO2.90.3 do GSettings (#131),
GCC14.2 cross, binutils2.47.50, glibc2.43 e libgcc/libstdc++ GCC16 target.
Compilado com -j2 sem full Mir e sem alterar o sysroot-base.
Dois builds independentes idênticos byte a byte:
- liblomiri-api.so.0.2 SHA256 fbb6dd67d59494dbd2b3831138b5b9121df2535b783c08786778511e0246f95b
- consumidor api28-probe-arm64 SHA256 d86166d6230dba8087d6148b78acbd435d11f0614ebd4d637275972777264d93.
O consumidor real inclui ApplicationManagerInterface/ApplicationInfoInterface/
MirSurfaceInterface, verifica tipos estáticos e linka chamada à Version API;
pkg-config exige exatamente 'lomiri-shell-application = 28'. Closure
ELF64 AArch64/DT_NEEDED/version nodes PASS e stage privado PASS.
Nenhum ELF AArch64 executado. Este provider não é QtMir ou Lomiri
completo; QtSensors, Click/AppLaunch, URLDispatcher, Mir ainda pendentes.

Receita: build.sh SOURCE VERIFIED_QT5_SYSROOT GCC_USR BINUTILS_USR EMPTY_WORKDIR;
CMAKE pode apontar para CMake disponível. Use sysroot preparado pelo
qt5-providers/prepare-inputs.py (SEM API28 pré-instalada). Archive de
fonte correspondente, arquivos instalados e receita inclui a prova.

### Empacotamento ALPM (staging)

PKGBUILD consome o arquivo cross verificado pelo SHA256 **local**: download
da Biblioteca e colocar no mesmo diretório do PKGBUILD, depois makepkg
em ambiente ALARM ARM64 isolado. Não precisa recompilar a biblioteca.
As dependências/pinos são do host-alvo; não atualizar Qt/Mesa/glibc para
satisfazer a receita. Não instala arquivos fora de /opt/lomiri-rodin.
Sem pacote makepkg final nesta VM x86: só package() executada em staging
privado e scanner, sem pacman, instalações ou serviço do telefone.
Preservar as fontes e licença no archive para redistribuição LGPL.

# Provider Qt5 real: GSettings-Qt no ALARM

Continuação do lock #99. Fonte Debian forky **gsettings-qt 1.1.1-2**
extraída do source lock verificado (LGPL-3, fontes e patches correspondentes
preservados). Target é Qt5 ALARM 5.15.19+kde+r97-1 (Core/Network) e
5.15.19+kde+r23-1 (QML), GLib/GIO 2.90.3, ICU78, sysroot glibc2.43 e
GCC16 runtime, sem Qt/Mesa/glibc instalados no host. Binutils 2.47.50 e
GCC cross 14.2 do build anterior foram reaproveitados. Só ferramentas host
indispensáveis são extraídas em outra árvore. O moc x86_64 5.15.19+dfsg-12
gera código com revision 67, igual ao header ALARM; a compilação dos
artefatos reais prova compatibilidade do código gerado com esses headers,
não compatibilidade de todos os plugins Qt privados.

- InRelease assinado Debian SHA256
  `6016448b29f69de634492b9ef8f59239689127b9bcffc53d34bc3d0fb6d12d70`;
  índice Packages.xz amd64 verificado SHA
  `926ef0be995c764f7d6c49f0c714255a68dd588bb53305c69ed7aa66f77f612b`.
  moc SHA `c2e0404e82c8dbde0037328c8dacdeed5c437f7569adbe5f8974b9814b572444`.
- Archives ALARM presos à base de dados HTTPS oficial do lock anterior;
  SHA/tamanho verificados. Assinaturas individuais ainda devem passar
  no pacman de CI real. Os archives não são publicados junto da aplicação.
- `gsettings-cross.patch`: não executa qmlplugindump do target em x86,
  instala o plugin AArch64 real e qmldir runtime sem declarar um
  `plugins.qmltypes` que não gerou. Caminho nativo de build intacto. Não
  usa `/bin/true` para simular moc/plugin/dump.
- `build.sh SOURCE BASE_SYSROOT GCC_USR BINUTILS_USR CACHE WORKDIR`: workdir
  vazio; `CMAKE` opcional. Build release -j2, privado, sem serviços D-Bus ou
  modificação de GSettings do sistema. Repete a preparação verificada, executa
  apenas moc host, verifica o link trace ALARM, instala em DESTDIR e linka
  consumidor C++ usando os .pc realmente instalados.
- Dois builds iniciais e o build em workdir novo com a receita final: **lib
  e QML plugin byte-a-byte iguais**, sem RPATH/RUNPATH nos artefatos.
  `libgsettings-qt.so.1.0.0` SHA256
  `b7de476ac50d1a11f3b0c73a94d15eb4f1b2f316795d2a97ec4e107a6ad8ec67`;
  `libGSettingsQmlPlugin.so`
  `07cb6eff8aeda5979a125e6fa2b193e402eef0decdfe2c963c68b203173a6c6a`;
  consumidor real `gsettings-probe-arm64`
  `26367cef127469cc35e064cc70fde1866ff4217a98fc56b3ce245505e81da2e1`.
- Closure ELF64 AArch64/DT_NEEDED/version nodes PASS. Uma dependência do
  Qt5Network, libproxy oficial ALARM, possui RUNPATH interno
  /usr/lib/libproxy. A auditoria permite somente os dois ELFs **do sysroot**
  presos ao nome relativo, SHA exato e RUNPATH dessa pasta (sem permitir
  RPATH em artefatos privados). Gate agora verifica também a ABI dos
  fornecedores reais de ICU, GIO/crypto/network em QtMir. Varredura do stage
  privado PASS, 6/6 gates. Nenhum Mesa ou biblioteca de sistema redistribuída.

**Limite:** NÃO executado em ARM64, plugin QML não carregado em Rodin.
`LD_LIBRARY_PATH` e `QML2_IMPORT_PATH` devem ser restritos à sessão privada
de Lomiri, não exportados globalmente. Próximo teste real: schema XML
fixture compilado no espaço privado, `GSETTINGS_BACKEND=memory`, consumidor
e import QML GSettings 1.1, com loader/Qt físicos conferidos. Sem esse
teste, GSettings runtime permanece NOT_TESTED. QtSensors, API28, Click,
AppLaunch, URLDispatcher, QtMir e Mir completos ainda bloqueiam shell
nativo; não publicar Lomiri como bootável.

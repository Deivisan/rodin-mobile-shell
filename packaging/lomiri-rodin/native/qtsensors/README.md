# QtSensors 5.15.19 core ARM64 para QtMir

**Provider de compilação comprovado, sensor físico não comprovado.**
Fonte Debian forky qtsensors-opensource-src 5.15.19-2, verificada e extraída
do source lock assinado anterior (source .dsc + tarballs com SHA e patches).
A variante KDE upstream 8c6d11df do PKGBUILD candidato anterior continua
separada: não alegar que aquele pacote completo já foi compilado.

Reusamos ALARM Qt5-base 5.15.19+kde+r97-1 (inclusive headers privados),
mesmo sysroot GCC16/glibc2.43/ICU do GSettings. Host qmake Debian
qt5-qmake-bin 5.15.19+dfsg-12, .deb SHA
464b2a547bf3d1d912c44ef1a4adaaf4d0092d9a385e9b006d865b1e26099465,
tamanho 1101084; verificado antes de extrair. qmake ELF host SHA
1a4c1e8afcab940d99c95ba230755483d238457e602c7c52dc1a2c9560a8acc5;
moc host mesmo release do GSettings, SHA fixo. Debian Packages assinado
fornece esses hashes (recibo anterior); não executa qmake/moc ARM.
Mkspec copia regras Qt ALARM e seleciona cross GCC14.2/binutils2.47.50,
headers/libc target, sem substituir o Qt5 global nem Mesa.

build.sh SOURCE VERIFIED_QT5_SYSROOT GCC_USR BINUTILS_USR HOST_MOC_ROOT
HOST_QMAKE_DEB EMPTY_WORKDIR: um único build -j2 core (sub-sensors), configura
os subprojetos mas não compila backends, QML import, exemplos ou testes.
O install upstream usa INSTALL_ROOT no espaço privado. Copia apenas
headers, libQt5Sensors* e Qt5SensorsConfig.cmake reais para
/opt/lomiri-rodin; corrige três campos de caminho do .pc gerado, recusando
valores inesperados. Não exporta .prl/qmake module com paths globais.
O consumidor QtMir usa CMake, com Qt5Sensors_DIR apontando ao módulo
privado e Qt5Core no sysroot alvo.

- Dois builds independentes em workdirs distintos, biblioteca idêntica:
  libQt5Sensors.so.5.15.19 SHA256
  cacdb187b696e2650940e2f3c3e10e085669ec9ebd8245a609d54b1b9aac3150.
- Consumidor CMake usa find_package(Qt5 5.15.19 EXACT REQUIRED COMPONENTS
  Core Sensors), linka QOrientationSensor real e consulta isActive(),
  SHA 4606e4592ce0c6dbd4cac6654b2b9d8915f23ec766811df295ef9653921a80a9.
- Os dois recibos ELF64 AArch64/DT_NEEDED/version nodes, inclusive
  consumidor, são byte-idênticos; stage PASS. Sem RPATH/RUNPATH
  privados. Consumer e biblioteca não executados em target.
- Configure sensorfw = no; nenhum backend IIO/sensorfw, plugin QML,
  sensor físico, auto-rotação ou evento de orientação foi validado.
  Não expor sensores como funcionais; perfil portrait até receipt de
  sensor realmente disponível. Não inventar acelerômetro.

Próximo: ver [matriz de dependências](../remaining-qtmir.md). Este
recorte fecha a dependência de compilação Qt5Sensors; não fecha Mir,
QtMir, Click, AppLaunch ou URLDispatcher, nem sessão nativa.

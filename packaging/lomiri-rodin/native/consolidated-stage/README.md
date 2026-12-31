# Staging consolidado: cinco archives, seis providers

Este gate **não** compila QtMir, não inicia Lomiri nem instala pacotes.
A branch #99/lote2 congelada em 1014c112 contém DeviceInfo, properties/process
e GSettings. Os deltas #134 (API28 fc0ff191) e #139 (QtSensors core a5c65e3d)
ficam separados para lote3. Este recorte integra os arquivos de saída sem
reescrever nenhum PR/artefato: artifact-lock.json fixa arquivo/número de
bytes/SHA/source commit e prefixo.

gate.sh ARCHIVE_CACHE VERIFIED_ALARM_QT5_SYSROOT PROCESS_ARCHIVE_CACHE
EMPTY_WORKDIR copia o sysroot base privado (sem /opt/lomiri-rodin),
reusa inputs Boost/compressão ALARM de process-providers por SHA e extrai
somente membros runtime privados dos cinco archives verificados. Não
extrai sources/receitas no sysroot. Recusa colisão até de bytes iguais,
symlink absoluto/escape, pai symlink, diretórios opacos, hardlinks e
traversal. Nenhum pacman, mount, systemd, D-Bus, Android ou USB.

Recibo real: 229 files/symlinks de 5 archives, 0 colisões. pkg-config real
resolve deviceinfo 0.2.0, properties-cpp 0.0.3, process-cpp 3.0.0,
gsettings-qt 1.1.1, liblomiri-api 0.2.0, lomiri-shell-application **28**,
Qt5Sensors **5.15.19**. Todos os 11 artefatos ELF AArch64 auditados juntos,
closure de 64 ELFs/version nodes PASS, nenhum RPATH novo e somente dois
RUNPATH libproxy oficiais permitidos por SHA/path exatos. Varredura de
prefixo PASS. 6/6 regressões de montagem sintéticas separadas. Os
consumidores reais ARM64 individuais foram linkados, não executados.

**MISSING:** mirserver, miroil, miral, mirwayland, Click 0.4,
lomiri-app-launch-0, lomiri-url-dispatcher. O sysroot de compilação
desses providers não é um ambiente Wayland completo. A matriz #139
lista deps e ordem; não gerar .pc fictício ou trocar glibc/Mesa do host.
Próximo passo: Click Vala/GIR/DBus em kit ALARM privado, provar a lib
e seus metadados reais; AppLaunch/URL dispatcher isolados e depois build
Mir2/QtMir (um pesado de cada vez). Sensor backend/execução QML/visual
do shell e interoperabilidade Waydroid continuam HW NOT_TESTED.

O archive integrado preserva os cinco archives de entrada completos
(fontes/receitas/licenças correspondentes) e o stage consolidado,
sem glibc, Mesa ou outros arquivos do host. Não atribuir pacote ALPM
instalável ao bundle.

Revisão de rigor: metadata.sh exige cada .pc pela versão exata, não apenas
imprime o resultado. Teste adicional prova falha para cada um dos sete
módulos ausente e cada versão errada (14 negativos), e PASS para todos
presentes. Gate completo repetido: owners, versions, missing e
elf-evidence byte-a-byte iguais à primeira prova.

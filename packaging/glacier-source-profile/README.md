# Glacier-Rodin source profile · **não é runtime instalado**

Perfil autossuficiente de **fonte** da Home Glacier 2.1 e Lipstick 1.8.0:
d155aeaefae6724adc5818a5560adfaf3af5b6fe e
fcaf60bf746854986d9dac29986620137dd2159f. Seis patches do #94 final
771d64d0bcf70f83f4fb0270595261f8133171f6, sem alterar sua branch:
status RO, panel, cards, launcher, identidade UI e safe close XDG.
Inclui fontes upstream originais (BSD/MIT, LGPL do Lipstick), checksums,
QA da integração, contrato físico 4d75332 e recibo de ownership.
O script prepare-source.sh verifica os oito SHA256, extrai em diretório
vazio e aplica os seis patches em ordem **sem rede**. O resultado foi
comparado arquivo a arquivo à árvore exata revisada em #94, idêntico.
Isso não afirma que os demais providers do runtime estejam no tar.

## ABI nativa: o que realmente pertence a cada pacote

O lock runtime-ownership.json registra snapshot ALARM 31/12 (SHA das
DBs, versão, archive, SHA, depends), cinco arquivos de pacote ALARM
chapados e **paths reais** de .pc, .so e qmldir observados no tar. De
outro lado, owners RPM extraídos de primary/filelists OBS já travados,
repomd reverificado com assinatura do fingerprint
98F6048B3769B3BF5D746F141BCCAE7626E28283, primary/filelists SHA512
conferidos. Nenhum RPM importado ou instalado. Não substituir seus
binários openSUSE por libs Arch só porque o SONAME coincide.

| Peça | ALARM / evidência | Estado |
|---|---|---|
| Qt6 | qt6-base 6.12.1-2; qt6-declarative, qt6-wayland, qt6-svg e qt6-tools 6.12.1-1 | pacote versionado disponível, host Rodin não verificado |
| MLite6 | mlite 0.5.5-2 possui /usr/lib/pkgconfig/mlite6.pc e libmlite6.so* de verdade | nome do pacote não é mlite6; ABI alvo ainda precisa ser verificada |
| Nemo Controls | qt6-quickcontrols-nemo 6.6.9-1 possui os imports Nemo, Controls, Dialogs e Models de Qt6 | diferença real da versão OBS 6.7.7-1.1; não assumir equivalente |
| Nemo Configuration | nemo-qml-plugin-configuration 0.2.11-1 possui /usr/lib/qt6/qml/Nemo/Configuration/qmldir | Qt6 disponível, versão OBS 0.2.8-2.17 diferente |
| Nemo Notifications | nemo-qml-plugin-notifications 1.2.33-1 possui **libnemonotifications-qt5**, /usr/lib/qt/qml/Nemo/Notifications/qmldir | NÃO serve para Qt6; owner OBS Qt6 separado 1.2.33-1.12 |
| Glacier app libs | libglacierapp 1.3.1-1 possui libglacierapp.so e glacierapp.pc | não é Home/compositor |
| Lipstick | OBS lipstick-qt6 / -devel 1.8.0-1.1; lipstick-qt6.pc e qmldir | sem pacote/provides exato ALARM, fonte pinada mas novo build ARM64 não realizado |
| Nemo devicelock / connectivity | OBS -devel 0.4.8-4.1 / 0.3.4-1.1, reais nemodevicelock.pc / nemoconnectivity.pc | sem owner ALARM resolvido; não expor lock/telemetria fake |
| ConnMan Qt6 / timed Qt6 | OBS libconnman-qt-devel 1.4.25-1.13 / timed-qt6-devel 3.6.24-10.2, .pc reais separados do runtime | sem owner ALARM resolvido; não iniciar daemon nem acesso a host |
| Outros imports | QOfono, Nemo.Time/Mce/Ngf/DBus/SystemSettings/StatusNotifier, Amber.Mpris, Glacier settings | owners OBS registrados; runtime ALARM incompleto |

O dado decisivo da ABI é o **Qt_6.12.1_PRIVATE_API** em libQt6Gui e
libQt6WaylandCompositor exigido pelo RPM Lipstick, e libQt6Qml exigido
pelo Nemo Controls. Qt6 ALARM 6.12.1 é candidato correspondente ao
número, não prova de igualdade de símbolos/configuração/renderer. O
arquivo reserva os 25 owners OBS com hashes, sem classificá-los como
instaláveis no Arch. Qt6-base ALARM declara depends **mesa**; preservar
os providers Rodin, sem resolver o conjunto instalando Mesa de estoque.

## Rota de integração / ownership e rollback

1. Extrair somente a fonte aqui; não rodar PKGBUILD no telefone enquanto
   não houver build de runtime, e não usar zypper no Arch. A receita
   de CI openSUSE em #94 prova versão histórica, não executável desta
   variante final. A fonte Lipstick 1.8.0 está presente para refazer
   contra Qt6.12.1 privado após resolver dependências.
2. Para uma futura sessão: inventário real de pacman -Q e ownership dos
   .pc, libs e imports + closure ELF/versões privadas, re-build dos
   providers faltantes e patched Glacier #94. Gate de QML import real,
   D-Bus/tmp/config privados; nenhum serviço ConnMan, MCE, BlueZ, timed
   global. Preservar Mesa-kbase/GLVND Rodin, nunca sobrepor /usr/bin/lipstick.
3. check-runtime-receipt.py recebe um arquivo pacman -Q, compara pinos
   mínimos com o snapshot e recusa estoque mesa/libglvnd sem os providers
   Rodin. **Sempre retorna 3 / launch_allowed=false** enquanto este
   conjunto é source-only, ainda que a lista de dependências coincida.
   Duas regressões reais passam (pinos exatos, versão Qt errada,
   Mesa estoque, provider faltante, pacote duplicado). Não roda pacman.
4. Após compilar e fechar runtime, empacotar numa área privada versionada,
   sem .desktop ou autostart global até teste físico. Rodar apenas dentro
   de uma sessão Wayland isolada, variáveis QT_PLUGIN_PATH/QML2_IMPORT_PATH
   limitadas ao processo correspondente; não instalar hooks de energia,
   rádio, câmera nem serviço. Remover apenas o prefixo privado para
   rollback, nenhum pacote do ambiente Umbriel.

O PKGBUILD glacier-rodin-source-profile empacota **somente dados de fonte**
em /usr/share/rodin-source-profiles/glacier-rodin. Não fornece, depende
ou finge possuir o runtime incompleto, não instala binário/sessão/etc
ativo; não deve disparar atualização Qt. Dependências candidatas exatas
constam no lock, não em provides fictícios. package() executado em
DESTDIR privado; makepkg final NÃO executado nesta VM x86. Pode usar o
tar diretamente, sem pacman, para derivar a fonte. Build/HW NOT_TESTED.

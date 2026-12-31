# Matriz Lomiri/QtMir: próximo lote após #99 congelado

QtMir snapshot fb30a113, Debian 0.8.0~git20260226.fb30a11-9, CMake
verificado. Configuração planejada WITH_MIR2=ON, WITH_CONTENTHUB=OFF,
WITH_VALGRIND=OFF (padrão ON não serve sem Valgrind alvo), testes habilitados
só quando seus providers existem. Não usar MirClient1 nem importar stack
Mesa/GLVND de outra ROM.

| Provider | Evidência e limite |
|---|---|
| DeviceInfo 0.2.4-3 | ARM64 real reproduzível, ELF closure PASS, runtime NOT_TESTED |
| properties-cpp 0.0.4-1 / process-cpp 3.1.1-1 | headers/probe x86 e ARM64 ELF/consumidor, runtime ARM NOT_TESTED |
| gsettings-qt 1.1.1-2 | lib + QML plugin ARM64 real, closure PASS, import/run NOT_TESTED |
| lomiri-api 0.3.2-2 | delta posterior ao freeze #99: API28 .pc original, lib + consumidor ARM64, staging ALPM package() PASS, makepkg final NOT_BUILT |
| QtSensors 5.15.19-2 | este delta: core e consumidor CMake ARM64 atual, sem sensor backend/runtime |
| Click (source pin no lock) | configure exige valac, Gee 0.8, json-glib, GIO, properties-cpp, **dbus-test-runner e gdbus incondicionais**; nenhum valac/autoreconf/GIR runner host disponível. A implementação libclick é Vala, não C gerado no source. Não forjar pkg-config, remover testes/checks aleatoriamente nem portar Python apt por substituição cega. Construir lib isolada e validar introspecção/export antes do app-launch. |
| lomiri-app-launch 0.2.0-1 | click-0.4, DBus, GLib/GIO, JSON-GLib, properties, lttng-ust, Zeitgeist, liblomiri-api. ENABLE_MIRCLIENT off. Não lançar serviços/hooks globais; fixture privada e comportamento de desktop files antes do usuário. |
| lomiri-url-dispatcher 0.1.5-3 | app-launch-0 >= 0.1.5, json-glib, sqlite, dbustest-1, libapparmor, systemd. Resolver dependências reais, protocol fixture; não desativar AppArmor para maquiar sucesso. |
| Mir2 2.28.0-4 | pinos fonte/receita privada e gate 2 frames Wayland registrados; build completo não iniciado. Necessita ambiente ALARM isolado e runtime gráfico Rodin preservado. |
| QtMir e Lomiri completos | Bloqueado até providers e Mir2 anteriores, QPA Qt5 ABI exata, prova virtual e depois física. Não marcar shell bootável. |

Ordem viável: fechar Click dev/ABI mínimo e introspecção (dependências
não estão disponíveis agora); depois app-launch e URL-dispatcher; Mir2
só com slot de build pesado livre, QtMir compila com esses providers e
Qt5.15.19. Verificar QtMir pkg-config names reais (incluindo
lomiri-shell-application=28) e Qt5Sensors_DIR privado. Verificar
transitive ELF/version nodes e `check.py abi qtmir` com receipt real do
host; nenhuma negociação para atualizar pacotes host. Fazer dois frames
SHM xdg configure/frame em compositor Mir virtual; isso NÃO prova Mali,
DSI, câmera, touch ou launcher Android. A seguir gate físico isolado.

Glacier-Rodin tem integração #94 pós-revisão com painel, launcher e
Recent Apps QML provados offline; é caminho independente, **Qt6 Lipstick**,
não misturar com Qt5 Lomiri. No Waydroid, Android core stable_sampled
não comprova app/window. Somente após aplicação Android visível de
verdade, superfície identificada pelo compositor e gesto/fechamento
validado; antes disso sem atalho Android fake, sem AppSupport
proprietário. Referência [contrato #66](https://github.com/Deivisan/rodin-mobile-shell/pull/66).

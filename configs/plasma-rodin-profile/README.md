# Plasma Mobile 6.8.4 · Rodin · perfil experimental preservado

**Não é uma ROM final, não é sessão DRM direta, nem configuração global.** É o conjunto de artefatos e ajustes que funcionou no Rodin real, com KWin nested sobre Umbriel, Mali/Panfrost acelerado, Recents funcional, Telegram/Firefox e status bar alinhada. O renderer validado usa `PAN_MESA_DEBUG=sync` **somente como diagnóstico**, e `KWIN_EFFECTS_FORCE_ANIMATIONS=1` isolado. Sem sync diagnóstico, desempenho sustentado e sincronização ainda precisam de prova. O NM é status-only: nenhuma alteração de conexão, scan, senha ou serviço global. DSI/DRM master continua com o pai.

## Material já produzido

- [`profile.lock.json`](profile.lock.json): versions/SHAs do runtime EROFS, CI KWin, Recents e proxy; pinos do `/usr` compatível e Mesa-kbase. EROFS é delta sobre `/usr` nativo compatível, **não** uma imagem bootável independente; não instalar em outro ROM sem verificar ABI/pinos.
- O preset de [medidas físicas](../plasma-mobile-device-presets/xiaomi,rodin.conf) fica imutável. Configuração derivada só para nested: `physical * (kscreen_scale / parent_scale)`. A prova foi 3.125/1, viewport390×867, altura 32.64 e paddings17.92; outros ROM/shell devem medir seus próprios valores. Não ajustar DPI Qt por cima.
- [`Plasma privados`](../../tools/plasma-private-activation-env.sh): o env D-Bus é atualizado depois do socket real; fix Telegram e apps, não tocar o bus do usuário. [`NM proxy`](../../tools/plasma-nm-readonly-proxy.sh) permite estados e APs reais, GetSettings sem segredos somente perfis ativos pinados ao iniciar. Cache do backend tinha um AP no host e no proxy; scan real pendente.
- [`ActionDrawer QRC`](../../patches/plasma-mobile/0003-actiondrawer-self-enum-compat.patch): CI somente `mobileshellplugin`, sem recompilar KWin nem a stack. O CI ARM64 [52900380417](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52900380417) terminou e o [gate ABI estático](../../visual-qa/plasma-native-20261231/plasma-actiondrawer-qrc-abi.json) passou (134 dependências, 480 imports versionados/fortes, exports preservados). O base bundle **não injeta automaticamente** esse módulo: candidato preservado separado, quatro arquivos, validação QRC real ainda faltante. Não montar o diretório inteiro sobre o módulo: os 50 arquivos dos subplugins adjacentes não estão no artefato parcial e devem ficar intactos. O antigo patch filesystem `0001-rodin-handset-portrait-drawer.patch` não é aplicado (prefer qrc e warnings). Recents mantém overlay mínimo `0002` já comprovado.
- [Recibos físicos + desenhos de gates](../../docs/kwin-native-linear-fallback-20261231.md). **Não repetir os testes já provados** a menos que algum pino mude, salvo os gates faltantes.

## Reconstituir o pacote sem recompilar

Os inputs são os arquivos já preservados. O assembler não usa rede, monta ou escreve no aparelho, não sobrescreve saída existente. Por default faz hardlink da EROFS grande para evitar cópias; use `--copy-runtime` somente quando desejar atravessar filesystem. O diretório final é auto-contido em runtime EROFS + KWin + TaskList + proxy + arquivo de configuração e ferramentas. O Mesa-kbase e a base `/usr` compatíveis permanecem requisitos externos, não duplica/copía drivers.

```sh
python tools/plasma-rodin-profile-assemble.py assemble \
  --runtime /path/plasma-runtime-delta-lz4.erofs \
  --kwin-candidate /path/candidate-ci-52890062671 \
  --recents-base /path/rootfs/usr/share/kwin/effects/mobiletaskswitcher/contents/ui/TaskList.qml \
  --nm-proxy /path/verified/xdg-dbus-proxy \
  --output /path/new-profile-bundle

python /path/new-profile-bundle/tools/plasma-rodin-profile-assemble.py verify /path/new-profile-bundle
# Before physical trial (inside appropriately isolated mount namespace):
python /path/new-profile-bundle/tools/plasma-rodin-profile-assemble.py verify /path/new-profile-bundle \
  --baseline-usr /path/read-only/usr-union --mesa-lib /path/mesa-kbase/lib
```

A verificação re-hash do EROFS detecta alterações no hardlink; mover/copiar artefato não altera o conteúdo esperado. Não deixar o bundle autoritativo no aparelho sem validar pinos. Para transportar de forma totalmente offline, copiar o diretório inteiro incluindo `runtime.erofs`, manter `SHA256SUMS`, verificar no destino. Não versionar binários de 381 MB nem credenciais; preserve o runtime na máquina e a prova por hash. [Código do assembler](../../tools/plasma-rodin-profile-assemble.py).

## Próximo trial e autostart (não habilitados)

O launcher genérico [`plasma-rodin-profile-session.sh`](../../tools/plasma-rodin-profile-session.sh) **é preparação offline, não executado no Rodin**. Mantém as etapas já validadas em scripts de laboratório (Bwrap, mount externo RO, parent Wayland, KWin/Mali, DBus e profile), mas a nova embalagem precisa de smoke real sob coordenação. Não transfere foco/escala/DPMS ou o DRM master. Requer usuário não root, kernel 6.6.166 Rodin e valores medidos. Limite de duração e check térmico secundário; **o coordenador externo continua responsável pelo lease rodin-bus, proteção térmica, GPU fault, parent focus/scale/cafeína e rollback**. Não execute sozinho nem faça `systemctl enable`. O exemplo `.service` não contém `Install`, exige `RODIN_COORDINATED_TRIAL=1`, não é startup automático nem uma sessão daily-driver. Preservar sessão anterior por padrão.

Para uma janela física futura, supervisor prepara runtime RO e união `/usr` verificada, seleciona o parent físico/virtual esperado, mede escala, preflight real, e só então fornece os parâmetros do `lab.env.example` ao launcher manual `--diagnostic`. Pode optar pelo proxy `RODIN_NM_STATUS_ONLY=1` e rede compartilhada explicitamente `RODIN_NETWORK_ACCESS=1` (rota existente, sem modificações). O proxy não permite scan ativo ou escrita. A prova original do Firefox usou compartilhamento de rede; o ensaio de status bar/NM apenas o proxy. Não confundir os dois.

### Gates pendentes antes de uma sessão persistente

| Gate | Situação |
|---|---|
| KWin próprio Mali, Qt Quick GLES e movimento físico | PASS diagnóstico sync; no-debug sync/fences, FPS sustentado PENDENTE |
| Recents e ativação D-Bus | PASS em sessão privada; gestos globais e multitarefa física não exaustivos |
| ActionDrawer QRC | fonte/bytecode/fixture Qt, CI ARM64 e ABI estática PASS; runtime QRC/gestos no Rodin NOT_TESTED |
| Densidade e barra status | PASS y≈52→17 confirmado humano; exclusão central com ícones cheios, rotação/docked e teclado/escala integral pendentes |
| Wi-Fi | indicador PASS real NM; mais APs/scan backend, configuração/roaming, perfis novos, guards upstream null pendentes |
| Energia, bateria, SNI e serviços | Não integrar host bus inteiro. Contrato de hardware Rodin deve fornecer valores reais e unknown; power/reboot, BMS, status notifier não provados no Plasma |
| Autostart/session main direta | BLOQUEADO; nested DSI comprovado, não inferir KMS/seat/input direto; retorno, recuperação e perfil persistente precisam teste |
| Rollback | PASS no ensaio anterior; qualquer novo wrapper/gate exige reaplicar o supervisor e comprovar cleanup |

**Sequência:** verificar pinos e artefatos, manter rootfs/driver reais intactos, testar QRC candidato isolado só após ABI, no-debug sync com método de frame/present-release, status center/OSK/rotação, serviços de hardware do catálogo independente, só então escolher autostart (greetd/systemd) em nova autorização. Para voltar: parar somente serviço/escopo privado, desmontar overlay/EROFS privado, restaurar DSI/Virtual/cafeína e não tocar os serviços globais. Nenhum watchdog ou limite térmico real do kernel é desabilitado.

## Variante KDE-Rodin: um bundle por perfil, sem sobrescrever o aprovado

`assemble` com `--kde-rodin-qrc CAMINHO/overlay-4-files --target-rootfs CAMINHO/rootfs` cria a variante **kde-rodin**. Sem esses flags, preserva o comportamento anterior. Os binários existentes são reutilizados; o montador confere os quatro SHA do QRC, gera o locale pt_BR no PC com o **localedef do próprio rootfs ARM64** e confere o charmap com o glibc alvo. No x86 isso usa binfmt-arm para **compilar dados do locale**, não para produzir evidência visual. Não é uma ROM flashável. A imagem somente leitura continua hardlink: não duplicar 381 MB.

O launcher da variante monta os quatro arquivos QRC (inclusive o ELF) individualmente, sem remover `prefer` do qmldir, nem trocar bibliotecas globais. Links D-Bus e compositor continuam privados. `LANG`/locale válido pt_BR.UTF-8, teclado móvel pt_BR e modelo físico ABNT2/layout br são preferências separadas. O seed roda **após** o envmanager e **antes** do shell. Navegadores instalados, OpenCode, Telegram e VLC ficam visíveis; Configurações Móveis é componente do sistema. As outras entradas ficam fora da gaveta por sobreposição NoDisplay no HOME descartável, preservando as ações, MIME e executáveis das dependências. Isso **não desinstala pacotes** nem apaga dados de usuário. Não criamos atalhos fictícios se um app não estiver instalado. HTTP/HTTPS apontam a um navegador instalado; vídeos, ao VLC se instalado; não atribuímos agenda/e-mail ao editor/navegador.

**Energia:** nos três perfis AC, Battery e LowBattery, KDE-Rodin semeia dim aos 120 s, tela apagada aos 300 s e sem suspend automático. Os nomes e unidades são os do [PowerDevil 6.8.4](https://github.com/KDE/powerdevil/blob/v6.8.4/PowerDevilProfileSettings.kcfg); [NoAction = 0](https://github.com/KDE/powerdevil/blob/v6.8.4/daemon/powerdevilenums.h). Comprovado por leitura do KConfig ARM64 (não por suspend/resume, que **não** foi disparado). Não mudamos o botão Power, alarmes, bloqueio nem o daemon do sistema.

Para testar o pacote sem tocar no aparelho: `tests/kde-rodin-handset.sh /caminho/rootfs /caminho/bundle`. O teste passa pelo mesmo seed CLI do launcher, valida a recusa fora do HOME de laboratório, lê KConfig de energia/teclado/locale, verifica MIME e diferencia ocultar da gaveta de desinstalar. Não equivale a captura no aparelho. Para defender #16, exigir também: módulo exato mapeado por plasmashell, gesto real na sessão Rodin, controles identificáveis, captura sem dados privados. Não declarar bateria, render, teclado ou Wi-Fi aprovados por um simples teste de arquivo.

**Bateria (#6):** o tile upstream imprimia sempre a porcentagem e escolhia `battery-full` inclusive sem bateria interna. A variante exige um modelo de bateria visível e leitura de 0–100; sem eles mostra `—` com ícone ausente. Quando há leitura, o ícone acompanha o nível. Não mostramos um raio baseado somente em energia externa; não inferimos estado da carga. A sobreposição é exclusivamente do QML desse tile, com SHA do arquivo original e resultado; não altera Solid, UPower ou medidores de kernel. O toggle e o KCM de energia ainda precisam de validação própria.

**Gate nativo 31/12, rodada KDE-Rodin:** [recibo](../../visual-qa/plasma-native-20261231/kde-rodin-handset-ux-gate.json). KWin virtual no **próprio telefone**, 390×867, QRC mapeado pelo processo, locale UTF-8 e vírgula decimal: PASS. Home, shade e shade-expand deram três imagens quase brancas com **o mesmo SHA**: FAIL visual, **#16 permanece aberta**. Não publicar a triplicata como prova. No namespace limpo, Firefox/Telegram/VLC/Settings foram descobertos, 22 entradas NoDisplay; OpenCode é user-local e não estava no XDG_DATA_DIRS dessa sessão. Não importar o HOME pessoal para “corrigir” isso. No ensaio da DSI o compositor pai não confirmou o foco e o KWin nem iniciou; estado anterior conferido após encerramento.

**Candidato QRC de segunda rodada, não instalado por padrão:** compacta a fileira pinned a até 6 controles (e reduz a quantidade em larguras menores), preserva ≥48 pontos de toque nas larguras testadas e inclui nome acessível, rótulo e fallback de ícone em vez de um quadrado vazio. O corte central só é ativado quando o coordenador declara `RODIN_CONFIRMED_PARENT_OUTPUT=DSI-1`, o Umbriel confirma painel ligado/focado e geometria 1220×2712, e a saída nested corresponde a WL-0 em retrato, sem convergência. Externo/virtual/landscape continuam sem recorte forçado. Não empilhar QT_SCALE_FACTOR sobre o preset do Rodin. [CI da segunda rodada](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52924837511); aguardar novo ELF, ABI e validação de pixels antes de promovê-lo ao bundle. As correções não tornam todos os KCMs do desktop adaptados.

### Configurações Móveis sem moldura de desktop (#3)

O seed do **kde-rodin** configura uma regra privada antes de iniciar o KWin: a janela normal de `org.kde.mobile.plasmasettings` abre maximizada **na área útil**, sem a moldura do compositor. Não é fullscreen: a barra de status e o gesto de navegação precisam continuar disponíveis. Não fixa resolução, DPI ou orientação; a área útil acompanha o painel. A regra não se aplica a outros aplicativos, janelas do tipo diálogo, menus ou painéis, não remove cabeçalhos do próprio aplicativo e não força o usuário a ficar maximizado. O perfil base e o HOME real não mudam.

Contrato conferido no [KWin pinado: regras xdg-shell](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/autotests/integration/xdgshellwindow_rules_test.cpp) e no [app ID de Plasma Settings](https://github.com/KDE/plasma-settings/blob/master/src/main.cpp). Teste portátil do mesmo entrypoint: `python3 tests/kde-rodin-settings-window.py` (bwrap, Python 3, sem GPU). O teste ARM64 existente lê também esses valores via `kreadconfig6`. Isso comprova o seed, **não** a composição: para aceitar #3 no Rodin, abrir Configurações pelo launcher, registrar o app ID e a área útil/retângulo do cliente, conferir barra e gesto sem fundo do launcher visível, abrir/fechar um diálogo e reabrir em paisagem. Se a janela real anunciar outro ID, registrar o valor antes de ampliar a regra.

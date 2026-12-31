# Colors: touch sem inflar o DPI (#49), curadoria sem falso bloqueio (#11)

O KCM Colors de plasma-workspace 6.8.4 ([fonte exata 11d97cc](https://github.com/KDE/plasma-workspace/tree/11d97cc50dbfdbaead5b41d2145e26e1e4735d6f/kcms/colors/ui)) usa pontos de accent color com 1,25×gridUnit (23 dp no host) até em handset. Os três controles de modo, busca e filtro mediam apenas 24 dp de altura. Escalar novamente o Qt não corrige sua dimensão lógica no DSI.

O patch adapta exclusivamente o layout do widget AccentColorUI e seu cabeçalho quando `Kirigami.Settings.isMobile`. Coluna única sob 520 dp, pontos/picker de pelo menos 48×48 dp, busca/filtro/modo de pelo menos 48 dp, Flow com quebra de linha na largura disponível. O selecionador de cor custom continua funcional. Desktop mantém dimensões originais; não altera a cor do usuário, modelos, filtros, esquema, estilos do sistema ou valor de DPI.

## Gate focal offline

A prova [colors-touch-host-geometry.json](../visual-qa/plasma-native-20261231/colors-touch-host-geometry.json) usa o AccentColorUI real e a seção interna do cabeçalho pinada, Qt 6.8.2 / Kirigami host / Fusion software. Apenas modelo de configuração/enum e i18n são simulados; o hint de ícone não disponível no Kirigami do host é omitido no fixture, sem alteração no patch. Usa presets e cor manual não presente na lista. Os oito casos verificam também o clique de AbstractButton, sem toque real:

| Lógico | pontos antes/depois | modo/busca/filtro h | cabeçalho h | resultado |
|---|---:|---:|---:|---|
| 390×867 | 23→48 | 24→48 | 82→208 | sem overlap ou clip, 10 opções + picker |
| 444×986 | 23→48 | 24→48 | 82→208 | sem overlap ou clip |
| 867×390 | 23→48 | 24→48 | 52→100 | sem overlap ou clip |
| 1024×768 desktop | 23→23 | 24→24 | 52→52 | geometria idêntica |

```sh
python3 tests/kde-rodin-colors-geometry.py "$PLASMA_WORKSPACE_CHECKOUT/kcms/colors/ui" --qml /usr/lib/qt6/bin/qml
tools/kde-rodin-colors-build.sh "$PLASMA_WORKSPACE_CHECKOUT" "$NOVA_SAIDA"
# Apenas no runner ARM64 com dependências pinadas:
tools/kde-rodin-colors-build.sh "$PLASMA_WORKSPACE_CHECKOUT" "$OUT_ARM64" --build-aarch64
```

[KCMUtils 6.33.0](https://github.com/KDE/kcmutils/blob/v6.33.0/KF6KCMUtilsMacros.cmake#L159) embute o QML no plugin `kcm_colors` e usa namespace plasma/kcms/systemsettings; overlay textual não basta. A receita prepara o snapshot e, se solicitado em ARM64, compila só esse target. O ELF ainda não foi gerado nem admitido na raiz real. Não há alteração de sessão ou pacote global. O gate físico exige a ABI do ELF contra o root real, cor clara/escura e custom em retrato/paisagem, alvos de toque incluindo editar/aplicar/cancelar e resto dos exemplos do KCM. #49 permanece parcial: não testamos todos os KCMs.

## #11: o histórico explica as capturas

As imagens 33–36 foram obtidas por execução explícita `kcmshell6 <módulo>`, justamente para abrir módulos **que Mobile Settings não lista** ([registro da rodada](https://github.com/Deivisan/rodin-mobile-shell/blob/af904ae57b30ad89fc78d9cf5323093e87d987b4/docs/plasma-mobile-native-20261231.md#L120), linhas 120–131 no commit af904ae). Não demonstram exposição na lista padrão. Em Plasma Settings [cad1ef84](https://github.com/KDE/plasma-settings/blob/cad1ef84a6780464fa2aa589667904821f9d3979/src/modulesmodel.cpp#L40) o modelo filtra por `KPlugin.FormFactors`, plataforma Qt, relevância e KAuthorized; `m_ignorePlatforms` começa false e a opção Show All Modules é explícita. O launcher privado configura `PLASMA_PLATFORM=phone:handset`. Os metadados do KWin [0fc3780](https://github.com/KDE/kwin/tree/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/kcms) confirmam Virtual Desktops desktop, Effects/Decoration desktop/tablet, Window Behavior e Screen Edges sem form factor; todos excluídos no filtro handset default. Virtual Keyboard e Animations declaram handset e permanecem legítimos. Não remover a opção expert ou módulos por prefixo.

No próximo boot registrar a lista padrão real do Settings com Show All desligado, e comparar botão expert explícito. Se uma sessão normal exibir os KCMs desktop, capturar env/formFactors/plataforma/relevância daquela sessão antes de corrigir. Não reproduzido como falha padrão; #11 aguarda essa verificação.

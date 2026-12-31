# Plasma Settings: alvos que cabem no POCO (#59)

A mudança é do **plasma-settings 26.12.0**, não de um fator de escala do sistema. A busca usa toda a largura restante e pelo menos 52 unidades lógicas de altura. O menu principal, a linha inteira de categoria e o botão Voltar da subcategoria têm pelo menos 48. Aumentamos o controle que recebe o toque, não o desenho da lupa/seta. A fonte e o DPR do painel ficam intactos. Conteúdo ou fonte maior podem exigir mais espaço. No perfil móvel aplica-se também em paisagem; em uma janela desktop ampla não há mudança.

**Medido com os próprios headers e o delegado upstream em Qt Quick 6.8.2/Fusion, backend software no host. Não é captura do painel físico.** Em 390×867 lógicos, busca 24→52, menu 20×20→48×48, voltar 32→48 e categoria 46→48. Nenhuma sobreposição busca/menu. O mesmo teste passou em 444×986 e 867×390; em desktop 1024×768 as geometrias permaneceram iguais. [Recibo e casos](../visual-qa/plasma-native-20261231/settings-touch-host-geometry.json). O harness usa os controles Kirigami/Qt e um modelo sem dados privados; não mede foco/ciclo de vida do executável no telefone.

## Preparar e medir, sem recompilar a shell

Os quatro QML fazem parte dos recursos do **executável** no [CMake pinado](https://github.com/KDE/plasma-settings/blob/cad1ef84a6780464fa2aa589667904821f9d3979/src/CMakeLists.txt). Não adianta copiar um QML solto para /usr/share.

```sh
# Usa o commit pinado do checkout, sem alterar a árvore externa; a saída deve ser nova.
tools/kde-rodin-settings-touch-build.sh "$PLASMA_SETTINGS_CHECKOUT" "$PREPARADO"
# Requer runner qml de Qt 6, Qt Quick Controls/Layouts, Kirigami e Kirigami Addons Delegates.
python3 tests/kde-rodin-settings-geometry.py "$PLASMA_SETTINGS_CHECKOUT" --qml /usr/lib/qt6/bin/qml

# Opcional: somente no builder ARM64 com toolchain/headers do runtime.
tools/kde-rodin-settings-touch-build.sh "$PLASMA_SETTINGS_CHECKOUT" "$NOVA_SAIDA" --build-aarch64
```

O build opcional gera só `candidate/usr/bin/plasma-settings` e um recibo, sem instalar. Nesta rodada foi feito preparo + medição do QML, **não** build do ELF ARM64 nem implantação em DSI. Para a prova física única usar candidato ARM64 e runtime compatíveis, integrado somente na sessão de teste: abrir Settings maximizado, comparar os alvos no painel, investigar teclado sobre a busca, usar voltar e gestos e girar retrato↔paisagem. Controles dentro de KCMs independentes (como opções de cores) e launcher têm implementação própria; este patch não os declara corrigidos.

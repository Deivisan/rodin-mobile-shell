# Folio: gaveta legível no POCO (#4)

Na [captura 02](../visual-qa/plasma-native-20261231/02-launcher.png), rótulos se truncam/tocam e a arte do wallpaper fica atrás deles. O seed privado já filtra a gaveta para navegadores reais, OpenCode, Telegram, VLC e Configurações; esta mudança não adiciona, inventa, reinstala nem remove aplicativos. Também não troca o wallpaper nem o Home pessoal.

**Causa concreta de layout:** o [Folio pinado 31aaf38](https://github.com/KDE/plasma-mobile/tree/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/containments/homescreens/folio) usa `DelegateLabel.maximumLineCount=1`, fonte 0,8× e escala a quantidade de colunas com largura. A gaveta antiga depende do blur para suavizar o wallpaper. O patch muda **só a gaveta em retrato com largura lógica até 480**:

- Até 4 colunas, margens ≥16, reduz a coluna se o usuário aumentou tamanho dos ícones. Mantém os demais layouts e a configuração de ícone.
- Rótulo de até duas linhas, fonte de ao menos 10 pt (não aumenta fontes de apps), recorte seguro dos nomes extremos. Área de toque é o tile inteiro para essa gaveta, com nome acessível completo. O contrato upstream `DelegateTouchArea::contains` sem hitItem usa a caixa delimitadora do próprio item. A expansão de categoria usa as mesmas dimensões e corrige o offset da animação dos ícones.
- Busca ≥52 e tabs ≥48, reserva o header real para evitar sobreposição. Camada escura de 94% independente de blur/shader, somente enquanto drawer está aberto. Home, rotação, nomes de desktop, ações, escala e navegação preservados.

## Prova host e builds

Qt Quick 6.8.2/software, Kirigami real, os QML de label original e novo (incluindo o próprio [PC3 Label pinado](https://github.com/KDE/libplasma/blob/3e0d12038f6e78a8f5f7cefeb1b1a7e5bd969f0c/src/declarativeimports/plasmacomponents3/Label.qml)), DrawerMetrics novo, SearchField e PillTabBar. Fórmulas e labels em uma cena isolada, dados de nomes de exemplo, sem compositor. [Recibo](../visual-qa/plasma-native-20261231/folio-drawer-host.json):

| Tela lógica | Antes → depois colunas | Tile antes → depois | Busca/tab antes → depois | Rótulos truncados (10 exemplos) |
|---|---|---|---|---|
| 390×867 | 4→4 | 93×95→89×104 | 39/27→52/48 | 2→0 |
| 444×986 | 5→4 | 85×95→103×104 | 39/27→52/48 | 3→0 |
| 390×867, ícone 100 | 4→3 | 93×147→119×154 | 39/27→52/48 | 2→0 |

Fonte host 7,2→10 pt, altura 11→34, sem cortar linhas. Fundo branco do fixture fica RGB(31,34,38), contraste de texto branco superior a 15:1. Em paisagem 867×390 e desktop 1024×768, métricas/textos e fundo permanecem iguais. A prova não cobre modelo/ícone real, arraste, eventos físicos ou carga no Mali.

```sh
tools/kde-rodin-folio-build.sh "$PLASMA_MOBILE_6_8_4" "$OUTPUT_NEW"
python3 tests/kde-rodin-folio-drawer.py "$PLASMA_MOBILE_6_8_4" "$LIBPLASMA_6_8_4" --qml /usr/lib/qt6/bin/qml
# Só no builder ARM64 compatível, sem instalar nada na raiz:
tools/kde-rodin-folio-build.sh "$PLASMA_MOBILE_6_8_4" "$OUTPUT_NEW_2" --build-aarch64
```

O target é `org.kde.plasma.mobile.homescreen.folio`, com QML registrado no CMake, não um overlay solto no filesystem. O futuro CI completo pinado também aplicará o patch. Nenhum novo Actions ou ELF foi produzido nesta rodada.

**Aceite físico:** no mesmo ensaio do #81, abrir Home e a gaveta em retrato, verificar os apps reais e seus ícones, leitura integral dos nomes, toque na label, busca/teclado e tabs, abertura/fechamento de categoria, arraste para a Home e rotação. Sem desinstalar mais nada, sem expor apps de dev ocultos, sem importar HOME pessoal. Registrar captura e ABI da Folio; manter #4 aberta até confirmar o caminho real. Se OpenCode não aparece, primeiro resolver discovery pelo ID realmente instalado na imagem, não criar .desktop fictício.

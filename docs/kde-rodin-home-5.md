# Folio Home inicial: favoritos reais, sem sobrescrever o usuário (#5)

A [captura 01](../visual-qa/plasma-native-20261231/01-home.png) mostra Home vazia. No Plasma Mobile 6.8.4 [31aaf38](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/shell/contents/layout.js) o layout inicial somente cria painéis, wallpaper e atalho. O [FolioSettings](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/containments/homescreens/folio/foliosettings.cpp) usa grupo Folio, favoritos sem valor e páginas sem valor; [PageListModel](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/containments/homescreens/folio/pagelistmodel.cpp) cria página vazia. É configuração faltante de primeiro uso, não escalar toda a tela.

## Entrega

A opção --folio-home do montador **adiciona um overlay textual pequeno ao bundle descartável KDE-Rodin**, válido só se o script no runtime ARM64 tem SHA upstream exato ef178e4c…. Nenhum binário Folio deve ser reconstruído para isto. A verificação do bundle tem pino do resultado; o launcher compara o original antes de vincular o único arquivo. Não altera o perfil base, o pacote existente ou a conta real.
O seed usa o **mesmo inventário curado de apps** que já alimenta MIME e a gaveta. Prioriza navegador real (Firefox se presente), Telegram, VLC e Settings no dock. Se algum não existe, só usa outro papel já encontrado, sem inventar serviços. Os demais descobertos (até oito, OpenCode e outros navegadores primeiro) entram em duas filas de atalhos acima do dock, deixando espaço para wallpaper e edição. O script nativo consulta novamente applicationExists(storageId) e exige o arquivo exato /usr/share/applications/ID, filtra entradas desaparecidas e grava os arrays JSON favorites/pages no formato nativo [FolioApplication](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/containments/homescreens/folio/folioapplication.cpp#L59)/[FolioPageDelegate](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/containments/homescreens/folio/foliodelegate.cpp#L321). A API real de scripting [Applet](https://github.com/KDE/plasma-workspace/blob/v6.8.4/shell/scripting/applet.cpp#L48) escreve grupos em Applet::config(), como Folio lê. Nenhuma importação de HOME de outros agentes, nenhum plugin de relógio fictício. Se o perfil já tem chaves Folio, inclusive arrays explicitamente vazios, ou layout legado, fica intacto. O guard exige HOME e marker privados e somente um desktop Folio.

## Prova offline

```sh
# No comando habitual de assemble, com --kde-rodin-qrc + --target-rootfs:
# acrescentar --folio-home; omitir para manter o bundle anterior sem essa opção.
python3 tests/kde-rodin-home.py "$PLASMA_MOBILE_6_8_4" --kreadconfig /usr/bin/kreadconfig6
# Optional real KF6 storage-ID resolution in a disposable XDG cache:
c++ -std=c++17 -fPIC -I/usr/include/KF6/KService -I/usr/include/KF6/KCoreAddons -I/usr/include/KF6/KConfigCore \
  tests/kde-rodin-home-kf6.cpp -o /tmp/kde-home-query $(pkg-config --cflags --libs Qt6Core Qt6Gui) -lKF6Service
python3 tests/kde-rodin-home.py "$PLASMA_MOBILE_6_8_4" --kreadconfig /usr/bin/kreadconfig6 --kde-query /tmp/kde-home-query
```

Teste passa o seed real em bwrap, compara pino de origem/resultado e recusa upstream diferente, usa KConfig real para decodificar JSON preparado para os IDs Firefox, Google Chrome, Ladybird, Telegram, OpenCode, VLC e Settings. Node executa o próprio layout upstream + fragmento enviado, com a API de scripting emulada: painéis/wallpaper/atalho anteriores, 4 favoritos e 3 atalhos sem duplicata, IDs removidos excluídos, nenhuma escrita em perfis errados/existentes/explicitamente vazios/legados ou múltiplos desktops. Nenhum Exec novo, pacote ou uninstall. Uma revisão independente encontrou um bug real na API Plasma 6.8.4: applicationPath usa QStandardPaths::locate sobre entryPath absoluto, retornando vazio para apps existentes. A checagem foi corrigida para applicationExists com fileExists no caminho exato, e o gate adicional consultou o próprio KService 6.13.0 host: sete IDs reais do fixture encontrados, sete retornos vazios na API antiga, candidato reparado passa. Falsos OpenCode por substring, OnlyShowIn/NotShowIn incompatíveis e TryExec inexistente também não entram no Home nem na gaveta. A descoberta do perfil todo usa os IDs OpenCode exatos e as regras de visibilidade/entrada de lançamento KDE (teste negativo do catálogo). Não é prova de que o script carregou no compositor ARM64; isso é o gate físico.

## Aceite físico junto do #81

Abrir o novo bundle num HOME privado, registrar quais desktop IDs de fato resolveram, conferir dock e atalhos ao abrir Home, lançamento dos apps, editar/remover um favorito e comprovar ausência de ressurgimento na mesma configuração. Conferir a identificação real dos ícones, sem importar HOME pessoal para fabricar OpenCode. Se a inicialização acontecer antes de KService estar pronto, a falta do dock precisa de recibo e ajuste de ordem.

A barra continua com o preset físico 102/56/56/78 já medido; em 3,125× representa 32,64 dp e 17,92 dp laterais. O upstream chama 1,0 de Tiny, 1,25 de Normal. Isso altera a altura dos ícones e texto, não só uma fonte. No próximo boot de prova, validar todos os indicadores e contraste no centro/laterais usando o QRC aprovado do #16; testar Normal via KCM somente se couber com ícones cheios. Não mudar o preset medido ou misturar outro QRC por este patch. Home usa barras transparentes/contraste conforme o tema (#9); app usa barras opacas quando exibindo janela ativa. Medir consistência e toque da navegação real, não forçar aparência ou altura global para compensar a captura antiga.

#5 ainda não encerrada: favoritos iniciais preparados e provados no contrato, não há captura DSI nova, relógio/widget adicional ou medição de contraste real da barra.

# Aplicativos padrão: provar a associação, não escolher pelo nome (#13)

A [captura 42 de Default Apps](../visual-qa/plasma-native-20261231/42-default-apps.png) mostrava Email/Firefox, Calendar/Vim, Text/Vim, diretório/arquivo/Luciole. O seed anterior já tentava negar email/Vim, mas escrevia mimeapps.list a cada chamada, atribuía HTTP/HTTPS/HTML e cinco formatos de vídeo mesmo sem conferir a declaração dos .desktop, e não retirava as associações indevidas de Luciole presentes na auditoria.

**Reproduzido no host com o próprio seed antigo e GIO:** num catálogo controlado de IDs do aparelho, Firefox declarava HTTP, não HTTPS. Mesmo assim GIO apontou Firefox para HTTPS. VLC sem declaração de video/webm virou default WebM. Luciole apareceu como default de diretório, ZIP e PNG; uma preferência explícita anterior foi sobrescrita. São defeitos da geração do perfil, não do player nem do shell.

## Correção

- Apenas aplicativos realmente descobertos pelo inventário curado, com declaração MimeType explícita e TryExec/entrada de lançamento disponível, recebem associações positivas. Browser preferido Firefox apenas nos tipos que declara; outros navegadores declarantes na ordem como fallback. VLC só nos tipos de áudio/vídeo/playlists declarados, e Telegram no URI tg se declarado. Não inventar cliente de email, calendário, arquivo, imagem ou editor. A checagem de Exec não inicia o app ou atesta suporte real de codec.
- Para a primeira sessão privada, Remove Associations só contém IDs descobertos e tipos efetivamente declarados pelos provedores inadequados documentados (browser/mailto, Vim/calendar/plain, Luciole/diretório/arquivo/imagem). Outros aplicativos não recebem essa remoção. Não apaga executável, pacote ou ação explícita; não altera curadoria.
- Se já existe arquivo de preferência genérico, desktop-específico ou legado em HOME do perfil, preserva bytes e não cria outro por cima. A criação é exclusiva e não substitui um arquivo concorrente. Segue a [especificação freedesktop MIME Apps](https://specifications.freedesktop.org/mime-apps/latest/default.html), incluindo [associação removida](https://specifications.freedesktop.org/mime-apps/latest/associations.html).

## Prova resolvers reais offline

Fixture controlado usando IDs do inventário Rodin, executáveis inofensivos, sem ler apps ou HOME real. Rodou seed por bwrap, construiu os caches em tmp, consultou **GIO 2.84.4 e KApplicationTrader do KF6 6.13.0**, este último com KSycoca privado e preferredService real. Ambos apontaram para os mesmos provedores válidos: Firefox HTML/HTTP/PDF, Chrome HTTPS, VLC MP4/MP3, Telegram tg. WebM sem declaração e os seis tipos associados inadequadamente ficaram sem provedor no KF6. Navegador com TryExec inexistente é excluído. Preferências genéricas, KDE específicas e legado permanecem byte-idênticas no teste.

Há uma distinção concreta: xdg-mime 1.2.1, no caminho genérico de consulta do Plasma 6, ainda utiliza mimeinfo.cache para tipos sem default explícito. Mesmo após Removed Associations, ele indicou os IDs antigos de Vim/Luciole e um cliente inexistente para mailto no mesmo fixture. **Não usar esse CLI isolado como prova de aplicação padrão do KDE**, nem inventar uma associação falsa para fazê-lo exibir vazio. A consulta nativa KApplicationTrader retornou ausência corretamente. O teste imprime a divergência como diagnóstico, sem mascarar falhas.

```sh
# Gate básico com o resolver GIO real:
python3 tests/kde-rodin-mime.py
# Gate adicional de KDE, no host de desenvolvimento com headers Qt6/KF6:
c++ -std=c++17 -fPIC   -I/usr/include/KF6/KService -I/usr/include/KF6/KCoreAddons -I/usr/include/KF6/KConfigCore   tests/kde-rodin-mime-kf6.cpp -o /tmp/kde-mime-query   $(pkg-config --cflags --libs Qt6Core Qt6Gui) -lKF6Service
python3 tests/kde-rodin-mime.py --kde-query /tmp/kde-mime-query
```

No próximo ensaio #81, o HOME vazio deve gerar só defaults de aplicativos instalados e com suporte anunciado. Comparar o KCM Apps padrão, a consulta KDE nativa e, como diagnóstico secundário, xdg-mime. Abrir de forma coordenada um tipo de URI web/TG e arquivo de vídeo/áudio realmente suportado; teste de reprodução de VLC permanece questão independente. Categorias sem provedor podem continuar aparecendo no KCM desktop; não esconder categorias nem inventar apps nesta rodada. **No Rodin os defaults efetivos e a UI ainda não foram medidos; #13 não encerrada.**

# Gaveta GNOME-Rodin (#25)

No perfil do telefone, a gaveta, pastas (IDs e categorias) e busca de **aplicativos locais** usam a mesma seleção de navegadores, OpenCode, Telegram e VLC. Um app só aparece se existir e for permitido pelo controle parental. Favoritos também ficam na gaveta; configurar o aparelho e as ações de sessão (por exemplo, bloquear) continuam disponíveis. O filtro visual não desinstala pacotes nem esconde arquivos retornados por outros provedores de busca.

A busca e as listas explícitas das pastas antes escapavam do filtro da grade. Outro efeito: se a filtragem deixasse uma pasta com zero ou um item, o Shell chamava `deleteFolder` e afetava a configuração compartilhada com GNOME comum. Agora a pasta pequena some **apenas da apresentação**; um app restante aparece na grade. Entrar nesta sessão não cria as pastas padrão do desktop nem apaga as existentes. Fora de GNOME-Rodin o comportamento nativo não muda.

O preview que aparece pela metade na captura antiga de 450×1000 é um workspace vizinho: o compositor centralizava sempre o ativo. Apenas na gaveta do monitor primário em classe telefone, se o conjunto de previews cabe com espaços laterais, centralizamos o conjunto **sem encolher os cartões**. Exemplo exercitado no alocador: quatro cartões de 90 com intervalo 12 em 450; o primeiro saía em −24 e agora fica em 27, com a mesma margem no outro extremo. Com muitas janelas que de fato **não cabem**, o carrossel e o gesto continuam disponíveis. Overview normal, saída externa e monitor secundário não sofrem a alteração.

Para reproduzir depois do `apply.sh` no checkout GNOME pinado, rode `node configs/gnome-rodin/tests/probe-launcher.mjs CHECKOUT_PREPARADO`. O teste executa os métodos reais de grade, pastas, pesquisa e alocação com objetos controlados; não escreve dconf. Na próxima sessão física, abrir a gaveta e a pesquisa, checar os apps instalados e comparar o carrossel com 1–4 e várias janelas em uso. A galeria anterior é virtual, não comprova esse patch nem o desenho no DSI.

## Regressão de preferências: duplicatas entre pastas

A deduplicação visual anterior chamava `BaseAppView.removeItemById`, que invoca
`FolderView._saveCurrentLayout` mesmo só abrindo a gaveta. Duas pastas com
Firefox em comum e um app ocultado pelo perfil causavam a perda dos IDs
preexistentes na segunda pasta. Em pasta de categoria ainda incluía os IDs
ocultos em `excluded-apps`. A nova chamada remove a duplicata **somente dos
atores** ao projetar a gaveta Rodin, sem gravar o layout persistente. O GNOME
comum mantém a rotina original. Esta correção é da atualização passiva; não
fornece namespaces de preferências independentes para edições voluntárias.

Execute também `node configs/gnome-rodin/tests/probe-folder-settings.mjs CHECKOUT_PREPARADO`
com `gsettings` e os schemas GNOME de app-folders disponíveis. O ensaio usa
os métodos JS reais, um armazenamento GSettings keyfile temporário e duas
atualizações da grade; verifica que a duplicata não aparece, todos os bytes
das preferências continuam idênticos e o GNOME comum ainda deduplica como
upstream. Antes do fix, a lista persistida perdia Firefox e o aplicativo
ocultado, que ainda entravam nas exclusões da categoria. Não consulta nem
grava o dconf do operador.

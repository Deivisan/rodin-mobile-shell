# Niri-Rodin · colunas em vez de cartões empilhados

Perfil experimental do Niri; não usa a sessão Noctalia. A ideia é deixar **uma janela por largura**, com colunas adjacentes e um botão **Visão** ao alcance do polegar. Na Visão, o Niri aceita rolar com um dedo e segurar para mover uma janela. Os swipes de três/quatro dedos do touchpad **não são** um sistema de gestos globais do touchscreen.

| Na tela | O que realmente faz |
|---|---|
| Relógio e nome da sessão, nas laterais superiores | Waybar layer-shell; o centro fica livre. Não afirma rede, bateria ou carga sem o fornecedor da sessão. |
| **‹ · Apps · Visão · Tecl. · ›** na barra inferior | IPC do próprio Niri alterna colunas e Overview; Apps oferece somente IDs permitidos presentes/visíveis. Não remove programas nem muda menus de outro shell. |
| **Tecl. / Ocultar / —** | Squeekboard pela propriedade booleana e pelo método do barramento privado. Indisponível não vira “fechado” e não emite comando. Sem tela/Wayland → digitação não confirmada. |
| Janela de largura inteira por padrão | KDL escolhe uma coluna de largura 1, gaps de 6 unidades e anel azul. O compositor mantém split opcional, sem forçar o tamanho de dialogs. |

**Perfil do POCO**: a projeção vem do [contrato de placa](../../docs/adaptacao-hardware-rodin.md), não de uma câmera medida. Apenas um DSI conectado, board `xiaomi,rodin`, modo nativo 1220×2712 anunciado e lançamento sem compositor pai recebem a preferência de escala 3,125. A barra confirma ainda o modo **atual** pelo IPC e o viewport lógico. No retrato 390×868 a exclusão é [182,0,208,33] e a barra mede 44 unidades, sem conteúdo no centro. A 1× o teste reserva 102 de altura para que uma janela não invada a câmera. Em saída virtual/externa, múltiplas ou rotacionadas, não se projeta o recorte; orientação automática e reposicionamento ao rotacionar em sessão já iniciada não foram implementados. O fundo da barra pode passar por trás da lente; nenhum indicador é intencionalmente desenhado ali.

## Fontes e prova reproduzível

* [Niri v26.12](https://github.com/niri-wm/niri/releases/tag/v26.12), commit `916ab0abcf2f5cb1021fd9c8e10689c01908aa54`, GPL-3.0-or-later. [Overview com touchscreen vs touchpad](https://github.com/niri-wm/niri/blob/916ab0abcf2f5cb1021fd9c8e10689c01908aa54/docs/wiki/Overview.md). A [criação dos managers](https://github.com/niri-wm/niri/blob/916ab0abcf2f5cb1021fd9c8e10689c01908aa54/src/niri.rs) inclui input-method, text-input e virtual-keyboard para clientes permitidos.
* Pacotes **oficiais ALARM aarch64**, não AppImages de PC, verificados contra o SHA-256 do catálogo `extra` em 31/12/2026. [Niri 26.12-1](https://archlinuxarm.org/packages/aarch64/niri): `5b30122b41dc4f13d7cc9ca2643556789fef276ef55ad80b5f0f595491aeb4ca`; [Waybar 0.16.0-3](https://archlinuxarm.org/packages/aarch64/waybar): `5054ef4eae5ddd0995a4ab5cc57527a896f0ad026a478c89879afe855cbd5f4d`; [Squeekboard 1.43.1-6](https://archlinuxarm.org/packages/aarch64/squeekboard): `e7474f6363b9bca89ac317263ba53d4d31fda763c630aada9dde7087916c20a9`. [Fuzzel](https://archlinuxarm.org/packages/aarch64/fuzzel) é a lista de Apps.
* Probe rápido: executado o **ELF AArch64 de Niri** (SHA `c01307410dbd4742502b73b095dc3e573828d705371cd7bf5799b5879459eca8`) em qemu-aarch64 user com loader e bibliotecas do ALARM em um diretório isolado. Tanto o KDL genérico quanto o recheio nativo de DSI passaram em `niri validate --config`; uma ação inexistente foi recusada. Waybar e Squeekboard foram inspecionados como ELF AArch64, **não renderizados** por esse teste. Não confundir isso com wl_surface mapeada, DSI, GPU ou toque.
* `python3 -B -m unittest discover -s . -p test_profile.py` cobre as rotas de toque e estado indisponível, identidade da placa, saída/escala, isolamento do barramento e a fonte dos aplicativos. Não depende de serviço do aparelho.

## Instalar e sair (opt-in; não habilita login automático)

No checkout desta branch, em **rootfs ALARM de laboratório**, faça `makepkg` neste diretório com as dependências declaradas. Confira a transação antes de instalar: não substituir o fornecedor Mesa-kbase/GLVND da coorte com Mesa do repositório. O pacote só fornece a sessão `Niri-Rodin` e seus arquivos, sem serviço ativo, alteração de greeter ou mudança de slot.

Primeiro lançamento: em sessão de teste existente, `niri-rodin --nested`. Usa um barramento D-Bus separado e não importa o ambiente no systemd do operador. Não rodar como root. Feche a janela aninhada ou use **Super+Shift+E** e confirme para sair. Depois saia normalmente da sessão de laboratório antes de escolher Niri-Rodin no greeter; não tentar ocupar a DSI em paralelo com Umbriel/Phosh/KWin. Retorne selecionando o ambiente anterior. Este perfil não implementa bloqueio/autenticação de sessão nem substitui o shell para uso diário.

**Um teste físico para #113:** registre compositor filho/pai, saída e escala em `niri msg -j outputs`; toque **Apps** e abra dois permitidos via .desktop (exigir as duas janelas em `niri msg -j windows`); em **Visão**, deslize com um dedo, segure e mova a janela, e volte por toque; abra e feche o teclado em campo real, digite e confira ç/apaga sem perder o foco; confira o recorte e as duas barras no DSI; volte ao ambiente anterior. Provar captura de quadro Mali/latência por medição separada. Nenhum desses critérios físicos é inferido da validação do arquivo.

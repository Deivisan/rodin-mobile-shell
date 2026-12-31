# Rodin: tema claro/escuro e barras, sem adivinhar preferências (#9)

A [captura 31](../visual-qa/plasma-native-20261231/31-light-settings.png) demonstra aplicativo claro contra barras escuras. O nome selecionado também está cortado. Ela não registra configuração efetiva de tema nem comprova se as barras estavam opacas.

Dois mecanismos independentes, conferidos na fonte pinada:

- [LibPlasma 6.8.4](https://github.com/KDE/libplasma/blob/3e0d12038f6e78a8f5f7cefeb1b1a7e5bd969f0c/src/plasma/private/theme_p.cpp#L374) lê o arquivo `colors` do tema nomeado quando presente; se ausente usa as cores globais. `default` (Breeze adaptativo) não instala um arquivo de cores; `breeze-dark` e `breeze-light` instalam seus próprios. O look-and-feel móvel upstream já usa o adaptativo. Em um perfil com `BreezeLight` em kdeglobals e `breeze-dark` em plasmarc, a combinação fixa explícita permite superfícies de aplicação claras e shell escura. Isso pode ser escolha deliberada do usuário, não uma falha. Não forçar `org.kde.breeze.desktop` porque isso pode substituir as definições do shell Mobile.
- [StatusPanel](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/containments/panel/qml/StatusPanel.qml#L72) e [taskpanel](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/containments/taskpanel/qml/main.qml#L124) tornam as barras transparentes com conteúdo complementar em Home. A captura mostra Settings sem ocupar a área útil, em conjunto com a questão #3: wallpaper/launcher escuros podem ficar atrás da barra. O esperado para Home e bloqueio é preservar contraste, não forçar fundo branco.

## O que mudou

O perfil descartável KDE-Rodin agora registra antes do shell se o tema efetivo é adaptativo, Breeze fixo igual/diferente, customizado (preservado) ou desconhecido. Lê os valores efetivos pelo **KConfig**, não regex em arquivos que ignoraria camadas/imutabilidade. No modo normal **não há alteração**; não registra nomes customizados. Se o operador quiser expressamente sincronizar um par Breeze fixo, misturado ou não, rodar uma nova sessão privada com `RODIN_THEME_FOLLOW_BREEZE=1`: converte somente o nome do tema shell para `default`, após comprovar que o arquivo de metadados existe e que não há colors fixo no default. Não muda esquema do app, LookAndFeel, wallpaper, shell, tema customizado ou HOME real. Recusa imutável/tema default não-adaptativo, caminho fora do lab e cópia com symlink. Usa o mesmo entrypoint do launcher, antes de plasmashell, não reinicia a sessão real.

**Medido:** teste portátil via bwrap + ferramentas KConfig 6.13.0 reais, em perfil descartável, com as cores originais do LibPlasma pinado. Diferencia app claro/shell escura, modo read-only byte-idêntico, opt-in para default, acompanhamento de estado claro/escuro, idempotência; configurações adicionais preservadas, recusas customizado/imutável/default não-adaptativo/symlink/fora da scope. Não renderiza o shell nesta medição.

```sh
python3 tests/kde-rodin-theme.py /usr/bin "$LIBPLASMA_6_8_4_CHECKOUT"
```

## Prova física integrada à rodada Settings/Navigation

1. Na mesma sessão KDE-Rodin com #3 e #59: abrir Settings maximizado, registrar app ID, janela e área útil, assegurar que a barra está opaca (não usar Home transparente como referência). Ler `Theme/name` e `ColorScheme`, incluindo a classificação real do perfil e shell Mobile.
2. Trocar cores Breeze Light → Dark → Light nas Configurações, sem alterar o tema global e sem reiniciar aparelho. Capturar a mesma página e as duas barras em cada estado. Verificar leitura do esquema pelo KConfig, mudança de cores da janela e das barras opacas, legibilidade do texto, relógio e ícones; abrir Home e conferir contraste por cima do wallpaper separadamente.
3. Se `split-fixed-breeze` foi medido e a opção de tema adaptativo for desejada, repetir em um novo HOME de laboratório com opt-in. Se `adaptive-configured` já estava ativo e barras opacas não mudarem com o esquema, investigar a notificação de paleta no compositor, não trocar automaticamente LookAndFeel nem apontar cores de apps fixas.
4. Conferir se o nome selecionado cabe no próprio KCM Colors; o patch de controles Settings #59 não alterou esse grid desktop. Se falhar, registrar como lacuna separada.

Não há prova de renderização física, de qual dos dois mecanismos explica a captura 31, nem correção do grid Colors nesta rodada. O #9 continua aberto. Nenhuma configuração pessoal foi tocada.

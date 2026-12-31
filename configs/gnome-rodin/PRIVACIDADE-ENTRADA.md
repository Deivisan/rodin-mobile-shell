# Leitura passiva da entrada de áudio

Relacionada à #23. O shade móvel da sessão GNOME-Rodin mostra o que o mixer da sessão consegue observar **sem abrir o microfone**, usar o portal de permissão, chamar um gravador ou listar clientes. A linha somente informa, não é botão de bloqueio. O slider upstream continua disponível quando existir um fluxo que o GNOME considere captura.

| Indicação | Significado |
|---|---|
| Mixer indisponível | O Gvc não está READY. A fonte antiga é solta mesmo se chegar um evento atrasado da conexão anterior. |
| Sem fonte padrão | O mixer está pronto, mas não informa uma entrada padrão. |
| Sem captura observada | Há entrada padrão, sem fluxo que satisfaça o classificador da sessão. **Não** significa “microfone bloqueado” nem ausência garantida de capturas diretas. |
| Fluxo observado | O classificador existente viu fonte RUNNING e ao menos um cliente de captura, excluindo o medidor do controle de áudio. Não prova áudio inteligível, que a fonte seja um microfone físico ou que o cliente tenha obtido permissão global. |

A linha não aparece no bloqueio/greeter, no GNOME normal nem no tamanho de desktop. A janela original Privacidade do Control Center, o portal, a câmera e o microfone físico não foram alterados. Ausência de UCM/rota do microfone continua uma falha de integração distinta.

Para reproduzir offline: a partir do Shell fixado pelo perfil, execute o `apply.sh` num checkout descartável e rode `node configs/gnome-rodin/tests/probe-input-status.mjs CAMINHO_DO_SHELL`. O teste invoca o construtor, callbacks e classificador reais com serviços em memória. O mesmo teste com `--baseline` no checkpoint anterior demonstra que a fonte antiga continuava visível após falha do mixer. A tradução pt-BR está no catálogo compilável do Shell. No POCO, registrar primeiro o que a sessão já expõe: abrir o shade e fechar sem iniciar gravação; comprovar captura física é outro teste, não um efeito deste indicador.

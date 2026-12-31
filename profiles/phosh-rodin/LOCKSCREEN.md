# #28: tela bloqueada do Phosh-Rodin

O perfil privado usa `org.gnome.desktop.notifications show-in-lock-screen=false`.
O [Phosh 0.59 fixado](https://gitlab.gnome.org/World/Phosh/phosh/-/blob/d587ead710b22c3f318df60ac457f44684ae0493/src/lockscreen.c#L841-861) consulta esse valor para decidir se **a lista de notificações comuns** aparece no bloqueio. Isto é um default, não política forçada nem censor de chamadas recebidas, controles de mídia ou plugins. Alertas na sessão desbloqueada continuam habilitados conforme as preferências pessoais. Não apagar notificações nem desativar todos os banners para esconder o texto no bloqueio.

Há três aceites distintos:

1. **Pacote/host:** compilar a base dconf do perfil e ler o valor com o mesmo schema/cliente que o Phosh usa. O gate `tests/profile.py` faz isso com perfil descartável. O default é `false`; não sobrescreve uma escolha explícita do usuário.
2. **Sessão real / privacidade:** enviar uma notificação de texto fictício numa conta de teste, confirmar que aparece com a sessão aberta, bloquear, repetir com a sessão bloqueada e verificar que o conteúdo não aparece na lista. Após desbloquear, a notificação deve estar disponível. Não gravar notificações pessoais. **Pendente no Rodin.**
3. **Autenticação:** lock-enabled e require-unlock ligados **não provam** que PAM autenticou. Em conta descartável com a política do sistema: deslizar não deve desbloquear; testar uma tentativa incorreta conforme política local, depois a credencial válida e o retorno à sessão original. Não registrar PIN, não alterar PAM, não trocar o serviço por mock. **Pendente com operador; a captura virtual anterior não atende.**

Não executar estes testes na conta que está em uso por outro shell.

# Um boot, uma sessão de aceite GNOME-Rodin

O gate **não** inicia o compositor, captura imagens, abre microfone/câmera, trava a tela ou muda configuração. Ele associa uma rodada supervisionada ao pacote certo, ao compositor ativo e ao DSI. Fatos automáticos e observações humanas ficam separados. Reutiliza o produtor .166, o monitor do Mutter e a inventariação de payload, sem repetir a [galeria virtual e seus SHA/recibos](https://github.com/Deivisan/rodin-mobile-shell/tree/8f8a349e9a86c66880659625262fe0ec042e03ed/docs/assets/gnome-mobile-51-native). Um PASS virtual anterior não substitui esta rodada.

**Entrada e retorno.** Usar GNOME-Rodin instalado em **snapshot/overlay de teste**, com o login original preservado. Iniciar uma sessão de teste separada pelo seletor já disponível; nunca extrair o tar sobre o sistema ativo, habilitar outro display manager, forçar encerramento de compositor, mudar slots/firmware ou apagar dados. Anotar antes qual sessão voltar a selecionar. Testar logout e retorno normal antes de tentar o bloqueio. Sem método já confirmado de retorno, operador com credenciais e GDM, deixar **lock não testado**; não improvisar senha/PAM. Sem sessão local própria ou com o seat ocupado, adiar; não derrubar a sessão paralela. Manter as condições térmicas aprovadas da bancada; um único boot não exige repetir a galeria.

1. **Na máquina de build**, criar a referência do tar ARM64 realmente selecionado. Conferir o SHA do tar na origem, guardar o JSON e transferi-lo com o candidato. O pacote de [build 5](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52924494059) é a base anterior: a falta dos três arquivos BMS gera saída 3, como esperado. Não usar como prova do candidato novo.

   ```sh
   python3 session-gate.py fingerprint GNOME-Rodin-aarch64-alarm.tar.zst > referencia.json
   ```

2. **Em um terminal da própria sessão de teste**, como usuário e sem sudo: `/usr/bin/python3 session-gate.py capture referencia.json > antes.json`. Usa Gio/PyGObject para ler o dono D-Bus do Mutter; verifica os hashes do binário atual, libshell com JS incorporado, libmutter, OSK e arquivos do perfil contra o tar. Os inodes das bibliotecas têm de ser os realmente mapeados no processo. Requer DSI interno primário único em 1220×2712 retrato, escala atual anunciada pelo modo (1–5), geometria lógica coerente, seat0 Wayland local ativo **com ambos os PIDs** (cliente e dono de DisplayConfig) vinculados à mesma sessão logind e host .166 confirmado pelo produtor comum. Uma unidade de usuário sem vínculo de sessão por PID fica não comprovada; só pertencer ao mesmo UID não basta. Os recibos v1 não são aceitos como v2. Não registra número de série, usuário, janelas ou lista de arquivos pessoais. Um GResource no disco não prova a sua renderização. Ausência de permissão em `/proc`, sessão logind não rastreável, Meta-0, coorte divergente ou compositor diferente NÃO é PASS; não 'resolver' com sudo.

3. **Na mesma sessão**, coletar somente o que muda a decisão:

   | Chave | Evidência de aceite no aparelho |
   |---|---|
   | `home-and-grid` | Antes de abrir o terminal da coleta, observar o **primeiro login sem janelas**, sem gesto: a gaveta deve nascer visível com os apps instalados, não uma prévia vazia. Registrar esse instante para a mesma sessão. Com janelas já restauradas espera-se o seletor de janelas, não a gaveta forçada. Voltar à Home e usar a busca, sem fixtures. Abrir e voltar de um deles. Em gaveta com poucos previews, ambos os extremos visíveis quando toda a faixa couber; com muitos, swipe alcança o último. |
   | `osk-text-in-gtk-and-terminal` | Tocar fisicamente um campo vazio de teste GTK e digitar **ação, Ç.**; confirmar o texto no destino, não só a tecla desenhada. No terminal limpo confirmar ç/Ç, Tab e setas sem executar comando de alteração. |
   | `qs-and-bms` | Abrir e fechar o shade por gesto, confirmar que responde. Conferir também a linha passiva de entrada de áudio: backend ausente ≠ sem fluxo observado ≠ permissão para gravar. Não abrir o microfone para provocar a linha. Se o UPower existe, não duplicar a bateria; sem UPower, comparar “BMS: …%” com `bms_reference` no mesmo instante. Sem leitura qualificável: resultado **parcial/não testado**, não 0% nem “carregando”. |
   | `panel-light-dark` | Em claro e escuro, olhar no vidro o relógio/indicadores, título do app e campo de busca; nada encoberto pela câmera. Voltar à preferência inicial. Duas capturas limpas e observação óptica em vez de círculos estimados. |
   | `physical-touch` | Gestos com o dedo para abrir/voltar e alternar uma janela genuína. Para incluir #21, formar split real de dois clientes redimensionáveis, arrastar e soltar a divisória nos dois sentidos. Confirmar os dois tamanhos e que as duas janelas continuam no mesmo workspace após soltar. Sem esse registro, não declarar #21 aceita. Não confundir mouse/toque injetado com touch físico. |
   | `lock-and-return` | Somente quando o retorno já é conhecido: iniciar a captura final abaixo; o operador solicita lock por UI e desbloqueia normalmente em até 60 s. Ver barreira real, retornar à mesma sessão. Não registrar PIN, conversa pessoal ou tela de credenciais. |

4. Captura final: `/usr/bin/python3 session-gate.py capture referencia.json --observe-lock 60 > depois.json`. **Só observa**, e apenas em seat elegível com GDM. Caso não seja testar lock, omita a opção. `LockedHint` falso→verdadeiro→falso, sozinho, não prova PAM: para aceitar lock exige também observação do operador. Se voltar a outro compositor, fizer logout ou perder a sessão, os recibos não são combináveis; não reeditar o JSON.

5. Revisar em até uma hora da captura inicial. Para cada caso exercitado, guardar separadamente evidência sanitizada (imagem sem informações pessoais ou nota objetiva do operador, sem segredos); passar seu SHA-256. O gate **registra os hashes fornecidos**, não envia/inspeciona fotos nem transforma relato em teste automático. Omitir o que não foi testado:

   ```sh
   python3 session-gate.py review antes.json depois.json \
      --mark "osk-text-in-gtk-and-terminal:pass:$(sha256sum osk-limpo.txt | cut -d' ' -f1)" \
      > aceite.json
   ```

   `OPERATOR_PASS`, `OPERATOR_FAIL`, `NOT_TESTED` são distintos. Saída 0 no **capture** significa *sessão elegível*, não UI aprovada. Saída 0 no **review** exige os seis casos confirmados; saída 3 indica parcial/não elegível; 2 indica erro ou referência inválida. Sem dados do aparelho, nenhum PASS.

**Se o seletor de fundos/acento de #26 ainda estiver estranho:** o tar ARM64 histórico e o perfil novo trazem o catálogo e o SVG real; o gate também verifica os dois. No painel Aparência, comparar miniatura e fundo aplicado. Consultar `gsettings get org.gnome.desktop.background picture-uri` (e `picture-uri-dark`) na mesma sessão; a URI do usuário pode divergir intencionalmente da do catálogo. Se a miniatura continuar ausente com o arquivo legível, investigar o leitor do catálogo e a decodificação do SVG no Control Center, não a GPU ou “arquivo faltando” por suposição. Para o acento, verificar `gsettings get org.gnome.desktop.interface accent-color` ao mesmo tempo que uma seleção ou um widget ativo de Files e um controle ativo do Shell: o fundo e uma área neutra não têm por que mudar de cor. Não mudar preferências para simular PASS. Seguir com o #26 aberto sem a observação real.

**Rollback:** encerrar apenas a sessão de teste pela ação normal, selecionar novamente a sessão original e verificar que reapareceu intacta. Manter o snapshot anterior até confirmar retorno, não fazer reinstalação/reboot para “limpar”. Se o caminho de retorno deixar de estar disponível, parar o ensaio e manter o acesso que restou.

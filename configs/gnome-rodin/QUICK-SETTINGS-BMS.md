# Rodin: bateria no painel rápido sem UPower (#22)

No perfil **GNOME-Rodin**, ao abrir o painel rápido, se o item nativo do UPower não estiver visível, o Shell pode mostrar **BMS: 47%** (exemplo). É texto de leitura, não um botão; não indica carregamento, saúde ou autonomia. Zero medido aparece como 0%; indisponível **não** vira 0%.

A receita inclui apenas os três arquivos necessários do [produtor comum](https://github.com/Deivisan/rodin-mobile-shell/tree/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin), com SHA-256 conferido. Busca os objetos no clone durante o build; um clone raso pode baixar os três arquivos pinados (~51 KiB). O pacote grava sob `/usr/share/gnome-rodin/host-capabilities`, sem colidir com os arquivos de outras sessões. **Não há download na sessão nem um novo serviço.** O Shell pede apenas `--only power.battery_level --cards`; a política comum verifica o host, a coorte e o valor de `power_supply:bms/capacity`.

Sessão virtual sem a identidade da raiz física ou serviço ausente não cria telemetria. Um painel virtual na própria raiz física correta pode exibir o valor **do host**, nunca como prova de scanout. Amostragem em segundo plano só enquanto o menu estiver visível, sem UPower ativo ali; fecha o processo em 1,5 s se travar. Fecha, trava a tela, suspende ou reaparece o item do UPower: cancela a leitura, apaga o rótulo e ignora callbacks atrasados. O painel nativo do GNOME não é alterado nas demais sessões.

**O que foi exercitado:** etapa `apply.sh` sobre mobile-51 no SHA da receita; execução real do produtor do pacote no PC de build retornando `items: []`; `node configs/gnome-rodin/tests/probe-readout.mjs` exercita o ciclo do adaptador com atores/processos simulados (0, 85, 100, ausência, duplicação, expiração, erro, bloqueio, suspensão, fechar e reabrir).

**Pendente no Rodin:** na sessão GNOME-Rodin empacotada, comparar o rótulo e a saída do produtor no mesmo boot, sem tocar em alimentação. Conferir abertura/fechamento e ausência de duplicação com UPower; registrar em screenshot para #22. Wi-Fi/BT/modem, lanterna, volume/brilho e estado de carga não foram habilitados por este patch.

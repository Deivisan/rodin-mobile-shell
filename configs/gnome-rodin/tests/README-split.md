# #21: redimensionamento da divisória

O screenshot 36 da galeria é Overview; o 37 mostra duas janelas, não a persistência de um resize. O Shell do checkpoint já pede o grab do Mutter para a borda correta, **mas exige um par recíproco**. No [Mutter mobile de2880b](https://gitlab.gnome.org/World/MobileShell/mutter-mobile/-/tree/de2880b1d52ed13ab6db3492738be6cb8d3ca683), o detector de parceiros de fato reconhecia TOP/BOTTOM como candidatos e então testava a distância usando **X/largura**. Duas janelas perfeitamente empilhadas eram descartadas. A fração da divisória e os limites de tamanho mínimo dos dois clientes também só eram atualizados para LEFT/RIGHT. No fim do arraste, o encaixe por frações aplicava o caminho genérico em retrato.

O patch do Mutter é aplicado **só ao pacote GNOME-Rodin** sobre o commit acima. Ele usa a fração já existente no eixo do par (não introduz novo campo/ABI), compara arestas em Y para cima/baixo, respeita mínimos dos dois clientes e usa os mesmos presets de encaixe em retrato e paisagem. Não sintetiza eventos, inventa split por coordenadas nem altera o limiar global de gestos.

**Reprodução offline:** em checkout descartável do Mutter no pino (não na máquina rodando o shell):

```sh
p=/caminho/do/rodin-mobile-shell/configs/gnome-rodin
python3 "$p/tests/probe-mutter-split.py" "$PWD" --baseline
git apply --check "$p/patch/mutter-portrait-split.patch"
git apply "$p/patch/mutter-portrait-split.patch"
python3 "$p/tests/probe-mutter-split.py" "$PWD"
```

O teste compila com UBSan **seis funções C do pin**, isoladas com janela, stack e workarea em memória. Em um exemplo com altura útil 800, mover a metade superior de 400 para 510 deixava a fração em 0,5 antes. Agora a segunda metade recebe 290, as duas cabem e o limite respeita o mínimo e as bordas de cada cliente. Checa também ambas as ordens de empilhamento, workarea deslocado, janela minimizada, outro monitor/workspace, distância e paisagem. Não testa a entrega real de eventos via libinput, o frame seguinte da GPU, ou a sessão inteira. Não substitui build ARM64.

**No próximo boot de teste**, usar duas janelas redimensionáveis genuínas e o pacote recompilado (não substituir o Mutter da sessão ativa). Segurar a zona central da divisória com o dedo, mover e soltar para ambos os lados, conferir que ambas continuam no mesmo workspace, abrir e voltar ao Overview. Repetir em paisagem quando disponível. Usar o rollback de sessão documentado no PR de integração #82. Sem essa observação, #21 fica aberta.

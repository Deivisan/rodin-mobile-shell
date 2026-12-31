# Um teste de vídeo **e** áudio para o Rodin

O clipe anterior do VLC é mudo. Para o gate de áudio da [issue #45](https://github.com/Deivisan/rodin-mobile-shell/issues/45), abra o [MP4 de 4 segundos](rodin-av-pulse.mp4) no **VLC Qt**: a cada 1, 2 e 3 s aparece um pequeno retângulo azul acompanhado de um pulso discreto de 800 Hz. Fundo escuro estável, sem lampejo de tela cheia. Sem fala, música, dados pessoais ou mídia externa. O fonte [pulse.py](pulse.py) faz a síntese local, H.264 baseline 640×360 a 30 fps e AAC-LC mono 48 kHz; requer FFmpeg/ffprobe e libx264.

| Medida no arquivo, decodificado por FFmpeg na bancada x86 | Resultado |
|---|---|
| SHA-256 do MP4 | `2626d1d4716911513dc87e92ec813d2b2a0024d352e5b0d16b15a40a701e03fb` |
| Quadros / início de cada marca (base 0) | 120 / 30, 60, 90 |
| Início audível estimado por limiar RMS de 5 ms | 1010, 2010, 3010 ms |
| Diferença para marca visual; pico digital | +10 ms em cada marca; −34 dBFS |

**O que não foi medido:** relógio do compositor, DSI, saída analógica, latência acústica, Bluetooth, PipeWire/ALSA do aparelho e aceleração de vídeo. Os 10 ms vêm da rampa e do método de análise do **arquivo**, não são latência da DAC do POCO.

```sh
python3 pulse.py inspect rodin-av-pulse.mp4    # não abre saída de som nem tela
python3 test-pulse.py -v                       # refuta áudio silenciado ou atrasado 250 ms
python3 pulse.py build ./novo.mp4              # opcional; não sobrescreve arquivos
```

A variante recompilada deve passar no mesmo critério de quadro/pulso; não se promete SHA idêntico entre versões de codecs. O original materializado tem o hash acima. Para testar o desktop físico, use apenas uma **saída já validada pelo projeto** e o volume que o operador já usa. Não ative amplificador, mixer nem rota desconhecida para este teste. Abra o arquivo pelo menu VLC-Rodin, observe os três marcadores no painel, confirme se o som sai no destino selecionado; registre separadamente imagem, áudio e controle de pausa/retomada. Sem saída previamente validada, registre áudio físico como **não testado**. Em captura PipeWire de monitor, marque **monitor do servidor**, não som ouvido no aparelho. Uma screenshot sozinha não prova nenhum canal de áudio.

# #16 · O drawer recompilado: o que já se pode testar

O [run já concluído](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52924837511) produziu o ELF arm64 e os QML da segunda rodada, incluindo labels, targets e o recorte condicionado a DSI interna. SHA do ZIP, tar e sete arquivos estão em `configs/plasma-rodin-profile/profile.lock.json`. O [recibo de leitura dos dois artefatos](../visual-qa/plasma-native-20261231/kde-rodin-handset-qrc-ci2.json) compara com o [run anterior](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52900380417). Mesmo DT_NEEDED e exports não bastam: surgiu **uma importação forte adicional, QUrl::toString (@Qt_6)**. O PASS das 480 referências do plugin anterior não vale para as 481 do novo.

No diretório onde o tar do run novo foi extraído (contém `usr/`):

```sh
python3 tools/plasma-actiondrawer-abi.py --candidate-only "$CANDIDATO"
python3 tests/kde-rodin-handset-qrc-artifacts.py "$CANDIDATO_ANTERIOR" "$CANDIDATO"
# Precisa do /usr real preparado no build host, não do tar parcial do plugin:
python3 tools/plasma-actiondrawer-abi.py --handset "$BASELINE_ROOT" "$CANDIDATO"
```

Somente depois da checagem ABI íntegra o assembler aceita `--kde-rodin-qrc "$CANDIDATO" --handset-qrc --target-rootfs "$BASELINE_ROOT"` (além das opções habituais). O próprio assembler repete a admissão para vincular o recibo ao pacote, e o launcher monta os sete arquivos individualmente. Não substitui a pasta do módulo nem esconde os subplugins. A variante antiga continua com quatro arquivos; sem opt-in não muda.

**Aceite físico pendente:** conferir foco da saída interna, ELF mapeado, abrir e expandir a cortina por toque, verificar ícones e nomes, densidade e recorte central. Três quadros brancos ou idênticos **não** são aprovação. Esse passo não foi repetido no POCO nesta rodada; o alvo não foi modificado.

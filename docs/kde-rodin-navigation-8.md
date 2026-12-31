# Navigation: tutorial visível sem efeito dependente de shader (#8)

A [captura 04 da galeria](../visual-qa/plasma-native-20261231/04-navigation.png) tem o carrossel e a legenda, mas nenhum desenho. No upstream Plasma Mobile v6.8.4 ([31aaf38](https://github.com/KDE/plasma-mobile/tree/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/kcms/navigation/ui)), **as três ilustrações já existem** em `images/`, todas de Tyson Tan sob CC-BY-SA-4.0. Não é preciso substituir a arte. O `ListView` é inteiro posto em uma layer com `OpacityMask` para ornamentar as bordas. O [renderer software do Qt Quick](https://doc.qt.io/qt-6/qtquick-visualcanvas-adaptations-software.html#shader-effects) não desenha shaders.

**Reprodução concreta no host, não diagnóstico conclusivo do DSI:** Qt Quick 6.8.2, software, Fusion, mesmos QML da ilustração e PNGs upstream, viewport extraído da página real, estado de navegação e dimensões simulados. A captura da área central no original tinha zero pixels diferentes do fundo em todos os dez ensaios. A mudança retira somente a máscara, deixa `clip: true`, os controles/gestos/tutoriais e animações upstream, sem shader para esconder a cena. Em 390×867, a área central teve 17.614–20.656 pixels visíveis nos três slides, em cada modo de botões/gestos (127–155 cores distintas). Primeiro slide passou também nos dois modos a 444×986 e 867×390. Os seis hashes dos PNGs e suas licenças são idênticos antes/depois. [Recibo](../visual-qa/plasma-native-20261231/navigation-raster-host.json).

A cena original não fica vazia por ausência dos PNGs **nesta reprodução**; isso não demonstra, por si só, que o pacote instalado no telefone contém todos os assets nem que o defeito físico usa o mesmo renderer. Não se altera navegação real, modo/escala global ou a configuração de energia. A transição mantém um recorte simples das páginas adjacentes, em vez do desvanecimento por shader.

## Construção futura e prova física, sem reinstalar Plasma todo

```sh
# Exporta o commit exato, aplica patch sem fuzz, verifica imagem/licença.
tools/kde-rodin-navigation-build.sh "$PLASMA_MOBILE_CHECKOUT" "$OUTPUT_NEW"
# Qt 6, Qt5Compat GraphicalEffects (para reproduzir o original), Kirigami,
# Qt Quick Controls/Layouts, Pillow; a execução usa diretório temporário.
python3 tests/kde-rodin-navigation-render.py "$PLASMA_MOBILE_CHECKOUT" --qml /usr/lib/qt6/bin/qml
# Apenas para builder ARM64 com toolchain e dependências correspondentes:
tools/kde-rodin-navigation-build.sh "$PLASMA_MOBILE_CHECKOUT" "$OUTPUT_NEW_2" --build-aarch64
```

O build opcional limita-se ao target `kcm_navigation` e seu install em DESTDIR privado. As licenças upstream seguem com os artefatos. O próximo CI completo pinado também aplicará a mudança, mas outros commits upstream ficam intocados. Nenhum Actions foi disparado por este trabalho.

Aceite em uma sessão coordenada com #3/#16/#59: validar o plugin construído e seu fechamento ABI no runtime do aparelho; abrir Navigation sem tocar na configuração global, percorrer os três slides em botões e gestos e verificar as imagens e a animação em 1220×2712. Capturar telas identificadas e procurar erros reais de asset/import/shader. Registrar renderizador efetivo. Em caso de falha de shader distinta, manter a rota de clipping; se aparecerem PNGs realmente ausentes, verificar os recursos do KCM em vez de trocar imagens aleatoriamente. **O #8 continua aberto até prova física.**

# Benchmark Android nativo × Waydroid — mesmo APK, replay fixo

**Estado: APK e replay verificados no PC; execução NOT_TESTED.** O Android
em Waydroid ainda não iniciou no Rodin. Não foram medidos FPS, RAM, clocks,
tempo de GPU, compatibilidade de app ou temperatura. Não iniciar carga
física durante o trabalho de drivers nem antes de validar a proteção térmica.

## Carga real, aberta e reprodutível

[SuperTuxKart 1.5](https://github.com/supertuxkart/stk-code/releases/tag/1.5)
(GPL; licenças de assets por arquivo), versão oficial de 20/10/2025,
é jogo 3D ARM64 com benchmark de replay integrado. O
[manifesto fixado](../visual-qa/waydroid-stk/workload.json) foi conferido com
o APK realmente baixado da release: **183.727.403 bytes**, SHA-256
`e1f2f49152abfb8f3ed0ced47981e84096758bff9758563aa3b917111a2a3cbd`,
biblioteca ARM64 e asset `benchmark_black_forest.replay` presentes.
O SHA do replay interno é idêntico ao replay do
[source commit 1fb491f5](https://github.com/supertuxkart/stk-code/tree/1fb491f507216c5d181ccd85f29ff08eca003827).
É uma volta em Black Forest, `min_time=73.286743` no cabeçalho, não
tempo de benchmark medido. O jogo já possui câmera/ghost de benchmark
independentes de toque humano ([implementação](https://github.com/supertuxkart/stk-code/blob/1fb491f507216c5d181ccd85f29ff08eca003827/src/utils/profiler.cpp#L662)).
Não substituímos o jogo por uma demo inventada e não adicionamos o APK
pesado ao Git.

## Procedimento futuro depois do gate de hardware

1. Usar a mesma cópia do APK (rever SHA-256 e versão); exigir autorização
   própria de instalação nos dois destinos. Registrar arquitetura do
   processo, versão Android/Waydroid/ROM, modo gráfico, SGI/driver
   reportado e versão do kernel. No mesmo Rodin, testar Android B
   nativo e Waydroid em Arch A separadamente. Não mudar slot/boot por
   este relatório. Não é um benchmark do chroot Arch no Android.
2. Confirmar APP/launcher no destino isolado. Com ADB devidamente
   configurado e serial escolhido pelo operador, instalação do APK
   verificado seguida do launcher
   `org.supertuxkart.stk/.SuperTuxKartActivity`. Em Waydroid, utilizar
   o fluxo oficial de instalar e iniciar apps após boot confirmado
   do user 0; não habilitar ADB remoto no telefone apenas para medir.
3. Fixar o conteúdo offline incluído no APK (não baixar texturas HD em
   uma plataforma só), mesma resolução efetiva e escala de render,
   mesma configuração gráfica, mesmo limite de FPS/VSync/refresh se
   disponível, orientação landscape e compositor. Mutar som/música.
   Primeiro piloto em software Waydroid: abrir o menu, conferir
   renderer (SwiftShader) e entrada, sem iniciar o replay longo.
   Depois, comparar GLES explícito nas duas pilhas, sem fallback
   silencioso e sem misturar com Vulkan. Se um lado não oferecer a API,
   marcar UNSUPPORTED nessa lane, não reduzir configurações para
   mascarar o resultado. Vulkan constitui uma lane posterior separada.
4. Selecionar Opções > Vídeo/Graphics > **Performance test of the current
   settings**. A fonte do botão chama o replay benchmark; não dirigir
   manualmente. Com o gate térmico comprovado, realizar warmup separados
   e rodadas completas, sem outros jobs/AI no telefone. Não repetir
   compulsivamente. Registrar temperatura inicial/final, carga,
   modelo de energia, frequência de tela e configuração. Se a execução
   for interrompida por instabilidade ou temperatura, marcar FAILED/ABORTED,
   sem extrapolar FPS de parcial.
5. Coletar arquivos recém-criados, pertencentes apenas ao app, por exemplo
   `*.profile-black_forest-cpu-0.csv` e `*.perf-report-black_forest.csv`.
   O caminho pode variar conforme versão e armazenamento; confirmar pelo
   log de inicialização ou listar **somente** o diretório de dados do app.
   O [profiler](https://github.com/supertuxkart/stk-code/blob/1fb491f507216c5d181ccd85f29ff08eca003827/src/utils/profiler.cpp#L688)
   exporta duração, contagem, parâmetros visuais e marcadores por frame.
   Preservar o original, hash de entrada/saída, versão e ordem da rodada.
   Não usar logs de outros apps nem salvar contas/credenciais. Guardar
   captura visual da pista apenas da janela isolada e sem conteúdo pessoal.

## Métricas: duas lanes **não intercambiáveis**

- **`stk_main_loop_cpu0`**: duração cronológica do marcador externo
  [Main loop](https://github.com/supertuxkart/stk-code/blob/1fb491f507216c5d181ccd85f29ff08eca003827/src/main_loop.cpp#L457)
  em microssegundos. Normalizador valida contagem e tempo contra o
  relatório agregado (exclui zero inicial, verifica parâmetros gráficos),
  converte para `frame_ms`. É o tempo de iteração do motor, incluindo
  pacing; NÃO é tempo GPU e NÃO é frame apresentado. Se os arquivos
  não existirem/forem incompletos, o profiler é NOT_TESTED.
- **`sf_guest_layer_actual_present`**: opcional, a segunda coluna de
  [FrameTracker::dumpStats](https://android.googlesource.com/platform/frameworks/native/+/android-13.0.0_r75/services/surfaceflinger/FrameTracker.cpp#236)
  é `actualPresentTime`. Identificar a surface específica do jogo com
  `dumpsys SurfaceFlinger --list`, não todas as janelas. Somente no
  Android autorizado, capturar `dumpsys SurfaceFlinger --latency "LAYER"`
  em polls curtos o bastante para conservar a sobreposição das janelas
  do ring buffer. Manter identidade da surface (não reutilizar captura após
  resize/restart), timestamp monotônico e limites do replay no mesmo relógio
  (por trace/marker calibrado, não pelo relógio de parede do PC).
  O adaptador rejeita períodos alterados, falta de overlap, timestamps
  pendentes/zerados sem frames suficientes e janela não coberta.
  Mesmo em Waydroid, essa fonte observa apresentação **dentro do Android
  convidado**, não necessariamente o scanout físico do DSI; não usar como
  prova de latência de ponta a ponta. Se a implementação guest não gerar
  fences reais/compatíveis, declarar indisponível. Não usar
  `dumpsys gfxinfo` do UI toolkit para presumir FPS de superfície GL/Vulkan.

Não comparar app-loop com present. Comparar apenas séries da mesma fonte,
mesmo conteúdo, mesma API/qualidade, mesma resolução/pacing, térmica válida;
reportar p50/p95/p99 frame-ms, média FPS derivada da soma dos intervalos,
duração total, falhas e resultados brutos por rodada. O valor de "Steady FPS"
do STK tem um algoritmo próprio e não deve ser rotulado p99.

Exemplo offline, após recolher **resultados reais**:

```sh
python -B visual-qa/waydroid-stk/normalize.py \
  --csv frame-ms.csv --metadata source.json stk-profile CPU0.csv REPORT.csv
# Alternativa opcional (limites monotônicos calibrados):
python -B visual-qa/waydroid-stk/normalize.py \
  --csv present-ms.csv --metadata present-source.json sf-present \
  --start-ns "$START" --end-ns "$END" sf-*.txt
```

Os quatro testes de normalização passaram com fixtures declaradamente
sintéticas. O adaptador não conecta ADB nem chama serviços; nenhum arquivo
de fixture é resultado real. O APK verificado foi preservado no PC fora
do checkout. O próximo gate depende de boot Android dentro de Waydroid,
não de compilar novamente o STK.

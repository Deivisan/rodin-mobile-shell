# Umbriel no Rodin: buffer Wayland de um pixel

**Estado:** protocolo anunciado e conferido no Rodin físico; Plasma na tela principal continua **bloqueado / não retestado**. Esta correção não adiciona, substitui nem reconfigura um driver gráfico.

## O que mudou

O backend Wayland aninhado do KWin 6.8.4 precisa de `wp_single_pixel_buffer_manager_v1`. A instância do Umbriel que hospeda as saídas do Rodin não anunciava essa interface. O patch inicializa o gerenciador v1 padronizado que já existe em wlroots, no mesmo ponto de inicialização dos outros protocolos. Não cria um novo formato, não altera o filtro de clientes com contexto de segurança e não muda o renderizador ou o compositor filho.

- [Patch isolado](../patches/umbriel/0001-rodin-single-pixel-buffer-v1.patch)
- [Teste de protocolo sem GPU ou compositor](../tests/umbriel/single-pixel-buffer-wire.c)

| Identificador | Valor |
| --- | --- |
| Revisão base efetivamente em uso | `7ba3d740c0a8705214017a58481d6f342227dc4a` |
| Revisão Umbriel com correção | `8745d3717dd7f119715129e2c0d53fd6b42c2a4c` |
| SHA-256 do patch | `f98d552fbb7733aa0eb10904c78dd4de3407ab7744ae2921d834ae871d2229d1` |
| SHA-256 do ARM64 anterior, mantido para retorno | `bb3549cb0f472b7983b082971c3b8fbdb4adc92ca4b176c66bd55960957f517c` |
| SHA-256 do ARM64 ativo após mudança | `7271568cb2393c8633679e905f848987dbb67b2405f08c389fafffc4412c5daf` |
| GNU build ID do ARM64 candidato | `bb3d82cd590f92abafd4a6b742640c43f24a4f1d` |
| SHA-256 da biblioteca wlroots ativa, que não foi alterada | `4c2eb70f09f6493c5163332f65e773b3e1480d52b9164ce773ae0e1a95e67ea4` |

## Evidência e limites

| Verificação | Resultado | Ambiente |
| --- | --- | --- |
| Build incremental da revisão base com sysroot ARM64 original (um TU modificado, mais objeto de identificação da revisão); ELF, NEEDED e versões de símbolos | **PASS**; mesmas dependências dinâmicas, sem RPATH | PC, compilação apenas |
| Criação, anúncio/bind v1, acesso somente leitura, valores e formatos RGBA premultiplicados opaco/transparente, liberação e destruição do buffer e do gerenciador | **PASS** | Fixture de protocolo com socketpair e wlroots, sem interface gráfica nem GPU |
| Sem gerenciador configurado, o cliente não consegue vinculá-lo | **PASS**; falha esperada do cliente | Fixture negativa |
| Rodin com Umbriel anterior; inventário do registro Wayland | **PASS** como controle: interface de um pixel ausente; DMA-BUF v4 presente | Rodin real, kernel 6.6.166, antes da troca |
| Validação da configuração existente, revisão/executável ativos, interface de um pixel anunciada v1 e DMA-BUF v4 ainda presente | **PASS** | Rodin real, mesmo boot, depois do restart exclusivo de Umbriel |
| DSI-1, Virtual-1, Noctalia e integração OSK/dock | **PASS**; preservados geometria, escala, área útil, foco, modo e energia das saídas. DSI-1 permaneceu 1220×2712/60 Hz e terminou apagada como antes do teste. Virtual-1 continuou ligada e em foco. | Rodin real, sem captura do painel |
| KWin aninhado com aceleração na tela física | **NÃO RETESTADO**; caminho de DMA-BUF/EGL e render node compatível ainda não comprovado | Nenhuma nova tentativa em DSI |
| Persistência depois de reboot | **NÃO TESTADO**; seleção em override persistente, boot não reiniciado | Rodin real |

O executável original e a seleção anterior não foram sobrescritos. O supervisor instala somente um override adicional para `umbriel.service`. Em caso de falha após o restart, ele remove apenas esse override, volta à versão original e verifica saídas, shell e registro. Não há alteração do kernel, Mesa, drivers, slots ou Android. A mudança não valida gestos, qualidade visual do Plasma nem compatibilidade/estabilidade de renderização.

### Repetir só a prova do protocolo

Execute com os arquivos de desenvolvimento de Wayland e wlroots 0.20. Não requer `WAYLAND_DISPLAY`, GPU ou sessão gráfica:

```sh
tmp=$(mktemp -d)
cp tests/umbriel/single-pixel-buffer-wire.c "$tmp/"
cd "$tmp"
protocol="$(pkg-config --variable=pkgdatadir wayland-protocols)/staging/single-pixel-buffer/single-pixel-buffer-v1.xml"
wayland-scanner client-header "$protocol" single-pixel-buffer-client.h
wayland-scanner private-code "$protocol" single-pixel-buffer-protocol.c
cc -DWLR_USE_UNSTABLE -std=gnu17 -Wall -Wextra -Werror -O2 \
  single-pixel-buffer-wire.c single-pixel-buffer-protocol.c \
  $(pkg-config --cflags --libs wayland-client wayland-server wlroots-0.20) \
  -o test-wire
./test-wire
./test-wire --without-global
```

Referências: [especificação Wayland](https://gitlab.freedesktop.org/wayland/wayland-protocols/-/blob/main/staging/single-pixel-buffer/single-pixel-buffer-v1.xml), [implementação wlroots 0.20.2](https://gitlab.freedesktop.org/wlroots/wlroots/-/blob/0.20.2/types/wlr_single_pixel_buffer_v1.c), [registro Wayland KWin 6.8.4](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/backends/wayland/wayland_display.cpp) e [backend Wayland KWin 6.8.4](https://invent.kde.org/plasma/kwin/-/blob/v6.8.4/src/backends/wayland/wayland_backend.cpp).

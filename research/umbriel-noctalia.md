# Umbriel + Noctalia (2026-12-25)

| Projeto | Última release | Observação |
|---|---|---|
| umbriel | v1.1.0 (14/12) | ativo diariamente; 85 commits pós-release |
| noctalia | v5.8.0 (14/12) | 61 commits pós-release |
| noctalia-greeter | v1.7.3 (14/12) | compositor wlroots próprio |
| luciole | v1.3.0 (22/12) | gerenciador de arquivos |
| xdg-desktop-portal-umbriel | v1.1.0 (14/12) | ainda sem workflow aqui |

Fontes: https://github.com/noctalia-dev

Os três primeiros e o luciole já têm pacotes no Arch Linux ARM na mesma versão (umbriel 1.1.0-2, noctalia 5.8.0-1, greeter 1.7.3-1, luciole 1.3.0-1); o CI recompila da fonte para permitir patches e seguir `latest`/SHAs.

## A acompanhar
- Gestos de touchscreen no Umbriel; `wlr-output-power-management`.
- Mudanças de schema de config entre tags (o CI roda `config validate`).
- Escala fracionária.
- Backlight por LED no Noctalia.

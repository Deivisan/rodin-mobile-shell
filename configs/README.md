# configs/ — sessão Umbriel v1.1.0 + Noctalia v5.8.0 (rodin)

Exemplos **ainda não validados no aparelho**. Substitua `RODIN_USER` pelo usuário local; nenhuma credencial é versionada.

| Arquivo | Destino | Conteúdo |
|---|---|---|
| `umbriel/config.mobile.toml` | `~/.config/umbriel/config.toml` | DSI-1 1220×2712, scale 2, touch mapeado, Xwayland off, blur/sombras/efeitos off |
| `noctalia/config.mobile.toml` | `~/.config/noctalia/config.toml` | barra 32 px, painéis sólidos, dock off, telemetria off |
| `greetd/` | `/etc/greetd/config.toml` | `vt = "none"` (kernel sem CONFIG_VT) |
| `bin/rodin-umbriel-session` | `/usr/local/bin/` | env do mesa-kbase, checagens fail-closed, log |
| `systemd/` | `/etc/systemd/system/`, `/etc/rodin-umbriel/` | autologin sem TTY |

Os workflows `build-umbriel` e `build-noctalia` rodam `config validate` nestes arquivos com o binário recém-compilado.

## Antes de ativar no aparelho
- [ ] Autorização explícita para o DRM master sair do `rodin-archcon.service`; só então descomentar `Conflicts=` na unit.
- [ ] Escolher `seatd` ou `logind` (`LIBSEAT_BACKEND=`).
- [ ] Usuário nos grupos `video`, `input`, `render` (e `seat` com seatd).
- [ ] mesa-kbase em `/opt/mesa-kbase/lib` (ver `packaging/notes-libglvnd-mesa-kbase.md`).
- [ ] Escala 2 confirmada no painel (2.5 como alternativa).

# greetd sem VT (greetd 0.10.3)

O kernel do aparelho não tem `CONFIG_VT`, então `vt = "next"`/`"current"` (que abrem `/dev/tty0`) não servem.
Com `vt = "none"` o greetd usa stdin e não toca em VT.

- Caminho inicial: autologin por `systemd/rodin-umbriel-autologin.service`.
- greetd fica pronto em paralelo. **Nunca ative os dois**: ambos disputam o DRM master (a unit declara `Conflicts=greetd.service`).
- Autologin via greetd: descomente `[initial_session]` e troque `RODIN_USER`.
- `agreety` não funciona num serviço sem console (stdin = /dev/null).
- `noctalia-greeter` também precisa de DRM master e de um caminho GLES2 funcional; não foi testado no aparelho.

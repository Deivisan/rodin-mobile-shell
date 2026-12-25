# rodin-mobile-session

Empacota:

| Arquivo | Destino | Estado |
|---|---|---|
| `rodin-umbriel-session` | `/usr/bin/rodin-umbriel-session` | wrapper POSIX; exporta env mesa-kbase |
| `rodin-umbriel-autologin.service` | `/usr/lib/systemd/system/` | instalado, **desabilitado**; `User=RODIN_USER` |
| `session.env` | `/etc/rodin-mobile/session.env` | `backup=`; sem senha |
| `greetd-config.mobile.toml` | `/usr/share/rodin-mobile/greetd/config.mobile.toml` | exemplo, **fora** de `/etc/greetd`, inativo |
| `README.md` | `/usr/share/doc/rodin-mobile-session/README.md` | este texto |

## VT-less

O kernel do rodin nao tem `CONFIG_VT`. A unidade nao usa `TTYPath`,
`StandardInput=null`, e o greetd de exemplo usa `vt = "none"`.

## RODIN_USER

`User=RODIN_USER` e um placeholder. Antes de habilitar, criar drop-in:

```sh
systemctl edit rodin-umbriel-autologin.service
# [Service]
# User=<usuario local>
```

Enquanto o placeholder existir, o systemd recusa iniciar a unidade porque o
usuario nao existe. Nada e habilitado pelo pacote.

## Trava do rodin-archcon.service

- A unidade mantem `# Conflicts=rodin-archcon.service` **comentado**.
  Descomentar pararia o archcon ao iniciar a sessao; so com OK explicito.
- O wrapper consulta `systemctl is-active rodin-archcon.service` e aborta
  se estiver ativo, a menos que `RODIN_ARCHCON_POLICY=warn`.
  `session.env` fixa `RODIN_ARCHCON_POLICY=fail`.
- Se `systemctl` nao existir, o wrapper apenas avisa (estado desconhecido).

## Env mesa-kbase

```sh
LD_LIBRARY_PATH=/opt/mesa-kbase/lib
PAN_KMOD_RESTRICT_TO_BACKENDS=kbase
PANFROST_KBASE_DEVICE=/dev/mali0
PANFROST_KBASE_GL_DEFAULT=panfrost
PANVK_KBASE_DEVICE=/dev/mali0
__EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa-kbase.json
```

As quatro primeiras foram medidas como suficientes para EGL/GLES2/GBM.
`__EGL_VENDOR_LIBRARY_FILENAMES` e reforco para o dispatcher GLVND; o
`mesa-kbase-provider` ja instala o JSON no diretorio padrao.

## Diferencas em relacao aos exemplos do repositorio

- `/usr/local/bin` -> `/usr/bin`; `/usr/local/lib/rodin-egl-fix.so` -> `/usr/lib/rodin-egl-fix.so`.
- `EnvironmentFile=-/etc/rodin-umbriel/autologin.env` -> `/etc/rodin-mobile/session.env`.

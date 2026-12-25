# VERIFY — PKGBUILDs mesa-kbase / Umbriel / Noctalia (ALARM aarch64)

Objetivo: provar, **em container** `menci/archlinuxarm:base-devel` (CI GitHub
Actions, runner `ubuntu-24.04-arm`), que a pilha resolve sem `mesa` e sem
`llvm-libs` stock, antes de qualquer toque no `rodin-arch`.

Estado em 2026-12-25: **nao executado**. O box e x86_64, sem Docker/Podman,
sem `makepkg` e sem `namcap`. So foram feitas validacoes estaticas
(`bash -n`, `shellcheck`, checksums, `readelf`).

## 0. Pre-condicoes

- [ ] Rodar apenas no container. Nao executar no `rodin-arch`.
- [ ] Copiar `pkgbuilds/` para o workspace do CI.
- [ ] Registrar bancos: `pacman -Sy` e `pacman -Si libglvnd mesa wlroots0.20 | grep -E '^(Nome|Name|Versão|Version|Depende|Depends|Fornece|Provides)'`.

## 1. Sintaxe e metadados

```sh
for d in rodin-libglvnd mesa-kbase-provider rodin-umbriel-bin rodin-noctalia-bin rodin-mobile-session; do
  bash -n "$d/PKGBUILD" && echo "bash -n OK $d"
  shellcheck -s bash "$d/PKGBUILD" || true
  (cd "$d" && makepkg --printsrcinfo > .SRCINFO && cat .SRCINFO | grep -E '^(pkgname|depend|provides|conflict|optdepend)')
done
command -v namcap && namcap */PKGBUILD
```

- [ ] `depends` de nenhum pacote contem `mesa`, `llvm-libs` ou `libglvnd`.
- [ ] `rodin-libglvnd` fornece `libglvnd=1.7.1` e os sonames `libEGL.so=1-64`, `libGLESv2.so=2-64`.
- [ ] `mesa-kbase-provider` fornece `mesa=1:26.3.0`, `opengl-driver`, `libgbm.so=1-64`.

## 2. Build dos pacotes (leve: so reempacota)

```sh
for d in rodin-libglvnd mesa-kbase-provider rodin-umbriel-bin rodin-noctalia-bin rodin-mobile-session; do
  (cd "$d" && makepkg -f --noconfirm) || exit 1
done
ls -la */*.pkg.tar.*
```

- [ ] Cinco pacotes gerados.
- [ ] `bsdtar -tf rodin-libglvnd/*.pkg.tar.* | grep usr/lib/libEGL.so.1`
- [ ] `bsdtar -xOf rodin-libglvnd/*.pkg.tar.* .PKGINFO | grep -E '^(depend|provides|conflict)'` sem `mesa`.

## 3. Resolucao de dependencias sem instalar

```sh
pacman -U --print rodin-libglvnd/*.pkg.tar.zst mesa-kbase-provider/*.pkg.tar.zst
pacman -U --print rodin-umbriel-bin/*.pkg.tar.zst rodin-noctalia-bin/*.pkg.tar.zst rodin-mobile-session/*.pkg.tar.zst
```

- [ ] A saida nao lista `mesa` nem `llvm-libs`.
- [ ] A saida lista `wlroots0.20` e as libs de `NEEDED.txt`.

Comparacao negativa, em container separado e limpo:

```sh
pacman -S --print libglvnd
pacman -S --print wlroots0.20
```

- [ ] Aqui `mesa` e `llvm-libs` aparecem (reproduz a armadilha).

## 4. Instalacao em container limpo, provedores primeiro

```sh
pacman -U --noconfirm rodin-libglvnd/*.pkg.tar.zst
pacman -U --noconfirm mesa-kbase-provider/*.pkg.tar.zst
pacman -S --noconfirm wlroots0.20
pacman -U --noconfirm rodin-umbriel-bin/*.pkg.tar.zst rodin-noctalia-bin/*.pkg.tar.zst rodin-mobile-session/*.pkg.tar.zst
pacman -Q mesa llvm-libs libglvnd rodin-libglvnd mesa-kbase-provider
```

- [ ] `mesa`: "não foi encontrado" / "was not found".
- [ ] `llvm-libs`: idem.
- [ ] `libglvnd` oficial ausente; `rodin-libglvnd` presente.
- [ ] `pacman -Qi rodin-libglvnd` mostra `Fornece/Provides: libglvnd=1.7.1 ...`.

Teste de ordem invertida (deve falhar o criterio, documentar):

- [ ] Em container limpo, `pacman -S --print wlroots0.20` antes dos provedores puxa `libglvnd` oficial + `mesa`. Confirma que a ordem e obrigatoria.

`pacman -Sdd` ignora dependencias e **nao** serve como prova. Usar so para
diagnostico, nunca como criterio de aprovacao.

## 5. ELF

Sem `/opt/mesa-kbase` no container, `libgbm.so.1` fica "not found". Isso e esperado.
Para testar o loader, copiar um prefixo `/opt/mesa-kbase` de teste para o container
(sem executar no aparelho).

```sh
ldconfig
ldconfig -p | grep -E 'libgbm\.so\.1|libEGL_mesa\.so\.0|libEGL\.so\.1|libGLESv2\.so\.2'
for b in /usr/bin/umbriel /usr/bin/noctalia /usr/bin/noctalia-greeter /usr/bin/noctalia-greeter-compositor /usr/bin/luciole /usr/lib/noctalia/noctalia-pam-helper /usr/lib/libwlroots-0.20.so; do
  echo "== $b"
  readelf -d "$b" | grep -E 'NEEDED|RPATH|RUNPATH'
  ldd "$b" | grep -E 'not found|libgbm|libEGL|libGLESv2' || true
done
```

- [ ] Nenhum "not found" quando `/opt/mesa-kbase/lib` existe e `ldconfig` rodou.
- [ ] `libgbm.so.1` resolve para `/opt/mesa-kbase/lib/libgbm.so.1`.
- [ ] `libEGL.so.1` e `libGLESv2.so.2` resolvem para `/usr/lib` (rodin-libglvnd).
- [ ] Nenhum binario aponta para `/usr/lib/libgbm` do mesa stock.

## 6. Env EGL/GBM (somente se houver GPU; no CI ARM nao ha Mali)

No container sem `/dev/mali0` nao da para validar EGL. Verificar apenas arquivos:

```sh
cat /usr/share/glvnd/egl_vendor.d/50_mesa-kbase.json
cat /usr/share/vulkan/icd.d/panfrost_kbase_icd.aarch64.json
cat /etc/ld.so.conf.d/rodin-mesa-kbase.conf
cat /etc/rodin-mobile/session.env
```

- [ ] JSON do vendor aponta para `/opt/mesa-kbase/lib/libEGL_mesa.so.0`.
- [ ] `session.env` contem as quatro variaveis medidas e `RODIN_ARCHCON_POLICY=fail`.
- [ ] `session.env` nao contem senha.

Teste EGL real fica para o aparelho, depois de OK explicito, com:

```sh
env LD_LIBRARY_PATH=/opt/mesa-kbase/lib \
    PAN_KMOD_RESTRICT_TO_BACKENDS=kbase \
    PANFROST_KBASE_DEVICE=/dev/mali0 \
    PANFROST_KBASE_GL_DEFAULT=panfrost \
    rodin-umbriel-session --check
```

## 7. Sessao

```sh
systemctl cat rodin-umbriel-autologin.service 2>/dev/null || cat /usr/lib/systemd/system/rodin-umbriel-autologin.service
systemctl is-enabled rodin-umbriel-autologin.service || true
sh -n /usr/bin/rodin-umbriel-session
```

- [ ] Unidade desabilitada.
- [ ] `User=RODIN_USER`.
- [ ] Nenhuma linha ativa `Conflicts=rodin-archcon.service`.
- [ ] Sem `TTYPath`.
- [ ] `/etc/greetd/config.toml` nao foi criado pelo pacote.
- [ ] `/usr/share/rodin-mobile/greetd/config.mobile.toml` contem `vt = "none"`.

## 8. Rollback no container

```sh
pacman -Rns --noconfirm rodin-mobile-session rodin-noctalia-bin rodin-umbriel-bin
pacman -Rns --noconfirm mesa-kbase-provider rodin-libglvnd
ldconfig
pacman -Q mesa llvm-libs || true
```

- [ ] Arquivos de vendor, ICD e `ld.so.conf.d` removidos.
- [ ] `/opt/mesa-kbase` intacto.

## 9. Criterio de aprovacao

Aprovado somente se 3, 4, 5 e 7 passarem e `mesa`/`llvm-libs` nao aparecerem
em nenhuma transacao da pilha. Mesmo aprovado, instalar no `rodin-arch`
exige OK explicito.

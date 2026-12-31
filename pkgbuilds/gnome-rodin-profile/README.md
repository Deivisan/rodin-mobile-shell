# GNOME-Rodin: pacote de perfil e build do runtime

Este recorte segue o #129 (`8caaf5a35767bd812a97a04070c18a6500fa71bd`), sobre o #82. **ALPM do perfil real, não um GNOME Shell já recompilado.** O pacote `gnome-rodin-profile=51.2.mobile.27.r129-1` contém scripts, wallpapers, schemas, entrada visual GNOME-Rodin e o produtor BMS privado pinado. A instalação exige exatamente `gnome-rodin-runtime=51.2.mobile.27.r129-1`: o stock `gnome-shell` não satisfaz essa condição; não existe pacote provedor fictício. Não publicar o perfil como uma release instalável enquanto esse runtime não for construído e aprovado. A licença do perfil é indicada como interna do projeto; redistribuição pública precisa de revisão do proprietário.

## O que foi executado

* `makepkg 7.0.0` real no laboratório temporário para a arquitetura **aarch64**; `--nodeps` somente para construir dados/scripts, não para instalar. Os 12 SHA-256 das fontes e `check()` passaram; 10 arquivos, 21.118 bytes comprimidos, 59.175 bytes instalados. SHA-256 `4e2c7be55f20598b4253b27aa3903293b82e9a0cb0ae76d211a39ea587c00d44`. Nenhum ELF, hook de instalação ou serviço. `pacman -Qip` lê versão/arquitetura/dependência exata; `pacman -Sp` no DB isolado ARM retorna *unable to satisfy dependency gnome-rodin-runtime=51.2.mobile.27.r129-1*. Bloqueio intencional.
* Os 9 arquivos do payload equivalem byte a byte ao stage do #129, mais NOTICE. Zero colisões com os arquivos do produtor comum `/usr/share/rodin-host-capabilities` ou com os pacotes ARM/any reais, verificados contra SHA-256 do DB ALARM: gnome-shell 1:51.2-1, mutter 51.2-2, gnome-session 51.0-1, gnome-control-center 51.2.1-1, glib2 2.90.3-1, gsettings-desktop-schemas e gsettings-system-schemas 51.0-1. O tar ARM **histórico** sobrepõe 361 arquivos de Mutter e 166 do Shell (incluindo executáveis e bibliotecas) e 6 do próprio perfil; não extrair sobre stock.
* GSettings real: schemas desses pacotes (inclusive enums no split gsettings-system-schemas) compilados em diretório isolado com `glib-compile-schemas --strict`. Com `XDG_CURRENT_DESKTOP=GNOME-Rodin:GNOME`, defaults retornaram prefer-dark, blue, [('xkb','br')], horizonte.svg; em GNOME, default, blue, lista vazia, adwaita-l.jxl. Não leu nem alterou dconf do operador. Renderização e PNG da câmera permanecem fora deste teste.

## Roteiro único, próximo runtime (aarch64, ambiente descartável)

1. Criar checkout isolado limpo com este recorte em cima do #129, sem `work/` nem `dist/` antigos. Salvar HEAD e lista de pacotes do ambiente ARM. O comando existente requer root **somente dentro do container Arch Linux ARM descartável**, nunca no PC/telefone para o build: usa pacman para dependências e instala Mutter no container para linkar Shell. Não disparar Actions pago sem recurso. O workflow histórico `GNOME Mobile` já usa runner ARM nativo e modo pinado; nenhum build completo novo foi executado neste recorte. Os pinos permanecem:

   - [Mutter Mobile](https://gitlab.gnome.org/World/MobileShell/mutter-mobile/-/tree/de2880b1d52ed13ab6db3492738be6cb8d3ca683) `de2880b1d52ed13ab6db3492738be6cb8d3ca683`.
   - [GNOME Shell Mobile](https://gitlab.gnome.org/World/MobileShell/gnome-shell-mobile/-/tree/a5f4520d6237747c8503a5f018e977dc5b6ada44) `a5f4520d6237747c8503a5f018e977dc5b6ada44`.
   - [Produtor Rodin](https://github.com/Deivisan/rodin-mobile-shell/tree/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin) com SHA individual no PKGBUILD.

2. No container ARM preparado pelo workflow (dependências de build e cache existentes):

   ```sh
   git rev-parse HEAD
   GNOME_RODIN=1 GNOME_RODIN_SPLIT_PROFILE=1 MODE=pinned CUSTOM_REF='' \
     bash packaging/ci/build-gnome-mobile.sh
   sha256sum dist/GNOME-Rodin-runtime-aarch64-alarm.tar.zst \
     dist/BUILDINFO dist/NEEDED.txt dist/PACKAGES.txt
   ```

   A opção nova mantém `work/gnome-rodin-profile-stage` separado e aborta se qualquer arquivo do perfil estiver na árvore de staging do runtime. Sem essa opção, o workflow mantém o tar combinado anterior. A receita registra o SHA do repositório junto aos pinos e toolchain. Preservar ccache; em repetição incremental do **mesmo** checkout/preparação, Meson pode recompilar apenas o necessário, mas trocar o pin exige reconfiguração e receipt novo. Não confundir arquitetura do perfil (dados/py) com binário Shell/Mutter compilado.

3. Como usuário de build, gerar somente o ALPM de perfil para comparação de bytes, sem instalar qualquer dependência ausente:

   ```sh
   cd pkgbuilds/gnome-rodin-profile
   makepkg --verifysource
   makepkg --nodeps                 # laboratório: construir perfil, não instalar
   python3 audit-profile.py gnome-rodin-profile-*.pkg.tar.zst \
     --stage ../../work/gnome-rodin-profile-stage \
     --compare ../../dist/GNOME-Rodin-runtime-aarch64-alarm.tar.zst
   ```

   Acrescentar ao `--compare` os arquivos dos pacotes stock e comuns, realmente obtidos do ALARM/repo Rodin. Saída 0: arquivos do perfil e metadados corretos/sem sobreposição nos comparados; 3: colisão. O audit não declara o runtime válido, mesmo que não se sobreponha. Se o checkout raso já trouxer os bytes exatos do produtor, o stage os reutiliza conferindo SHA; caso contrário usa a fonte pública pinada. Sem download na sessão.

4. **Falta a receita ALPM de runtime.** Só depois do build real: inventariar executáveis e bibliotecas `readelf -h/-d`, símbolos e versão de libmutter, validar NEEDED por provedor real do rootfs, corresponder os arquivos GNU/GNOME ao licenciamento upstream, decidir explicitamente conflitos/provides/substituição de Mutter e Shell stock e empacotar o runtime com metadados somados (sem usar stock ou tar cru como provider). O .166 usa `rodin-libglvnd` e `mesa-kbase-provider`; rodar resolução ALPM com eles e verificar que não entra Mesa/libglvnd/LLVM stock. Guardar rollback dos pacotes e inventário anterior. O dependente deliberadamente não resolve sem esse pacote. Repetir o gate `pacman -Sp` em DB privado **com runtime real**; validar conflito com stock e uma árvore de instalação descartável. Somente depois compor fingerprint do conjunto de runtime+perfil e seguir o [gate de sessão](../../configs/gnome-rodin/acceptance/README.md). Nunca usar `--nodeps` na instalação no Rodin.

## Issues restantes após revisão de fonte (#22, #23, #61)

| Issue | O que o código #129 já prova offline | Ainda precisa de física/backend |
|---|---|---|
| #22 shade | BMS só como leitura de fallback, não duplica UPower; consulta privada fixa com timeout 1,5s, descarta ausência, bloqueio e callbacks atrasados. Readout reproduzido em mock de serviço. | Relógio/notificações do shade; Wi-Fi/BT/avião/lanterna/brilho/volume passam por serviços reais ainda não demonstrados. |
| #23 privacidade | Fonte do mixer é anulada numa falha de GVC, label diferencia indisponível, sem fonte e fluxo observado. Nenhuma conclusão sobre permissão/câmera. | Portal, GPS, câmera, Tracker, fwupd, UCM e autenticação precisam de prova explícita. Não chamar ausência de serviço de controle seguro. |
| #61 cores/recorte | GLib reconhece os overrides de sessão. Shell usa tema claro quando o Settings seleciona DEFAULT; reserva do ator central deriva do DSI e há 216 casos de geometria. Acento é preferência; folha St usa -st-accent-color. | Aparência real com apps GTK e Shell, safe-area óptica no DSI/retrato. Capturas virtuais anteriores não provam nenhum deles. |

A revisão não encontrou outro bug de fonte reproduzível nesses três recortes além dos já corrigidos. Mantê-los abertos até aceite. O build pesado e a coexistência real dos pacotes continuam não testados.

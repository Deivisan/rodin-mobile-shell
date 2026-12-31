# KDE-Rodin — ALPM de perfil, 6.8.4.r81-1

Receita pequena e real, sem recompilar Qt/KDE, para o perfil experimental #81 (9cf89b99532f5a469e62350cd835d3debd740933). O nome **KDE-Rodin** aparece como aplicação de diagnóstico. Não registrar sessão login Wayland/Greetd: o backend provado é nested/diagnóstico dentro do Umbriel, com lease e rollback coordenados. Ao abrir o item, kde-rodin --doctor informa o estado do pacote. --diagnostic só passa se o provider exato estiver instalado, possuir artefatos e o bundle passar hashes; exige o supervisor e flags existentes. Não usa Plasma Mobile stock como fallback.

**Provider obrigatório, ainda indisponível:** kde-rodin-runtime=6.8.4.r81-1. Não é pacote virtual fake nem plasma-mobile. Quando houver bundle real validado, seu pacote deve possuir /usr/lib/kde-rodin-runtime/bundle/ com o conteúdo montado pelo assembler existente:

- Runtime EROFS 381.071.360 B (delta de /usr, não full rootfs), KWin e libkwin ABI fixos, proxy original, QRC sete arquivos da segunda rodada e recibo íntegro de dependências ARM64 contra a raiz real.
- Variante privada kde-rodin.enabled + --handset-qrc + --folio-home (marcadores exatos), localedef pt_BR, overlays e scripts. O doctor compara lock e controles byte por byte com o pacote instalado; não aceita apenas um manifesto auto-assinado por bundle divergente. A referência de quatro arquivos não satisfaz esta versão.
- Prova real de DSI/foco, no-debug sync, toque/rotação, primeira Home, retorno/rollback, antes de daily-driver. O provider permanece faltante enquanto ABI e bundle completos não forem reunidos. ELF compilado não equivale a sessão operacional.
- #132 Colors e #140 Device Info têm receitas/código fonte e gates host separados, ainda sem ELFs ARM64; não alegar que estejam nesta versão r81.

Os arquivos do perfil são os já existentes, referenciados por links locais e SHA em PKGBUILD; bundle/release continua separado. Instala somente /usr/share/kde-rodin-profile, comando doctor, desktop de diagnóstico e NOTICE; sem /etc, systemd, driver, Qt stock, /usr/share/rodin-host-capabilities ou arquivos de outros shells. Depende do contrato compartilhado #133 exato e providers gráficos Rodin, sem copiar exporter nem declarar provides mesa, plasma-mobile ou kwin.

## Provas locais

Build makepkg 7 em sandbox de ferramentas, --nodeps somente para empacotar dados/scripts sem instalar dependências: duas execuções byte-idênticas. Artefato interno **44.720 bytes**, SHA256 f48f76c7816179bab095d9fe53f341b256ef304087ea5eecda76d8c223590e33, arch aarch64, pacote de 108.257 B descompactado. Nenhum ELF novo. Pacman ALPM real consulta .PKGINFO e em bases ARM64 estéreis (-Sp, sem instalação) recusa dependências não presentes:

- kde-rodin-runtime=6.8.4.r81-1
- rodin-umbriel-bin=1.1.0-1 (receita já existe, artefato não amostrado nesta base).

31 arquivos do perfil vs 12 do pacote #133, intersecção zero. audit-profile.py confere extração, igualdade com fontes, exclusividade, metadados e os próprios comandos doctor/diagnostic que retornam BLOCKED no host sem provider; fixture de bundle faltante rejeitado por marcador/EROFS/controle divergente. **Não instalar o perfil com -dd ou inventar provider.**

No ambiente de empacotamento, makepkg --printsrcinfo e makepkg --nodeps --noconfirm apenas para o candidato. Extrair o .pkg em diretório descartável e rodar python3 -B audit-profile.py "$EXTRACTED_PROFILE" "$HOST_CAPABILITIES_PKG".

O artefato é privado e sujeito a revisão de licença antes de distribuição pública. Runtime/hardware não testados, sem HW/CI adicional.

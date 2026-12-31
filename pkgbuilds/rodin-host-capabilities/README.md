# Pacote compartilhado do contrato Rodin

Reempacotamento **byte-exato** do produtor e adaptadores existentes no commit
`4d7533226026ce39920d0e8d9b225347a771b4ba`. Um único dono ALPM do caminho
`/usr/share/rodin-host-capabilities`; não altera contrato, não copia política em
outros shells e não instala, inicia ou registra plugin/daemon automaticamente.
Sem hooks, serviços, udev, input, DRM, kernel ou mudança de permissões.
Nenhum acesso a /sys/class/mi_display ou disp-DSI; o produtor não abre esse caminho.

Em checkout que possui o commit pinado, rode **só no buildroot**:
```sh
./prepare-source.sh ../../
makepkg -C
```
A receita exige o arquivo-fonte tar do SHA256 em SOURCE.sha256, criado por git
archive dos paths do contrato/exemplo e checado antes do build; a receita
executa o teste oficial e o stage.sh original, sem patch ao produtor. No owner
checkout, resolve-se a dependência Python (iw opcional para associação). Consumidores
podem depender nominalmente de rodin-host-capabilities e invocar
`python3 -B -E -s /usr/share/rodin-host-capabilities/export.py --cards` com timeout;
a identidade está na função `native_identity(root,target)`, geometria nos
arquivos panel-profile.json e panel_geometry.py, e ABI dos cartões/snapshot v1
permanece a mesma. Niri pode manter sua cópia de identidade pinada; não instalar
cópia no path central. O exemplo Lua Noctalia fica inerte até o opt-in.

28/28 testes upstream passaram. O stage empacotado é idêntico ao de referência;
`export.py --cards` no cloud retornou items=[] e epoch=null, como esperado.
Dois builds limpos geraram byte-a-byte o mesmo ALPM (21.731 B),
SHA-256 `40734ff5796763e44e6ff467f1fc928ebb87076634b5652c004863238a5b651f`.
Fonte exata e arquivo package.sha256; recibo payload.sha256. Apenas build
offline; não é atestação da raiz física, leitura de sensor ou display.

O contrato não declara licença de redistribuição universal. NOTICE interno e
fonte correspondente preservada; não publicar binários fora da biblioteca
privada do proprietário sem definição de licença e revisão correspondente.

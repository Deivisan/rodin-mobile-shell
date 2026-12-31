# Settings Rodin: a quem pertencem os números do “Sobre”? (#24)

A captura virtual anterior usava **GNOME Control Center 51.2.1**, um programa separado do Shell/Mutter em `GNOME-Rodin`. Na fonte original reproduzimos o campo Processador vazio: o libgtop da sessão expunha contagem e pares como `CPU implementer`, mas nenhuma das quatro strings de modelo que o painel aceita. No mesmo código, a memória do firmware e o total visível ao kernel eram formatados como se tivessem a mesma origem.

Este pacote complementar altera a página **Configurações → Sistema → Sobre** e **Copiar detalhes**:

| O que o sistema desta sessão informou | O que se mostra |
|---|---|
| Modelos de CPU legíveis | A descrição normal do GNOME, inclusive a multiplicidade. |
| 8 CPUs lógicas, nenhuma string de modelo | “8 processadores lógicos (modelo não informado)”. Não infere SoC, topologia nem os nomes dos núcleos. |
| Firmware informou a capacidade dos módulos de memória | Capacidade em GiB com a origem **firmware**. |
| Sem DMI, mas com total do libgtop | Capacidade em GiB com a origem **kernel**. Não é memória livre, capacidade comercial nem memória física total garantida. |
| Fonte ausente ou inválida | “Não informado”; nunca CPU vazia ou zero bytes fabricados. |

Uma VM, um contêiner ou uma sessão que compartilha `/proc` podem apresentar informação do host. A interface relata a **origem**, não certifica que a sessão é o telefone. Não consulta uma máquina por SSH, não importa a identidade do PC e não fixa POCO/Dimensity, 12 GiB, UFS ou hostname no código. Mantém a semântica de hostnamed/UDisks: sem serviço e sem modelo não há tamanho/identidade comprovados. Hostname, armazenamento, layout da linha de doação e a prova visual nativa continuam **abertos** em #24.

## Como reproduzir sem tocar no telefone

* [Fonte GNOME 51.2.1](https://gitlab.gnome.org/GNOME/gnome-control-center/-/tree/6ecaed77d1983b4f96d568cf358dcf2b43fffd5b); [tarball oficial e checksum](https://download.gnome.org/sources/gnome-control-center/51/gnome-control-center-51.2.1.sha256sum).
* [Receita Arch de referência](https://gitlab.archlinux.org/archlinux/packaging/packages/gnome-control-center/-/blob/97b6bd5c25899100ec543a3c78d36b97a7c74d51/PKGBUILD). O tarball de release já contém os subprojetos gvc e libgxdp. A receita não os busca por HEAD.

Em um **chroot Arch Linux ARM descartável**, como o usuário de build, com as dependências declaradas disponíveis e este diretório copiado:

```sh
makepkg --verifysource
makepkg --nobuild
python3 probe-about.py src/gnome-control-center-51.2.1
makepkg --noextract
```

O teste rápido compila as funções reais do código aplicado junto com `info-cleanup.c`, usando o tipo `glibtop_sysinfo` real e fontes simuladas, sem ler o hardware do operador. O teste completo da receita roda o Meson com Xvfb; ele não equivale a desenhar a tela no POCO.

O pacote `gnome-control-center-rodin` substitui o provedor de Settings **somente no root usado para o teste**; os arquivos do pacote normal `gnome-keybindings` não são redistribuídos. Nada é instalado automaticamente pela composição do Shell. Guarde o pacote Settings anterior antes de uma instalação voluntária. Depois, na sessão física do Rodin já identificada por seat e DSI, abra `gnome-control-center about`, compare a legenda e a cópia com os dados **da mesma sessão**. Para reverter, restaure o pacote original de Settings; nenhum hostname, dconf, serviço ou configuração do aparelho foi alterado pela correção. Não há build ARM64 ou recibo de DSI novo neste recorte.

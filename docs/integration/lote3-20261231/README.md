# Lote 3 · perfis reproduzíveis e limites de execução

**Somente para revisão**, não é release de sistema nem autorização para instalar/flashar. [Quadro de todas as 62 issues originais e prova por sessão](matriz-issues.md) · [Inventário dos pacotes medidos](artefatos.json).

Base imutável `ca182c96f28b74aa45eb41c036b3f8b3dc08c472`, árvore `d5565e4853e10092a6ac6af1350e396df7b33481`: só os dois pais [#137](https://github.com/Deivisan/rodin-mobile-shell/pull/137) (`dc1905bb`) e [#136](https://github.com/Deivisan/rodin-mobile-shell/pull/136) (`890e559b`), sem instalação ou merge em main. O diff para a base é **só este lote**. Não mesclar as fatias individuais por cima desta série. Revisões futuras: somente depois de integração expressamente autorizada dos antecessores e preservando os SHAs, pode-se reavaliar o alvo do PR; nada automático.

| Recorte incluído | Head exato |
|---|---|
| #132 | [`5259e1c2`](https://github.com/Deivisan/rodin-mobile-shell/commit/5259e1c2ebd59e18f9286230b922a54e3e38c723) |
| #140 | [`9abafdfd`](https://github.com/Deivisan/rodin-mobile-shell/commit/9abafdfd1f98972e9e15e9190fb22db9f2df108d) |
| #145 | [`5cfd4fc9`](https://github.com/Deivisan/rodin-mobile-shell/commit/5cfd4fc9be4add4ed48c01dbc673a345d603871a) |
| #134 | [`fc0ff191`](https://github.com/Deivisan/rodin-mobile-shell/commit/fc0ff1917e7c176b64e3653fab1f225e6e1799f2) |
| #139 | [`a5c65e3d`](https://github.com/Deivisan/rodin-mobile-shell/commit/a5c65e3df7703392fc3e6e8febec7c71d4500325) |
| #141 | [`f77091ea`](https://github.com/Deivisan/rodin-mobile-shell/commit/f77091ea91ac73ed52d38f525779035e22ecc347) |
| #138 | [`ff55c0b3`](https://github.com/Deivisan/rodin-mobile-shell/commit/ff55c0b3e31147536ed26f5f001ebc374a9f1928) |
| #144 | [`58ab5d8e`](https://github.com/Deivisan/rodin-mobile-shell/commit/58ab5d8ef291dcee9ab9b0f3de33c7e05caab598) |
| phosh | [`0a4b763f`](https://github.com/Deivisan/rodin-mobile-shell/commit/0a4b763f1cb7e5b7031c1708e717c9b023c623ae) |
| #146 | [`967b2f23`](https://github.com/Deivisan/rodin-mobile-shell/commit/967b2f23f97b0150ff67d2d15fa1e4571cca5d98) |
| #147 | [`6ba7ba5a`](https://github.com/Deivisan/rodin-mobile-shell/commit/6ba7ba5ac82bdbd0fa91c941a9569d1f939d64b9) |
| #148 | [`3685f16c`](https://github.com/Deivisan/rodin-mobile-shell/commit/3685f16c8ec7f64a8916831221804da62b494e20) |
| #149 | [`77583269`](https://github.com/Deivisan/rodin-mobile-shell/commit/7758326910ea7d2d6077391af340d32b2db81ec1) |

Árvore de fontes `090ff4d827ecbe29acf2a5a4a477a42ab0aa9d74` (antes deste caderno), 143 caminhos alterados sobre a base. O único conflito no ensaio de integração foi documental: #134 e #139 atualizavam a mesma fila de QtMir. A resolução preserva as duas linhas de resultado e remove a fila obsoleta, vinculando o recibo #141. Aplicados os mesmos critérios às ordens direta e inversa, obtém-se a mesma árvore. Os recortes de Lomiri #134/#139 são irmãos, não ancestrais de #141: os três permanecem na história. O pai Phosh combinado preserva #135, #142 e #143. Nenhuma revisão de origem é automaticamente fechada.

## O que mudou e o que não está pronto

- **Omarchy**: makepkg reproduz o perfil -17 do srcpkg em uma raiz sem checkout. Os 27 caminhos/bytes/modos do -16 foram preservados. Um byte alterado no tar é recusado. No overlay extraído: preparador + 20 QML compilados. Não leva binário Hyprland/Quickshell nem login stock.
- **KDE**: Colors adapta alvos de toque; KInfoCenter distingue fatos da sessão da identificação de hardware. O pacote chamado `6.8.4.r81-1` continua perfil/doctor da base #81, não uma compilação ARM de #132/#140. Reempacotado a partir da árvore conjunta: todos os 31 payloads iguais aos do pacote da lane; a assinatura/SHA da variante do ambiente não substitui o artefato de referência. A auditoria exigiu `kde-rodin-runtime=6.8.4.r81-1` e a closure de laboratório não tinha esse runtime nem `rodin-umbriel-bin=1.1.0-1`. Não contornar a falta desses pacotes via stock.
- **GNOME**: perfil separado, 10 arquivos, não fornece Mutter/Shell; exige `gnome-rodin-runtime=51.2.mobile.27.r129-1`. O teste de inventário de verdade não equivale a esse pacote ou a lock/GDM funcional.
- **Phosh**: locale pt-BR somente quando gerado, zona da barra por DSI/escala e modo ALPM que deixa o produtor exclusivamente com #133; a cópia só existe em bundle legado explicitamente isolado. No -2, remover apenas os arquivos de perfil no staging deixou todos os hashes do produtor inalterados. Sem `phosh-rodin-native=0.59.0` não há sessão instalável.
- **Lomiri**: de cinco arquivos de distribuição foram reunidos seis providers e 229 arquivos; sete módulos pkg-config com versão e 11 ELF AArch64 (closure de 64 ELFs). O solver rejeita módulo ausente ou versão divergente. Mir server/miroil/miral/mirwayland, Click, app-launch e URL dispatcher ainda faltam. Não copiar o Qt privado para o host nem distribuir esse estágio como shell instalado.
- **Waydroid e VLC**: leitura e piloto LMKD restritos a critérios da própria cápsula; check de import/fixture ou processo de PID1 não prova Android com janela. O VLC distingue a rota Qt/Wayland do fallback para outros outputs; um log bem-sucedido sem imagem ou som não passa o aceite físico. Os dois têm roteiro em source; nenhum teste real no aparelho foi feito pelo lote.

- **Glacier #148**: fonte correspondente da Home Glacier e do Lipstick, 6 patches e 8 hashes; tar de 4.778.403 B, SHA-256 `383c31ab17e9e29e2c2ab4dd9bddcd800c216be3a82c2c97e53fe9caf2cead1e`. O teste de package() depositou 48 arquivos de dados; **não** houve ALPM final ou shell executado a partir deste candidato. Nomes de dependência de ALARM não substituem ABI privada Qt6 exigida pelo runtime.
- **Wayfire #149**: perfil ALPM de 8.877 B, SHA-256 `283c753bf20783a06139fc191c3bdeacaf619e0652d865e6100e318b3ca13d53`. O parser real wf-config e o launcher GIO foram testados na bancada. Plano ALPM seco de 279 pacotes (206.023.418 B comprimidos), não instalação. Sem execução do compositor, DSI, GPU, digitação real ou portal comprovados.

**Gates combinados executados:** contrato transversal; piloto Waydroid R30 (6); VLC inspeção (4) e perfil (13); montagem Lomiri (6) e matriz de .pc com 14 negativos; inventários KDE, Phosh, GNOME contra o pacote real compartilhado; reconstrução do srcpkg Omarchy e negativo adulterado; gate sem runtime Glacier; perfil, launcher e parser nativo de configuração do Wayfire. **14 grupos passaram**. Os testes específicos das lanes citados nos documentos de origem não foram somados novamente. No diff de fontes antes desta documentação, 143 arquivos novos/modificados de conteúdo de texto e nenhum ELF, imagem ou credencial nos padrões de alta confiança da varredura; não significa certificação de ausência de qualquer dado sensível.

**Ownership por arquivo:** 16 arquivos ALPM identificados, 120 pares, 0 colisões de caminhos não-diretório nestes artefatos. Os 11 do lote 2 já trazem inventário e SHA; cada perfil novo foi lido de um .pkg real. Não afirmamos que todos os pacotes de todas as closures estejam disponíveis, extraídos e coinstaláveis. O pacote comum `rodin-host-capabilities` tem dono único e a closure continua sujeita às versões reais de Qt, KDE, GNOME, Phosh, launchers e ABI de GPU. Os pacotes independentes de upstream conservam avisos e licenças. Não há licença única do port: respeitar os notices da respectiva fonte antes de redistribuição; nenhum binário de terceiros novo foi enviado nesta branch.

**Aceite HW:** rodar uma única sessão gráfica por vez, em dispositivo disponível/autorizado e com rollback comprovado; não modificar kernel/slot para validar desktop. Nunca consultar a classe vendor `mi_display`: houve panic mesmo em leitura ([relato kernel #634](https://github.com/Deivisan/arch-linux-rodin/pull/634)). KMS 120/120 flips do laboratório R30 não certifica painel, entrada ou aceleração de nenhum dos novos candidatos.

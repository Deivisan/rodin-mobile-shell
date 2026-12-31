# #32: terminal com ç sem degradar comandos

O Stevia 0.59 usa um widget e um mapa de teclas **próprios** para terminais. Adicionar só o layout brasileiro comum não muda os botões exibidos no Foot. Com a primeira fonte XKB em `br`, este perfil carrega a variante de terminal com **ç/Ç** na fileira do meio, **/** na inferior e **|** no Shift. Os modos de símbolos e as ações da variante upstream são preservados. O menu continua identificando a superfície especial como terminal; outras fontes conservam o desenho original. Mudar a lista de fontes recarrega a variante. Isso não altera o mapa de um teclado físico.

No caminho sem text-input ativo, a tecla virtual precisa também do keysym. A posição de evdev `KEY_RO` não usada pelo mapa virtual original alimenta `<AB11>` (97 no XKB, 89 em evdev); Shift seleciona `Ç`. Tab, Escape e Ctrl+C continuam no mapa original.

Depois de aplicar os patches nos SHAs fixados, execute `python3 profiles/phosh-rodin/tests/terminal.py --source /caminho/stevia`. O gate ARM64 também verifica os mesmos bytes nos recursos do ELF. A prova é da resolução do mapa com libxkbcommon e do layout: não é um toque no Foot. No aparelho: digitar texto descartável como “ação / AÇÃO”, verificar Shift e atalhos no terminal, e medir se a fileira cabe no painel. Sem registrar entradas da sessão pessoal ou do PIN.

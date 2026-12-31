# Regras do projeto

1. **Repositórios externos são read-only.** Upstreams são apenas clonados no CI; configs pessoais de origem não são alteradas.
2. **Zero segredos.** Nada de credenciais, chaves, endereços de rede privada ou dados pessoais em código, docs, logs ou artefatos. Faça a varredura antes de cada push.
3. **Até 5 GitHub Actions em paralelo**: um workflow por stack, um job principal cada.
4. **Alvo `aarch64`** (Arch Linux ARM). Builds pesados só no CI, nunca na máquina de desenvolvimento.
5. **Medir antes de afirmar.** Marque o que é medido, o que é reportado e o que é inferência. Build verde não significa funciona no aparelho.
6. **Aparelho:** nada de flash, reboot, troca de slot ou escrita em armazenamento/partições sem autorização explícita.
7. Não instalar `mesa`/`llvm-libs` stock no aparelho (ver `packaging/notes-libglvnd-mesa-kbase.md`).

8. **Pré-requisito para qualquer shell/gerenciador de janelas móvel:** consulte o [contrato do hardware Rodin](docs/adaptacao-hardware-rodin.md) e seus IDs antes de acrescentar indicador, botão, perfil ou integração. No PR, liste fornecedor, evidência no alvo, negativo e fallback. Não oferecer uma ação por existir no Android, numa fixture ou num shell diferente.

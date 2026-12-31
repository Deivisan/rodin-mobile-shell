# Procedência (offline)

Foi baixado InRelease do Debian forky e verificado com GnuPG usando **somente** o keyring de distribuição presente no ambiente. As duas assinaturas deram Good signature; os fingerprints estão no lock. A origem do keyring é o sistema de bancada, não uma chave importada do próprio arquivo verificado.

O SHA-256 de Packages.xz e Sources.xz veio do InRelease assinado. Os índices foram obtidos pelos caminhos imutáveis `dists/forky/main/binary-arm64/by-hash/SHA256/<hash>` e `dists/forky/main/source/by-hash/SHA256/<hash>`; tamanho e digest conferidos. Cada payload do lock bateu com seu hash no índice. Foram usados `dpkg-deb -x` e `readelf -h/-d`, sem instalar pacotes. O source Debian 0.6.2-3 foi extraído com todos os patches Debian e recebeu o novo patch Rodin via quilt/dpkg-source; o modelo foi então compilado isoladamente.

Um futuro CI deve consultar o índice **atual** do Debian testando a versão/hashes fixados, ou usar um snapshot Debian que contenha exatamente os artefatos. O link de suíte é mutável; um índice posterior não é prova do lote anterior. Os hashes neste commit são recibos, não substituem a verificação de assinatura.

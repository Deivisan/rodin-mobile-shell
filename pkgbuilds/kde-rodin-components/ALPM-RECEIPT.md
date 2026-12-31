# r155 ALPM receipt

- Package: `kde-rodin-components-6.8.4.r155-1-aarch64.pkg.tar.zst`, 4351348 bytes.
- SHA256: `6505f4d030999fa0f79c90505afae2510edaf0502179724e2ccce46564914a94`.
- PKGBUILD sha: `e35b4ce9e269134ba2139a3fc1c1f58342c4c07f20c87a1b8692b54cf8f30b73`.
- Stage sha: `49624fa1bc24af2fd59ffa273abe1d8741f8e7a0b513d44a6a2bab8c3c0ace00`.
- makepkg 7.0.0, fakeroot 1.37.1.1, pacman 7.0.0 / libalpm 15, official Debian packages extracted and hash checked against authenticated package index. Private x86 host build config, CARCH=aarch64, no target binary executed, SOURCE_DATE_EPOCH=1798704000. No global installation.
- Two actual clean makepkg executions produced bit-identical package bytes. Real pacman -Qip: AArch64, exact dependency kde-rodin-runtime=6.8.4.r81-1, no provides/conflicts/replaces/installation script. 83 payload files compared byte-by-byte to the previously verified package fixture; 4 ELF files retain exact candidate SHA and executable mode; all archive entries uid/gid 0; makepkg-generated .PKGINFO, .BUILDINFO and .MTREE present.
- `--no-preserve=ownership` fixes source-ownership copying on FUSE-backed workspace. Actual makepkg/fakeroot generates package ownership; no payload bytes changed.
- Private payload only. Runtime execution, profile loader, DSI, and hardware remain NOT_TESTED. About Device remains excluded.

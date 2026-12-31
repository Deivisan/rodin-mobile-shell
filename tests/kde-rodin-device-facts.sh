#!/usr/bin/env bash
# Compile actual upstream CPUEntry (before/after) and test the canonical native identity.
set -euo pipefail
[[ $# == 2 ]] || { echo 'usage: kde-rodin-device-facts.sh KINFOCENTER_ABOUT_SRC HOST_CAPABILITIES_PKG' >&2; exit 2; }
src=$(realpath -- "$1");pkg=$(realpath -- "$2");repo=$(realpath -- "$(dirname "$0")/..")
# Allow privately extracted host dev headers; no global installation required.
: "${QT6_INCLUDE:=$(pkg-config --variable=includedir Qt6Core 2>/dev/null || :)}"
: "${KF6_INCLUDE:=/usr/include/KF6}"
: "${MOC:=/usr/lib/qt6/libexec/moc}"
tmp=$(mktemp -d);trap 'rm -rf -- "$tmp"' EXIT
export LC_ALL=C.UTF-8
mkdir -p "$tmp"/{before,after}/kcms/about-distro/src "$tmp/identity" "$tmp/contract" "$tmp/native"
(cd "$src"; sha256sum -c - <<'SHA'
005c325d34dede4d5889d242c1134fd094ec9b210a48d1fa3c360e9f2b3c91f1  CPUEntry.cpp
c316dc541427f3f4857f490ed80a6d3b95436554bbd7005f90f0c261db6b64e6  CPUEntry.h
e79e56e35e30cc5cfcc60b5e3293a4e3a4bd879a4abeeec6dc2b0943f93f358f  Entry.cpp
28b3119ecf7b25092f340b6fae1571db33ef127cb152071a7fcfde9ad0387213  Entry.h
5d52bfe817a7dbd05418198554426205cfce44cdab50b9e731fc4c0cc97a3b8f  FancyString.cpp
2e5e565166540e4b549dabb71e60f05ff42bd0cf519dc252eeb713a35b27e3c5  FancyString.h
2e3829c35246ee2defb252d11984bff3d9b282c3465d652589d57d892311d33b  main.cpp
fde42e68e7167257ccd9d270e13beeb1e8ad68c45a9c1c462278a71bd1b67aec  CMakeLists.txt
e955a09e48489d31f04d3338e18ec847b6f4df567a707093f37b10c4637319cb  MemoryEntry.cpp
SHA
)
for v in before after;do
  path="$tmp/$v/kcms/about-distro/src"
  cp "$src"/{CPUEntry.cpp,CPUEntry.h,Entry.cpp,Entry.h,FancyString.cpp,FancyString.h,MemoryEntry.cpp,main.cpp,CMakeLists.txt} "$path/"
done
(cd "$tmp/after"; patch --fuzz=0 --batch -p1 <"$repo/patches/kinfocenter/0001-rodin-device-facts.patch")
for f in export.py presentation.py catalog.json;do tar --zstd -xOf "$pkg" "usr/share/rodin-host-capabilities/$f" >"$tmp/contract/$f";done
(cd "$tmp/contract"; sha256sum -c - <<'SHA'
1ad3f68d180b365c28796bb40c7ef5748bf0e71dbe0b9dd3ac5cac083d61c815  export.py
612d6bdc1d4bbd9d80d9e6f4fad7282948a2aa1b243b5c6b06d166308558dd3c  presentation.py
87389a6f86eb02bcab1784ffd63c5168b6f0538f39d78811cdd31a17707aa756  catalog.json
SHA
)
# Exercise the exact canonical identity implementation using deliberately fake sysfs
# inputs. This fixture is never installed nor confused with a real phone receipt.
python3 -I -B - "$tmp" <<'PY'
from pathlib import Path
import json,sys
base=Path(sys.argv[1]);sys.path.insert(0,str(base/'contract'))
from export import native_identity,read_json,ROOT
target=read_json(ROOT/'catalog.json')['target']
root=base/'native'
def write(p,v):
    file=root/p;file.parent.mkdir(parents=True,exist_ok=True);file.write_text(v)
for p,v in {'etc/os-release':'ID=archarm\n','proc/self/mountinfo':'30 20 8:94 / / rw - ext4 /dev/sdc94 rw\n',
 'proc/1/comm':'systemd','etc/rodin-persist-marker':'rodin-arch-root94-populated-2026-12-25',
 'proc/sys/kernel/osrelease':'6.6.166-android15-8-maybe-dirty-rodin-arch1','run/rodin-boot-tag':'015870cf3f8a4237',
 'sys/firmware/devicetree/base/compatible':'mediatek,mt6899\0'}.items():write(p,v)
for name,model in [('global','POCO X7 Pro Global\0'),('generic','MT6899\0'),('wrong','POCO X7 Pro Global\0')]:
    write('sys/firmware/devicetree/base/model',model)
    if name=='wrong':write('run/rodin-boot-tag','wrong')
    obj=native_identity(root,target)
    assert (obj is not None)==(name!='wrong'),obj
    (base/'identity'/f'{name}.json').write_text(json.dumps(obj))
PY
cat >"$tmp/identity/two.xml" <<'XML'
<machine>
 <device udi="/org/kde/solid/fakehw/computer"><property key="name">Fixture</property></device>
 <device udi="/org/kde/solid/fakehw/cpu0"><property key="name">Fixture CPU</property><property key="product">Fixture CPU</property><property key="interfaces">Processor</property><property key="parent">/org/kde/solid/fakehw/computer</property></device>
 <device udi="/org/kde/solid/fakehw/cpu1"><property key="name">Fixture CPU</property><property key="product">Fixture CPU</property><property key="interfaces">Processor</property><property key="parent">/org/kde/solid/fakehw/computer</property></device>
</machine>
XML
for v in before after;do
   path="$tmp/$v/kcms/about-distro/src"
   "$MOC" -I"$QT6_INCLUDE" -I"$QT6_INCLUDE/QtCore" -I"$KF6_INCLUDE/KI18n" "$path/Entry.h" -o "$path/moc_Entry.cpp"
   flags=(); [[ $v != after ]] || flags+=(-DRODIN_DEVICE_CANDIDATE)
   "${CXX:-c++}" -std=c++17 -fPIC "${flags[@]}" -DTRANSLATION_DOMAIN='"kcm_about-distro"' \
     -I"$QT6_INCLUDE" -I"$QT6_INCLUDE/QtCore" -I"$KF6_INCLUDE/KI18n" -I"$KF6_INCLUDE/Solid" -I"$path" \
     "$path"/{CPUEntry.cpp,Entry.cpp,FancyString.cpp} "$repo/tests/kde-rodin-device-facts.cpp" -o "$tmp/$v/probe" \
     -l:libQt6Core.so.6 -l:libKF6Solid.so.6 -l:libKF6I18n.so.6
   prefix=(bwrap --die-with-parent --tmpfs / --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --proc /proc --dev /dev --tmpfs /tmp --ro-bind "$tmp/identity" /identity --ro-bind "$tmp/$v/probe" /probe --clearenv --setenv HOME /tmp --setenv LC_ALL C.UTF-8)
   # Real Solid with no processor devices inside this isolated namespace, then
   # its own fakehw backend with two actual framework records.
   no=$("${prefix[@]}" -- /probe); test=$("${prefix[@]}" --setenv SOLID_FAKEHW /identity/two.xml -- /probe)
   echo "$v: $no";echo "$v: $test"
   if [[ $v == before ]];then
     grep -q 'solid=0.*valid=0.*value=$' <<<"$no"
   else
     grep -q 'solid=0.*valid=1.*label=Logical CPUs available to this session: value=[1-9]' <<<"$no"
     # Mount the authentic pinned package, but inside a non-native namespace.
     # Actual subprocess runs native_identity(/) and must not see Rodin identity.
     mounted=("${prefix[@]}" --tmpfs /usr/share --ro-bind "$tmp/contract" /usr/share/rodin-host-capabilities)
     native=$("${mounted[@]}" -- /usr/bin/python3 -I -B -c "import sys,json;from pathlib import Path;sys.path.insert(0,'/usr/share/rodin-host-capabilities');from export import native_identity,read_json,ROOT;print(json.dumps(native_identity(Path('/'),read_json(ROOT/'catalog.json')['target'])))")
     [[ "$native" == null ]]
     installed=$("${mounted[@]}" -- /probe)
     grep -q 'PASS pinned native_identity fixture' <<<"$installed"
     echo 'PASS pinned native_identity executable in non-native session returns unverified'
   fi
   grep -q 'solid=2.*valid=1.*value=2 × Fixture CPU' <<<"$test"
done
echo 'PASS actual CPUEntry before/after + canonical native identity fixtures; no hardware'

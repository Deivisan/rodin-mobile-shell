Name: sailfish-rodin
Version: 0.1.0
Release: 1
Summary: Staged POCO X7 Pro adaptation inputs for Sailfish community port validation
License: MIT
BuildArch: noarch
Source0: 99-sailfish-rodin.ini
Source1: panel-profile.json
Source2: SilicaMetrics.qml
Source3: LICENSE
AutoReqProv: no

%description
Declarative, inactive device overlay and UI calibration probe for Rodin.
No Jolla binaries, operating system, boot image, vendor partition or apps.
A maintainer must select the overlay only for the native internal panel.

%install
dst=%{buildroot}%{_datadir}/sailfish-rodin
install -Dm644 %{SOURCE0} "$dst/sparse/etc/dconf/db/vendor.d/99-sailfish-rodin.ini"
install -Dm644 %{SOURCE1} "$dst/panel-profile.json"
install -Dm644 %{SOURCE2} "$dst/qa/SilicaMetrics.qml"
install -Dm644 %{SOURCE3} "$dst/LICENSE"

%files
%{_datadir}/sailfish-rodin

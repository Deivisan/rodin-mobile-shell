#!/usr/bin/env bash
# Launch one private system-bus view for an experimental mobile shell.
# Deliberately do not expose secrets, mutation or arbitrary saved profile contents.
set -euo pipefail
if [[ $# -lt 3 || $2 != unix:path=* || $3 != /* ]]; then
    echo 'usage: plasma-nm-readonly-proxy.sh /path/to/xdg-dbus-proxy unix:path=/source/bus /private/proxy/socket [exact-active-profile-path ...]' >&2
    exit 64
fi
proxy=$1
source_address=$2
socket=$3
shift 3
[[ -x "$proxy" && ! -e "$socket" ]] || exit 65
name=org.freedesktop.NetworkManager
nm=/org/freedesktop/NetworkManager
rules=("--filter" "--see=$name")
# Properties.Get/GetAll and Introspection only on the public state objects;
# exact method rules exclude Properties.Set, Settings.GetSecrets, Connect,
# ActivateConnection, DeactivateConnection, RequestScan, and other mutations.
for path in "$nm" "$nm/Devices/*" "$nm/ActiveConnection/*" "$nm/AccessPoint/*"; do
    for method in org.freedesktop.DBus.Properties.Get org.freedesktop.DBus.Properties.GetAll org.freedesktop.DBus.Introspectable.Introspect; do
        rules+=("--call=$name=$method@$path")
    done
    rules+=("--broadcast=$name=org.freedesktop.DBus.Properties.PropertiesChanged@$path")
done
for method in GetDevices GetAllDevices GetDeviceByIpIface GetPermissions; do
    rules+=("--call=$name=$name.$method@$nm")
done
for method in GetAccessPoints GetAllAccessPoints; do
    rules+=("--call=$name=$name.Device.Wireless.$method@$nm/Devices/*")
done
for sig in DeviceAdded DeviceRemoved StateChanged; do
    rules+=("--broadcast=$name=$name.$sig@$nm")
done
for sig in AccessPointAdded AccessPointRemoved; do
    rules+=("--broadcast=$name=$name.Device.Wireless.$sig@$nm/Devices/*")
done
rules+=("--broadcast=$name=$name.Device.StateChanged@$nm/Devices/*")
# NetworkManagerQt 6.33 requires active connection profile objects, otherwise
# ActiveConnection::propertyChanged can dereference a null Connection pointer.
# GetSettings is explicitly non-secret per NM DBus spec; only grant paths for
# connections already active at launch. The Settings root exposes object paths
# and basic read-only properties, not arbitrary profile contents.
if (( $# )); then
    settings="$nm/Settings"
    for method in org.freedesktop.DBus.Properties.Get org.freedesktop.DBus.Properties.GetAll org.freedesktop.DBus.Introspectable.Introspect; do
        rules+=("--call=$name=$method@$settings")
    done
    for path in "$@"; do
        [[ "$path" =~ ^/org/freedesktop/NetworkManager/Settings/[0-9]+$ ]] || exit 66
        rules+=("--call=$name=$name.Settings.Connection.GetSettings@$path")
        rules+=("--call=$name=org.freedesktop.DBus.Properties.Get@$path" "--call=$name=org.freedesktop.DBus.Properties.GetAll@$path" "--call=$name=org.freedesktop.DBus.Introspectable.Introspect@$path")
        rules+=("--broadcast=$name=$name.Settings.Connection.Updated@$path" "--broadcast=$name=$name.Settings.Connection.Removed@$path")
    done
fi
exec "$proxy" "$source_address" "$socket" "${rules[@]}"

// SPDX-License-Identifier: MIT
/* Link both actual provider libraries; don't start apps or invoke DBus services. */
#include <lomiri-app-launch.h>
#include <lomiri-url-dispatcher.h>
#include <stdio.h>

int main(void) {
    GPid (*volatile primary_pid)(const gchar *) = lomiri_app_launch_get_primary_pid;
    void (*volatile send_url)(const gchar *, LomiriURLDispatchCallback, gpointer) =
        lomiri_url_dispatch_send;
    if (!primary_pid || !send_url) return 1;
    puts("APP_PROVIDER_NATIVE_LINK_PASS_ONLY");
    return 0;
}

// SPDX-License-Identifier: MIT
#include <glib-object.h>
#include <click.h>

int main(void)
{
    // Type registration only; never instantiate a Click database, run a hook or install an app.
    GType t = click_db_get_type();
    return g_type_is_a(t, G_TYPE_OBJECT) ? 0 : 3;
}

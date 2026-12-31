/* Compile against the real prepared wvkbd trees, not a mock keyboard. */
#include <assert.h>
#include <linux/input-event-codes.h>
#include <stdio.h>
#include <string.h>
#define LAYOUT "layout.rodinbr.h"
#include "keyboard.h"

int main(void) {
    int cedilla=0, ctrl=0, esc=0, tab=0, c=0, compose=0, row=0;
    double width=0;
    for (const struct key *k=keys_full;k->type!=Last;++k) {
        if (k->type==EndRow) {
            if (row==3) assert(width == 10.0);
            width=0; row++; continue;
        }
        width+=k->width;
        if (k->type==Copy && !strcmp(k->label,"ç")) {
            assert(!strcmp(k->shift_label,"Ç") && k->code==0xe7 &&
                   k->code_mod==0xc7 && k->width==1.0 && row==3);
            cedilla++;
        }
        if (k->type==Mod && k->code==Ctrl) ctrl++;
        if (k->type==Code && k->code==KEY_ESC) esc++;
        if (k->type==Code && k->code==KEY_TAB) tab++;
        if (k->type==Code && k->code==KEY_C) c++;
        if (k->type==Compose) compose++;
    }
    assert(cedilla==1 && ctrl && esc && tab && c && compose);
    puts("pt-BR ç/Ç direct, row width=10; Ctrl/C, Esc, Tab and Compose preserved");
}

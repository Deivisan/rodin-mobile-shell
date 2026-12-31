/* SPDX-License-Identifier: MIT
 * Resolve (do not render) the authentic LGPL Lipstick library, with QT5 loaded
 * by its own Sailfish loader. A PASS is not a booted OS or a compositor. */
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    void *lib=dlopen("liblipstick-qt5.so.0",RTLD_NOW | RTLD_LOCAL);
    if (!lib) {fprintf(stderr,"FAIL Lipstick: %s\n",dlerror());return 1;}
    void *qt=dlopen("libQt5Core.so.5",RTLD_NOW | RTLD_NOLOAD);
    if (!qt) {fprintf(stderr,"FAIL Qt5Core: %s\n",dlerror());return 2;}
    const char *(*ver)(void)=(const char *(*)(void))dlsym(qt,"_Z8qVersionv");
    // Qt may export its public qVersion() symbol with C linkage.
    if(!ver) ver=(const char *(*)(void))dlsym(qt,"qVersion");
    if(!ver || !ver() || strcmp(ver(),"5.6.3")) return 3;
    printf("PASS: QtCore qVersion=%s; liblipstick-qt5.so.0 loaded RTLD_NOW\n",ver());
    return 0;
}

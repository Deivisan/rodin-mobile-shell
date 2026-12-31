CC ?= cc
SCANNER ?= wayland-scanner
PROTOCOLS ?= $(shell pkg-config --variable=pkgdatadir wayland-protocols)
WAYLAND := $(shell pkg-config --cflags --libs wayland-client)
XDG := $(PROTOCOLS)/stable/xdg-shell/xdg-shell.xml

all: rodin-cage-marker

xdg-shell-client.h: $(XDG)
	$(SCANNER) client-header "$<" $@
xdg-shell-protocol.c: $(XDG)
	$(SCANNER) private-code "$<" $@
rodin-cage-marker: marker.c xdg-shell-client.h xdg-shell-protocol.c
	$(CC) $(CPPFLAGS) $(CFLAGS) -std=c11 -Wall -Wextra -Wno-unused-parameter marker.c xdg-shell-protocol.c $(LDFLAGS) $(WAYLAND) -o $@

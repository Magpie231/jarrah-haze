# jarrah-haze wisp overlay: a zwlr_layer_shell_v1 client (EGL / GLES 3).
#   make            build/jarrah-haze-wisp-overlay
#   make selftest   build, then prove alpha == 0.0 inside window interiors (no compositor needed)
# Needs: cc, wayland-scanner, libwayland-dev, libwayland-egl, libegl-dev, libgles-dev.
B := build
PKGS := wayland-client wayland-egl egl glesv2
CFLAGS ?= -O2
CFLAGS += -std=c11 -Wall -Wextra -Werror -D_POSIX_C_SOURCE=200809L $(shell pkg-config --cflags $(PKGS)) -I$(B)
LDLIBS := $(shell pkg-config --libs $(PKGS)) -lm
PROTO := wlr-layer-shell-unstable-v1 xdg-shell

$(B)/jarrah-haze-wisp-overlay: wisp-overlay.c $(B)/wisp_frag.h $(PROTO:%=$(B)/%.c) $(PROTO:%=$(B)/%.h)
	$(CC) $(CFLAGS) -o $@ wisp-overlay.c $(PROTO:%=$(B)/%.c) $(LDLIBS)

$(B)/%.h: protocol/%.xml | $(B)
	wayland-scanner client-header $< $@
$(B)/%.c: protocol/%.xml | $(B)
	wayland-scanner private-code $< $@
# the fragment shader, as a C string
$(B)/wisp_frag.h: wisp.frag | $(B)
	sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' -e 's/^/"/' -e 's/$$/\\n"/' $< > $@
$(B):
	mkdir -p $(B)

selftest: $(B)/jarrah-haze-wisp-overlay
	$(B)/jarrah-haze-wisp-overlay --selftest
clean:
	rm -rf $(B)
.PHONY: selftest clean

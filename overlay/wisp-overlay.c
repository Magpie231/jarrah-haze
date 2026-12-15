/* jarrah-haze-wisp-overlay — the top click-through wisp layer (CONTRACT.md 5.3.3 (2)).
 *
 * A zwlr_layer_shell_v1 client on one output (DP-1), OVERLAY layer, anchored to all four edges,
 * exclusive zone -1, no keyboard interactivity, and an EMPTY wl_region as its input region, so
 * every pointer and touch event falls through to whatever is underneath.
 *
 * Window rects come from the KWin bridge: NDJSON on $XDG_RUNTIME_DIR/jarrah-haze-kwin.sock.
 * wisp.frag turns them into smoke that exists only in a 96 px halo around the windows and is
 * exactly transparent inside every window's interior.
 *
 * Sleep: with no windows on the output, with a fullscreen window on it, or with the bridge
 * unreachable, there is no surface at all. The layer surface and its buffers are destroyed and
 * the process blocks in poll(): the compositor has nothing to blend and the GPU nothing to do.
 * Awake, it draws 30 frames a second, and only the quads that cover the halos.
 *
 *   --output NAME   the output to sit on (default DP-1)
 *   --selftest      no compositor: render test layouts offscreen and verify, pixel by pixel,
 *                   alpha == 0 in every interior and beyond the halo; exit status says which
 */
#include <errno.h>
#include <math.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <wayland-client.h>
#include <wayland-egl.h>

#include "wlr-layer-shell-unstable-v1.h"

static const char FRAG[] =
#include "wisp_frag.h"
    ;
static const char VERT[] =
    "#version 300 es\n"
    "in vec2 aPos;\n"
    "void main() { gl_Position = vec4(aPos, 0.0, 1.0); }\n";

#define MAX_WINDOWS 16
#define HALO 96.0f
#define FRAME_MS 33

struct window { float x, y, w, h, vx, vy, titlebar; bool fullscreen; };
struct scene { int n; bool fullscreen; struct window win[MAX_WINDOWS]; };

/* ------------------------------------------------------------------ the bridge's JSON
 * One frame per line, schema fixed by CONTRACT.md 5.3.2. A small scanner is enough: find the
 * windows array, walk its objects (strings are skipped properly: KWin ids contain braces), and
 * read the keys this program uses. */
static const char *skip_string(const char *p) {         /* p at the opening quote */
    for (++p; *p && *p != '"'; ++p)
        if (*p == '\\' && p[1])
            ++p;
    return *p ? p + 1 : p;
}
static const char *find_key(const char *p, const char *end, const char *key) {
    size_t n = strlen(key);
    while (p < end) {
        if (*p == '"') {
            const char *q = skip_string(p);
            if ((size_t)(q - p) == n + 2 && !memcmp(p + 1, key, n)) {
                while (q < end && (*q == ' ' || *q == ':'))
                    ++q;
                return q;
            }
            p = q;
            if (p < end && *p == ':') {                  /* some other key: step over a string value */
                ++p;
                while (p < end && *p == ' ')
                    ++p;
                if (p < end && *p == '"')
                    p = skip_string(p);
            }
        } else {
            ++p;
        }
    }
    return NULL;
}
static float num(const char *obj, const char *end, const char *key) {
    const char *v = find_key(obj, end, key);
    return v ? strtof(v, NULL) : 0.0f;
}
static bool flag(const char *obj, const char *end, const char *key) {
    const char *v = find_key(obj, end, key);
    return v && !strncmp(v, "true", 4);
}
static bool parse_frame(const char *line, struct scene *out) {
    const char *end = line + strlen(line);
    const char *p = find_key(line, end, "windows");
    if (!p || *p != '[')
        return false;
    out->n = 0;
    out->fullscreen = false;
    for (++p; p < end && *p != ']';) {
        if (*p != '{') { ++p; continue; }
        const char *q = p + 1;
        while (q < end && *q != '}')
            q = *q == '"' ? skip_string(q) : q + 1;
        if (q >= end)
            return false;
        if (!flag(p, q, "minimized") && out->n < MAX_WINDOWS) {
            struct window *w = &out->win[out->n++];
            w->x = num(p, q, "x"); w->y = num(p, q, "y"); w->w = num(p, q, "w"); w->h = num(p, q, "h");
            w->vx = num(p, q, "vx"); w->vy = num(p, q, "vy");
            w->titlebar = num(p, q, "titlebar_h");
            w->fullscreen = flag(p, q, "fullscreen");
            out->fullscreen |= w->fullscreen;
        }
        p = q + 1;
    }
    return true;
}

/* ------------------------------------------------------------------ drawing */
struct gl { GLuint prog, vbo; GLint res, time, count, frame, client, speed; };

static GLuint compile(GLenum type, const char *src) {
    GLuint s = glCreateShader(type);
    glShaderSource(s, 1, &src, NULL);
    glCompileShader(s);
    GLint ok = 0;
    glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
    if (!ok) {
        char log[2048];
        glGetShaderInfoLog(s, sizeof log, NULL, log);
        fprintf(stderr, "wisp-overlay: shader: %s\n", log);
        exit(1);
    }
    return s;
}
static void gl_init(struct gl *g) {
    g->prog = glCreateProgram();
    glAttachShader(g->prog, compile(GL_VERTEX_SHADER, VERT));
    glAttachShader(g->prog, compile(GL_FRAGMENT_SHADER, FRAG));
    glBindAttribLocation(g->prog, 0, "aPos");
    glLinkProgram(g->prog);
    GLint ok = 0;
    glGetProgramiv(g->prog, GL_LINK_STATUS, &ok);
    if (!ok) { fprintf(stderr, "wisp-overlay: shader link failed\n"); exit(1); }
    g->res = glGetUniformLocation(g->prog, "uRes");
    g->time = glGetUniformLocation(g->prog, "uTime");
    g->count = glGetUniformLocation(g->prog, "uCount");
    g->frame = glGetUniformLocation(g->prog, "uFrame");
    g->client = glGetUniformLocation(g->prog, "uClient");
    g->speed = glGetUniformLocation(g->prog, "uSpeed");
    glGenBuffers(1, &g->vbo);
}
/* The scene in pixels: frame and client rects per window. */
static void rects(const struct scene *sc, int W, int H, float *frame, float *client, float *speed) {
    for (int i = 0; i < sc->n; ++i) {
        const struct window *w = &sc->win[i];
        float x0 = w->x * W, y0 = w->y * H, x1 = (w->x + w->w) * W, y1 = (w->y + w->h) * H;
        frame[4 * i] = x0; frame[4 * i + 1] = y0; frame[4 * i + 2] = x1; frame[4 * i + 3] = y1;
        client[4 * i] = x0; client[4 * i + 1] = fminf(y0 + w->titlebar * H, y1); client[4 * i + 2] = x1; client[4 * i + 3] = y1;
        speed[i] = fminf(1.0f, hypotf(w->vx, w->vy) * 2.5f);
    }
}
/* Clear to transparent, then shade one quad per window: its frame grown by the halo. Pixels
 * outside every quad are never shaded; where quads overlap, the shader gives the same answer. */
static void draw(const struct gl *g, const struct scene *sc, int W, int H, float t) {
    float frame[4 * MAX_WINDOWS], client[4 * MAX_WINDOWS], speed[MAX_WINDOWS], verts[12 * MAX_WINDOWS];
    rects(sc, W, H, frame, client, speed);
    glViewport(0, 0, W, H);
    glDisable(GL_BLEND);
    glClearColor(0, 0, 0, 0);
    glClear(GL_COLOR_BUFFER_BIT);
    if (sc->n == 0)
        return;
    for (int i = 0; i < sc->n; ++i) {
        float x0 = (frame[4 * i] - HALO - 1) / W * 2 - 1, x1 = (frame[4 * i + 2] + HALO + 1) / W * 2 - 1;
        float y0 = 1 - (frame[4 * i + 1] - HALO - 1) / H * 2, y1 = 1 - (frame[4 * i + 3] + HALO + 1) / H * 2;
        float q[12] = { x0, y0, x1, y0, x0, y1, x1, y0, x1, y1, x0, y1 };
        memcpy(verts + 12 * i, q, sizeof q);
    }
    glUseProgram(g->prog);
    glUniform2f(g->res, (float)W, (float)H);
    glUniform1f(g->time, t);
    glUniform1i(g->count, sc->n);
    glUniform4fv(g->frame, sc->n, frame);
    glUniform4fv(g->client, sc->n, client);
    glUniform1fv(g->speed, sc->n, speed);
    glBindBuffer(GL_ARRAY_BUFFER, g->vbo);
    glBufferData(GL_ARRAY_BUFFER, (GLsizeiptr)(sizeof(float) * 12 * sc->n), verts, GL_STREAM_DRAW);
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, NULL);
    glDrawArrays(GL_TRIANGLES, 0, 6 * sc->n);
}

static EGLContext egl_context(EGLDisplay dpy, EGLConfig cfg) {
    static const EGLint attrs[] = { EGL_CONTEXT_MAJOR_VERSION, 3, EGL_NONE };
    eglBindAPI(EGL_OPENGL_ES_API);
    EGLContext ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, attrs);
    if (ctx == EGL_NO_CONTEXT) { fprintf(stderr, "wisp-overlay: no GLES 3 context (EGL 0x%x)\n", eglGetError()); exit(1); }
    return ctx;
}

/* ------------------------------------------------------------------ --selftest */
static float cpu_box(float px, float py, const float *r) {
    float dx = fmaxf(r[0] - px, px - r[2]), dy = fmaxf(r[1] - py, py - r[3]);
    float ox = fmaxf(dx, 0), oy = fmaxf(dy, 0);
    return hypotf(ox, oy) + fminf(fmaxf(dx, dy), 0);
}
static int selftest(void) {
    enum { W = 3840, H = 2160 };
    EGLDisplay dpy = eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, NULL);
    if (dpy == EGL_NO_DISPLAY || !eglInitialize(dpy, NULL, NULL)) { fprintf(stderr, "selftest: no surfaceless EGL display\n"); return 2; }
    EGLContext ctx = egl_context(dpy, EGL_NO_CONFIG_KHR);
    if (!eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx)) { fprintf(stderr, "selftest: surfaceless context refused\n"); return 2; }
    GLuint tex, fbo;
    glGenTextures(1, &tex);
    glBindTexture(GL_TEXTURE_2D, tex);
    glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, W, H);
    glGenFramebuffers(1, &fbo);
    glBindFramebuffer(GL_FRAMEBUFFER, fbo);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, tex, 0);
    if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) { fprintf(stderr, "selftest: framebuffer incomplete\n"); return 2; }
    struct gl g;
    gl_init(&g);

    /* Layouts: a terminal-sized window; two overlapping; one against the screen edge; one small;
     * one being dragged; a maximised one. Fractional positions, as KWin can produce. */
    static const struct scene layouts[] = {
        { 1, false, { { 0.2001f, 0.1503f, 0.3207f, 0.4011f, 0, 0, 0.0162f, false } } },
        { 5, false, { { 0.1000f, 0.1000f, 0.3000f, 0.5000f, 0, 0, 0.0162f, false },
                      { 0.3013f, 0.3331f, 0.3500f, 0.4500f, 0, 0, 0.0162f, false },
                      { 0.0000f, 0.7000f, 0.1500f, 0.3000f, 0, 0, 0.0162f, false },
                      { 0.8200f, 0.0500f, 0.0500f, 0.0500f, 0, 0, 0.0000f, false },
                      { 0.6007f, 0.5503f, 0.2500f, 0.3000f, 1.5f, -0.8f, 0.0162f, false } } },
        { 1, false, { { 0.0f, 0.0f, 1.0f, 0.98f, 0, 0, 0.0162f, false } } },
        { 0, false, { { 0, 0, 0, 0, 0, 0, 0, false } } },
    };
    uint8_t *px = malloc((size_t)W * H * 4);
    long interior = 0, interior_bad = 0, far = 0, far_bad = 0, lit = 0, checked = 0;
    int max_alpha = 0, unpremultiplied = 0;
    for (size_t l = 0; l < sizeof layouts / sizeof *layouts; ++l) {
        const struct scene *sc = &layouts[l];
        float frame[4 * MAX_WINDOWS], client[4 * MAX_WINDOWS], speed[MAX_WINDOWS];
        rects(sc, W, H, frame, client, speed);
        for (int k = 0; k < 3; ++k) {
            draw(&g, sc, W, H, 7.3f + 211.7f * (float)k);
            glReadPixels(0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, px);
            for (int y = 0; y < H; ++y) {
                const uint8_t *row = px + (size_t)(H - 1 - y) * W * 4;      /* GL rows run bottom-up */
                for (int x = 0; x < W; ++x) {
                    const uint8_t *c = row + 4 * x;
                    float cx = x + 0.5f, cy = y + 0.5f, s = 1e9f;
                    bool inside = false;
                    for (int i = 0; i < sc->n; ++i) {
                        const float *r = client + 4 * i;
                        inside |= cx > r[0] && cy > r[1] && cx < r[2] && cy < r[3];
                        s = fminf(s, cpu_box(cx, cy, frame + 4 * i));
                    }
                    bool zero = !(c[0] | c[1] | c[2] | c[3]);
                    ++checked;
                    if (inside) { ++interior; interior_bad += !zero; }
                    else if (s > HALO + 0.01f) { ++far; far_bad += !zero; }
                    else if (c[3]) { ++lit; if (c[3] > max_alpha) max_alpha = c[3]; }
                    unpremultiplied += c[0] > c[3] || c[1] > c[3] || c[2] > c[3];
                }
            }
        }
    }
    free(px);
    printf("selftest: %ld pixels over %zu layouts x 3 times at %dx%d\n", checked, sizeof layouts / sizeof *layouts, W, H);
    printf("  window interior (d_px < 0): %ld pixels, %ld with any non-zero channel\n", interior, interior_bad);
    printf("  beyond the %.0f px halo:      %ld pixels, %ld with any non-zero channel\n", HALO, far, far_bad);
    printf("  in the halo:                %ld pixels carry smoke, peak alpha %.3f\n", lit, max_alpha / 255.0);
    bool ok = interior > 0 && interior_bad == 0 && far_bad == 0 && lit > 10000 && max_alpha <= 128 && unpremultiplied == 0;
    printf("selftest: %s\n", ok ? "PASS: alpha == 0.0 inside every window interior" : "FAIL");
    return ok ? 0 : 1;
}

/* ------------------------------------------------------------------ the Wayland client */
static struct {
    struct wl_display *display;
    struct wl_compositor *compositor;
    struct zwlr_layer_shell_v1 *shell;
    struct wl_output *output;           /* the one whose name matches */
    uint32_t output_id;
    const char *want_output;
    bool output_gone;

    struct wl_surface *surface;
    struct zwlr_layer_surface_v1 *layer;
    struct wl_egl_window *egl_window;
    EGLSurface egl_surface;
    int width, height;
    bool configured, closed;

    EGLDisplay egl;
    EGLConfig config;
    EGLContext context;
    struct gl gl;
    bool gl_ready;
} app = { .egl_surface = EGL_NO_SURFACE };

struct pending_output { struct wl_output *out; uint32_t id; };

static void out_geometry(void *d, struct wl_output *o, int32_t x, int32_t y, int32_t pw, int32_t ph, int32_t sub,
                         const char *make, const char *model, int32_t tr) {
    (void)d; (void)o; (void)x; (void)y; (void)pw; (void)ph; (void)sub; (void)make; (void)model; (void)tr;
}
static void out_mode(void *d, struct wl_output *o, uint32_t f, int32_t w, int32_t h, int32_t r) { (void)d; (void)o; (void)f; (void)w; (void)h; (void)r; }
static void out_done(void *d, struct wl_output *o) { (void)d; (void)o; }
static void out_scale(void *d, struct wl_output *o, int32_t s) { (void)d; (void)o; (void)s; }
static void out_name(void *data, struct wl_output *o, const char *name) {
    struct pending_output *p = data;
    if (!app.output && !strcmp(name, app.want_output)) {
        app.output = o;
        app.output_id = p->id;
    }
}
static void out_description(void *d, struct wl_output *o, const char *s) { (void)d; (void)o; (void)s; }
static const struct wl_output_listener output_listener = { out_geometry, out_mode, out_done, out_scale, out_name, out_description };

static void global_add(void *data, struct wl_registry *reg, uint32_t id, const char *iface, uint32_t version) {
    (void)data;
    if (!strcmp(iface, wl_compositor_interface.name)) {
        app.compositor = wl_registry_bind(reg, id, &wl_compositor_interface, 4);
    } else if (!strcmp(iface, zwlr_layer_shell_v1_interface.name)) {
        app.shell = wl_registry_bind(reg, id, &zwlr_layer_shell_v1_interface, version < 4 ? version : 4);
    } else if (!strcmp(iface, wl_output_interface.name) && version >= 4) {
        struct pending_output *p = calloc(1, sizeof *p);
        p->id = id;
        p->out = wl_registry_bind(reg, id, &wl_output_interface, 4);
        wl_output_add_listener(p->out, &output_listener, p);
    }
}
static void global_remove(void *data, struct wl_registry *reg, uint32_t id) {
    (void)data; (void)reg;
    if (app.output && id == app.output_id)
        app.output_gone = true;
}
static const struct wl_registry_listener registry_listener = { global_add, global_remove };

static void layer_configure(void *data, struct zwlr_layer_surface_v1 *layer, uint32_t serial, uint32_t w, uint32_t h) {
    (void)data;
    zwlr_layer_surface_v1_ack_configure(layer, serial);
    if (w == 0 || h == 0)
        return;
    if (!app.egl_window) {
        app.egl_window = wl_egl_window_create(app.surface, (int)w, (int)h);
        app.egl_surface = eglCreateWindowSurface(app.egl, app.config, (EGLNativeWindowType)app.egl_window, NULL);
        if (app.egl_surface == EGL_NO_SURFACE) { fprintf(stderr, "wisp-overlay: no EGL surface (0x%x)\n", eglGetError()); exit(1); }
    } else if ((int)w != app.width || (int)h != app.height) {
        wl_egl_window_resize(app.egl_window, (int)w, (int)h, 0, 0);
    }
    app.width = (int)w;
    app.height = (int)h;
    app.configured = true;
}
static void layer_closed(void *data, struct zwlr_layer_surface_v1 *layer) { (void)data; (void)layer; app.closed = true; }
static const struct zwlr_layer_surface_v1_listener layer_listener = { layer_configure, layer_closed };

static void surface_create(void) {
    app.surface = wl_compositor_create_surface(app.compositor);
    app.layer = zwlr_layer_shell_v1_get_layer_surface(app.shell, app.surface, app.output,
                                                      ZWLR_LAYER_SHELL_V1_LAYER_OVERLAY, "jarrah-haze-wisp");
    zwlr_layer_surface_v1_add_listener(app.layer, &layer_listener, NULL);
    zwlr_layer_surface_v1_set_anchor(app.layer, ZWLR_LAYER_SURFACE_V1_ANCHOR_TOP | ZWLR_LAYER_SURFACE_V1_ANCHOR_BOTTOM
                                                    | ZWLR_LAYER_SURFACE_V1_ANCHOR_LEFT | ZWLR_LAYER_SURFACE_V1_ANCHOR_RIGHT);
    zwlr_layer_surface_v1_set_size(app.layer, 0, 0);
    zwlr_layer_surface_v1_set_exclusive_zone(app.layer, -1);
    zwlr_layer_surface_v1_set_keyboard_interactivity(app.layer, ZWLR_LAYER_SURFACE_V1_KEYBOARD_INTERACTIVITY_NONE);
    /* the click-through: an input region with no rectangles in it accepts no input anywhere */
    struct wl_region *empty = wl_compositor_create_region(app.compositor);
    wl_surface_set_input_region(app.surface, empty);
    wl_region_destroy(empty);
    wl_surface_commit(app.surface);
    app.configured = app.closed = false;
}
static void surface_destroy(void) {
    if (app.egl_surface != EGL_NO_SURFACE) {
        eglMakeCurrent(app.egl, EGL_NO_SURFACE, EGL_NO_SURFACE, app.context);
        eglDestroySurface(app.egl, app.egl_surface);
        app.egl_surface = EGL_NO_SURFACE;
    }
    if (app.egl_window) { wl_egl_window_destroy(app.egl_window); app.egl_window = NULL; }
    if (app.layer) { zwlr_layer_surface_v1_destroy(app.layer); app.layer = NULL; }
    if (app.surface) { wl_surface_destroy(app.surface); app.surface = NULL; }
    app.configured = false;
}

static int64_t now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}
static int bridge_connect(void) {
    const char *run = getenv("XDG_RUNTIME_DIR");
    struct sockaddr_un addr = { .sun_family = AF_UNIX };
    if (!run || snprintf(addr.sun_path, sizeof addr.sun_path, "%s/jarrah-haze-kwin.sock", run) >= (int)sizeof addr.sun_path)
        return -1;
    int fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    if (fd >= 0 && connect(fd, (struct sockaddr *)&addr, sizeof addr) != 0) {
        close(fd);
        fd = -1;
    }
    return fd;
}

int main(int argc, char **argv) {
    app.want_output = "DP-1";
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--selftest"))
            return selftest();
        if (!strcmp(argv[i], "--output") && i + 1 < argc) {
            app.want_output = argv[++i];
        } else {
            fprintf(stderr, "usage: %s [--output NAME] [--selftest]\n", argv[0]);
            return 2;
        }
    }
    app.display = wl_display_connect(NULL);
    if (!app.display) { fprintf(stderr, "wisp-overlay: no Wayland display\n"); return 1; }
    struct wl_registry *registry = wl_display_get_registry(app.display);
    wl_registry_add_listener(registry, &registry_listener, NULL);
    wl_display_roundtrip(app.display);          /* globals */
    wl_display_roundtrip(app.display);          /* output names */
    if (!app.compositor || !app.shell) { fprintf(stderr, "wisp-overlay: the compositor has no zwlr_layer_shell_v1\n"); return 1; }
    if (!app.output) { fprintf(stderr, "wisp-overlay: no output named %s\n", app.want_output); return 1; }

    app.egl = eglGetPlatformDisplay(EGL_PLATFORM_WAYLAND_KHR, app.display, NULL);
    if (app.egl == EGL_NO_DISPLAY || !eglInitialize(app.egl, NULL, NULL)) { fprintf(stderr, "wisp-overlay: EGL failed\n"); return 1; }
    static const EGLint want[] = { EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT,
                                   EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8, EGL_NONE };
    EGLint n = 0;
    if (!eglChooseConfig(app.egl, want, &app.config, 1, &n) || n < 1) { fprintf(stderr, "wisp-overlay: no RGBA8 EGL config\n"); return 1; }
    app.context = egl_context(app.egl, app.config);

    struct scene scene = { 0 };
    char buf[65536];
    size_t len = 0;
    int sock = -1;
    int64_t next_connect = 0, next_frame = 0, t0 = now_ms();

    for (;;) {
        int64_t now = now_ms();
        if (sock < 0 && now >= next_connect) {
            sock = bridge_connect();
            next_connect = now + 2000;
            len = 0;
        }
        bool want_surface = sock >= 0 && scene.n > 0 && !scene.fullscreen;
        if (app.closed) {                       /* the compositor took the surface away */
            surface_destroy();
            app.closed = false;
        }
        if (want_surface && !app.surface)
            surface_create();
        else if (!want_surface && app.surface)
            surface_destroy();

        if (app.surface && app.configured && now >= next_frame) {
            eglMakeCurrent(app.egl, app.egl_surface, app.egl_surface, app.context);
            if (!app.gl_ready) {
                gl_init(&app.gl);
                app.gl_ready = true;
            }
            eglSwapInterval(app.egl, 0);        /* paced by the poll timeout below, never blocked in swap */
            draw(&app.gl, &scene, app.width, app.height, (float)((now - t0) % 3600000) / 1000.0f);
            eglSwapBuffers(app.egl, app.egl_surface);
            next_frame = now + FRAME_MS;
        }

        while (wl_display_prepare_read(app.display) != 0)
            wl_display_dispatch_pending(app.display);
        wl_display_flush(app.display);
        int timeout = app.surface ? (app.configured ? (int)(next_frame - now_ms()) : 1000) : (sock < 0 ? 2000 : -1);
        if (app.surface && timeout < 0)
            timeout = 0;
        struct pollfd fds[2] = { { wl_display_get_fd(app.display), POLLIN, 0 }, { sock, POLLIN, 0 } };
        int r = poll(fds, sock >= 0 ? 2 : 1, timeout);
        if (r < 0 && errno != EINTR) { wl_display_cancel_read(app.display); break; }
        if (r > 0 && (fds[0].revents & POLLIN))
            wl_display_read_events(app.display);
        else
            wl_display_cancel_read(app.display);
        if (r > 0 && (fds[0].revents & (POLLERR | POLLHUP)))
            break;                              /* the compositor went away */
        if (wl_display_dispatch_pending(app.display) < 0 || app.output_gone)
            break;

        if (r > 0 && sock >= 0 && fds[1].revents) {
            ssize_t got = read(sock, buf + len, sizeof buf - 1 - len);
            if (got > 0) {
                len += (size_t)got;
                buf[len] = 0;
                char *last = strrchr(buf, '\n');            /* only the newest complete frame matters */
                if (last) {
                    *last = 0;
                    char *line = strrchr(buf, '\n');
                    struct scene next;
                    if (parse_frame(line ? line + 1 : buf, &next))
                        scene = next;
                    len -= (size_t)(last + 1 - buf);
                    memmove(buf, last + 1, len);
                } else if (len >= sizeof buf - 1) {
                    len = 0;                                /* not a frame: discard */
                }
            } else if (got == 0 || (errno != EAGAIN && errno != EINTR)) {
                close(sock);                                /* relay gone: no windows known, so sleep */
                sock = -1;
                scene.n = 0;
                scene.fullscreen = false;
                next_connect = now_ms() + 2000;
            }
        }
    }
    surface_destroy();
    return 1;                                   /* only reached when the compositor or output is gone */
}

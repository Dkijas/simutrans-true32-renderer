/*
 * Consumer of the XR32 image node, format candidate v1.
 *
 * XR32 is a candidate 4CC and a candidate v1 layout: the runtime reads it and an
 * engine that does not know it skips it, but the layout is not a settled ABI and
 * no compatibility is promised across future revisions of it.
 *
 * Layering, deliberately kept separate (the renderer must never learn the format):
 *
 *   FORMAT      xr32_parse()    bytes -> xr32_image_t
 *   SEMANTICS   xr32_resolve()  image + player + night -> ARGB8888 raster
 *   RENDERER    simgraph32            raster -> its own screen cache -> blit
 *
 * Nothing in this file produces or consumes STORED_PIXVAL.
 */
#ifndef DISPLAY_XR32_IMAGE_H
#define DISPLAY_XR32_IMAGE_H

#include "../simtypes.h"
#include "simimg.h"

/// one decoded semantic run, in the runtime representation (not the on-disk encoding)
struct xr32_run_t {
	uint32 start;      ///< first pixel index, y*width + x
	uint32 length;     ///< >= 1
	uint8  cls;        ///< 1 PLAYER_COLOUR_1, 2 PLAYER_COLOUR_2, 3 LIGHT
	uint8  param;      ///< player tone 0..7, or light index
	uint8  coverage;   ///< 1..255
	bool   under_is_framebuffer;
	uint8  under_r, under_g, under_b;
};

/// the runtime representation of one candidate node
struct xr32_image_t {
	uint16 width = 0, height = 0;
	sint16 x = 0, y = 0;
	uint8  zoomable = 0;
	uint16 img_index = 0;
	uint8  version = 0;
	uint8  *rgba = NULL;              ///< width*height*4, straight RGBA8888, owned here
	xr32_run_t *runs = NULL;    ///< owned here
	uint32 run_count = 0;
	uint32 runs_skipped_unknown_class = 0;
	/// XR32 night images (experiment) (EXPERIMENT): the full-night UNDER plane, same
	/// geometry as rgba, straight RGBA8888, owned here. NULL = no night image.
	uint8  *night = NULL;

	~xr32_image_t();
};

/* --- XR32 night images (experiment): EXPERIMENTAL night node "XNEX" (NOT A FORMAT) ---
 * A sibling of the IMG and its XR32 v2 node; carries the full-night under plane of one image.
 * Layout (little-endian), all of it experimental and free to change:
 *   0..3 "XNEX"  4 version=1  5 flags (bit0 deflated, bit1 CRC-32 trailer; both required)
 *   6 transition model (0 = 'abc')  7 reserved=0  8..9 w  10..11 h  12..13 x  14..15 y
 *   16..17 img_index  18..19 reserved=0  20..23 plane_bytes   then the plane, then CRC-32. */
struct xr32_xnex_t {
	uint16 width = 0, height = 0;
	sint16 x = 0, y = 0;
	uint16 img_index = 0;
	uint8  *rgba = NULL;              ///< width*height*4, owned here until attached
	~xr32_xnex_t();
};

/// generate DAY+NIGHT planes for every legacy image at registration (env SIMUTRANS_XR32_NIGHTGEN=1)
bool xr32_nightgen_enabled();

/**
 * One DAY+NIGHT pixel at engine level n2 = min(n, 4): the 'abc' transition per channel with
 * lut_rg / lut_b = the current level's (int)(v * m) tables. p, q = straight RGBA8888 of the
 * day and night under planes. Returns ARGB (straight alpha) or 0 for "no pixel".
 */
uint32 xr32_dn_pixel(const uint8 *p, const uint8 *q, int n2, const uint8 *lut_rg, const uint8 *lut_b);

/// what happened to one candidate node
enum xr32_status_t {
	XR32_OK = 0,
	XR32_REJECTED,       ///< structurally invalid -> fall back to IMG
	XR32_UNSUPPORTED     ///< known tag, future version -> fall back to IMG, no error
};

/// XR32 night images (experiment): parse one XNEX body (layout above); atomic like xr32_parse
xr32_status_t xr32_xnex_parse(const uint8 *body, uint32 len, xr32_xnex_t *&out, const char **why);

/// is the XR32 consumer enabled at all? (env SIMUTRANS_XR32=1)
bool xr32_enabled();

/**
 * Parse one candidate node body. Atomic: on any failure nothing is handed back and the
 * caller must use the legacy IMG.
 */
xr32_status_t xr32_parse(const uint8 *body, uint32 len, xr32_image_t *&out,
                                     const char **why);

/**
 * SEMANTIC resolution. Produces width*height ARGB8888 pixels: alpha 0 means "no pixel".
 * Night is applied exactly once, in RGB888 arithmetic, never through a 555-indexed table.
 */
void xr32_resolve(const xr32_image_t *img, sint8 player_nr, uint32 *out_argb);

/* --- provided by simgraph32.cc so the semantics can read the live palette state --- */
uint32 xr32_player_colour_argb(sint8 player_nr, uint8 channel, uint8 tone);
uint32 xr32_light_colour_argb(uint8 light_index);
void   xr32_night_multipliers(double *rg, double *b);
int    xr32_night_level();          ///< XR32 night images (experiment): the engine level n (>= 0)
uint32 xr32_pack_argb(int r, int g, int b);

/// hand a parsed node to the renderer, paired with the image id of its sibling IMG
bool xr32_attach(image_id id, xr32_image_t *img,
                       sint16 img_x, sint16 img_y, sint16 img_w, sint16 img_h, uint8 img_zoomable);

/// does this image carry a candidate node?
bool xr32_has(image_id n);

/// XR32 image identity: does image @p id carry an authored node (not NIGHTGEN data)?
bool xr32_has_authored(image_id id);

/// XR32 image identity: would image @p id look exactly like @p day with night plane @p night?
/// A NULL @p day means "no XR32 data" (NIGHTGEN data counts as none). Compares the whole node.
bool xr32_shows(image_id id, const xr32_image_t *day, const uint8 *night);

/// XR32 fit to width: fit_img_to_width() chose the zoom step num/den for image @p id; its screen cache
/// must come from that step, not from the world zoom. 1/1 (or an image without a node) clears it.
void xr32_set_fit(image_id id, sint32 num, sint32 den);

/// XR32 night images (experiment): give image @p id (already carrying a node) its night plane.
/// Returns NULL on success, otherwise why the night node is not used.
const char *xr32_xnex_attach(image_id id, xr32_xnex_t *night);

/// XR32 coast rendering (A4): coast water tile @p tile, generated by ground_desc_t::init_ground_textures() from
/// the light map @p light, the sea image @p sea and the water climate texture @p ref, takes its 32-bit picture from
/// the sea's XR32 data (composed when a cache is built). False, and the 16-bit tile stays, if the sea has none.
bool xr32_derive_water_tile(image_id tile, image_id light, image_id sea, image_id ref);

/// XR32 derived terrain: climate or snow tile @p tile, generated by ground_desc_t::init_ground_textures() as the light
/// map @p light times the climate texture @p tex (create_textured_tile), takes its 32-bit picture from the texture's
/// and the light map's XR32 data (composed when a cache is built). False, and the 16-bit tile stays, if neither has any.
bool xr32_derive_climate_tile(image_id tile, image_id light, image_id tex);

/// replacement producer of the renderer's screen cache; true if it served the image
bool xr32_recode(image_id n, sint8 player_nr);

/// drop everything the consumer holds (called at shutdown and when images are freed)
void xr32_release_all();

#endif

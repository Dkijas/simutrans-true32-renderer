// LAB ONLY: PROTO A, headless server minimap colour.
// Server side (simgraph0 of proto A): wire = rgb888_to_rgb565(special_pal[idx]), both taken from proto A's own headers.
// Client side (simgraph16 + SDL3): palette_lookup(idx) = get_system_color(special_pal[idx]) = SDL_MapRGB(RGB565, ...).
// The preview is right when, for every palette index, the wire word equals the client's own colour for that index.
// CONTROL (any argument): r12423's wire word, the palette index itself.
#include <cstdio>
#include <SDL3/SDL.h>
#include "display/simgraph_palette.h"
int main(int argc, char **)
{
	const SDL_PixelFormatDetails *d = SDL_GetPixelFormatDetails(SDL_PIXELFORMAT_RGB565);
	int bad = 0;
	for (int i = 0; i < SPECIAL_COLOR_COUNT; i++) {
		uint16 wire = rgb888_to_rgb565(special_pal[i]);
		const uint16 client = (uint16)SDL_MapRGB(d, NULL, special_pal[i].r, special_pal[i].g, special_pal[i].b);
		if (argc > 1) {
			wire = (uint16)i;
		}
		bad += wire != client;
	}
	printf("%s: %d of %d palette indices reach the client in a colour other than its own\n", argc > 1 ? "CONTROL r12423 wire" : "PROTO A wire", bad, SPECIAL_COLOR_COUNT);
	return bad ? 1 : 0;
}

#include <cstdio>
#include "simcolor.h"
static rgb888_t g0(PIXVAL colour)
{
	return {
		uint8(((colour >> 11) & 0x1F) * 0xFF / 0x1F), // R
		uint8(((colour >> 5) & 0x3F) * 0xFF / 0x3F), // G
		uint8(((colour >> 0) & 0x1F) * 0xFF / 0x1F)  // B
	};
}
static PIXVAL r0(rgb888_t col)
{
	return ((col.r & 0xF8) << 8) | ((col.g & 0xF8) << 3) | (col.b >> 3);
}
static rgb888_t g16(PIXVAL colour)
{
	// Scale each colour channel from 5 or 6 bits to 8 bits
	return {
		uint8(((colour >> 11) & 0x1F) * 0xFF / 0x1F), // R
		uint8(((colour >>  5) & 0x3F) * 0xFF / 0x3F), // G
		uint8(((colour >>  0) & 0x1F) * 0xFF / 0x1F)  // B
	};

}
static PIXVAL r16(rgb888_t col)
{
	return ((col.r & 0xF8) << 8) | ((col.g & 0xFC) << 3) | (col.b >> 3);
}
int main() {
	int bad0 = 0, bad16 = 0, badw0 = 0, badw16 = 0;
	for (unsigned v = 0; v < 0x10000; v++) {
		bad0  += r0(g0((PIXVAL)v)) != v;            bad16  += r16(g16((PIXVAL)v)) != v;
		badw0 += rgb888_to_rgb565(g0((PIXVAL)v)) != v  ||  r0(rgb565_to_rgb888((uint16)v)) != v;
		badw16 += rgb888_to_rgb565(g16((PIXVAL)v)) != v  ||  r16(rgb565_to_rgb888((uint16)v)) != v;
	}
	printf("%s: 65536 values; renderer round trip wrong: simgraph0 %d, simgraph16 %d; protocol round trip wrong: simgraph0 %d, simgraph16 %d\n",
		1 ? "MUTANT" : "CANDIDATE", bad0, bad16, badw0, badw16);
	return (bad0 || bad16 || badw0 || badw16) ? 1 : 0;
}

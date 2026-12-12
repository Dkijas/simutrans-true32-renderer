// LAB ONLY: the saved colour word of message_node_t::rdwr (simmesg.cc), r12425 vs stage-2 S2-4, and old XR32 vs S2-4.
// Built against a tree's simcolor.h (-I <tree>/src/simutrans) at COLOUR_DEPTH 16 or 32.
//   16 bit: REF = r12425's expressions (copied verbatim), NEW = S2-4's expressions; gfx = RGB565 (simgraph16/simgraph0).
//   32 bit: REF = the XR32 helpers flagged_colour_to_saved/saved_to_flagged_colour of 245ca9b (copied verbatim),
//           NEW = S2-4's expressions with the tree's FLAGGED_PIXVAL_FLAG_SHIFT; gfx = ARGB8888 (simgraph32).
// Every saved word and every loaded value must be identical. MUTANT: NEW uses a flag shift of 0 (32 bit) or drops
// the flags (16 bit): must report mismatches (negative control).
#include <cstdio>
#include "simcolor.h"

#if COLOUR_DEPTH == 32
static rgb888_t get_pixval_rgb(PIXVAL c) { return { (uint8)((c >> 16) & 0xFF), (uint8)((c >> 8) & 0xFF), (uint8)(c & 0xFF) }; }
static PIXVAL rgb_to_pixval(rgb888_t col) { return 0xFF000000u | ((uint32)col.r << 16) | ((uint32)col.g << 8) | (uint32)col.b; }
// --- REF: 245ca9b simcolor.h, verbatim
inline uint16 screen_colour_to_rgb565(PIXVAL c) { return (uint16)( ((c >> 8) & 0xF800) | ((c >> 5) & 0x07E0) | ((c >> 3) & 0x001F) ); }
inline PIXVAL rgb565_to_screen_colour(uint16 c)
{
	const uint32 r = (c >> 11) & 0x1F; const uint32 g = (c >>  5) & 0x3F; const uint32 b = (c      ) & 0x1F;
	return 0xFF000000u | ((r * 255 / 31) << 16) | ((g * 255 / 63) << 8) | (b * 255 / 31);
}
static SAVED_PIXVAL ref_save(FLAGGED_PIXVAL c)
{
	const SAVED_PIXVAL flags = (SAVED_PIXVAL)((c >> 16) & 0x00F80000u);
	const SAVED_PIXVAL payload = (c & PLAYER_FLAG) ? (SAVED_PIXVAL)(c & 0xFFFFu) : (SAVED_PIXVAL)screen_colour_to_rgb565( get_flagged_colour( c ) );
	return flags | payload;
}
static FLAGGED_PIXVAL ref_load(SAVED_PIXVAL c)
{
	const FLAGGED_PIXVAL flags = ((FLAGGED_PIXVAL)(c & 0x00F80000u)) << 16;
	const FLAGGED_PIXVAL payload = (flags & PLAYER_FLAG) ? (FLAGGED_PIXVAL)(c & 0xFFFFu) : (FLAGGED_PIXVAL)rgb565_to_screen_colour( (uint16)(c & 0xFFFFu) );
	return flags | payload;
}
#else
static rgb888_t get_pixval_rgb(PIXVAL c) { return { uint8(((c >> 11) & 0x1F) * 0xFF / 0x1F), uint8(((c >> 5) & 0x3F) * 0xFF / 0x3F), uint8((c & 0x1F) * 0xFF / 0x1F) }; }
static PIXVAL rgb_to_pixval(rgb888_t col) { return ((col.r & 0xF8) << 8) | ((col.g & 0xFC) << 3) | (col.b >> 3); }
struct { rgb888_t (*get_pixval_rgb)(PIXVAL); PIXVAL (*rgb_to_pixval)(rgb888_t); } g = { get_pixval_rgb, rgb_to_pixval }, *gfx = &g;
// --- REF: r12425 simmesg.cc lines 75-79, verbatim
static SAVED_PIXVAL ref_save(FLAGGED_PIXVAL color)
{
	SAVED_PIXVAL saved = (color & PLAYER_FLAG) ? (SAVED_PIXVAL)color
		: (SAVED_PIXVAL)( (color & ~0xFFFFu) | rgb888_to_rgb565( gfx->get_pixval_rgb( (PIXVAL)(color & 0xFFFFu) ) ) );
	return saved;
}
static FLAGGED_PIXVAL ref_load(SAVED_PIXVAL saved)
{
	FLAGGED_PIXVAL color = (saved & PLAYER_FLAG) ? (FLAGGED_PIXVAL)saved
		: (FLAGGED_PIXVAL)( (saved & ~0xFFFFu) | gfx->rgb_to_pixval( rgb565_to_rgb888( (uint16)(saved & 0xFFFFu) ) ) );
	return color;
}
#endif
#if COLOUR_DEPTH == 32
struct { rgb888_t (*get_pixval_rgb)(PIXVAL); PIXVAL (*rgb_to_pixval)(rgb888_t); } g = { get_pixval_rgb, rgb_to_pixval }, *gfx = &g;
#endif

#ifdef MUTANT
#	undef FLAGGED_PIXVAL_FLAG_SHIFT
#	define FLAGGED_PIXVAL_FLAG_SHIFT (0)
#	if COLOUR_DEPTH != 32
#		undef FLAGGED_PIXVAL_COLOUR_MASK
#		define FLAGGED_PIXVAL_COLOUR_MASK (0xFFFFFFFFu)
#	endif
#endif
#ifdef R12425_CODE
// --- r12425 simmesg.cc lines 75-79, verbatim, compiled at the depth given (to show what it does at COLOUR_DEPTH 32)
static SAVED_PIXVAL new_save(FLAGGED_PIXVAL color)
{
	SAVED_PIXVAL saved = (color & PLAYER_FLAG) ? (SAVED_PIXVAL)color
		: (SAVED_PIXVAL)( (color & ~0xFFFFu) | rgb888_to_rgb565( gfx->get_pixval_rgb( (PIXVAL)(color & 0xFFFFu) ) ) );
	return saved;
}
static FLAGGED_PIXVAL new_load(SAVED_PIXVAL saved)
{
	FLAGGED_PIXVAL color = (saved & PLAYER_FLAG) ? (FLAGGED_PIXVAL)saved
		: (FLAGGED_PIXVAL)( (saved & ~0xFFFFu) | gfx->rgb_to_pixval( rgb565_to_rgb888( (uint16)(saved & 0xFFFFu) ) ) );
	return color;
}
#else
// --- NEW: stage-2 S2-4 simmesg.cc, verbatim (the runner greps these lines in the source)
static SAVED_PIXVAL new_save(FLAGGED_PIXVAL color)
{
		const SAVED_PIXVAL flags = (SAVED_PIXVAL)( (color & ~(FLAGGED_PIXVAL)FLAGGED_PIXVAL_COLOUR_MASK) >> FLAGGED_PIXVAL_FLAG_SHIFT );
		SAVED_PIXVAL saved = flags | ( (color & PLAYER_FLAG) ? (SAVED_PIXVAL)(color & 0xFFFFu)
			: (SAVED_PIXVAL)rgb888_to_rgb565( gfx->get_pixval_rgb( get_flagged_colour( color ) ) ) );
	return saved;
}
static FLAGGED_PIXVAL new_load(SAVED_PIXVAL saved)
{
	FLAGGED_PIXVAL color;
		const FLAGGED_PIXVAL loaded_flags = (FLAGGED_PIXVAL)(saved & ~0xFFFFu) << FLAGGED_PIXVAL_FLAG_SHIFT;
		color = loaded_flags | ( (loaded_flags & PLAYER_FLAG) ? (FLAGGED_PIXVAL)(saved & 0xFFFFu)
			: (FLAGGED_PIXVAL)gfx->rgb_to_pixval( rgb565_to_rgb888( (uint16)(saved & 0xFFFFu) ) ) );
	return color;
}
#endif

int main()
{
	const FLAGGED_PIXVAL F[5] = { PLAYER_FLAG, TRANSPARENT25_FLAG, TRANSPARENT50_FLAG, OUTLINE_FLAG, TRANSPARENT75_FLAG };
	unsigned long long n = 0, bad_s = 0, bad_l = 0;
	for( int fm = 0; fm < 32; fm++ ) {
		FLAGGED_PIXVAL fl = 0;
		for( int b = 0; b < 5; b++ ) if( fm & (1 << b) ) fl |= F[b];
		// save direction: every screen colour (16 bit: all 65536; 32 bit: every RGB888 once per flag set, alpha FF)
#if COLOUR_DEPTH == 32
		for( uint32 rgb = (uint32)fm; rgb < 0x1000000u; rgb += 32 ) {
			const FLAGGED_PIXVAL c = (fl & PLAYER_FLAG) ? (fl | (rgb & 0x0F)) : (fl | (FLAGGED_PIXVAL)(0xFF000000u | rgb));
#else
		for( uint32 p = 0; p < 0x10000u; p++ ) {
			const FLAGGED_PIXVAL c = (fl & PLAYER_FLAG) ? (fl | (p & 0x0F)) : (fl | p);
#endif
			n++;
			if( ref_save(c) != new_save(c) ) { if( bad_s < 3 ) printf("save mismatch c=%#llx ref=%#x new=%#x\n", (unsigned long long)c, (unsigned)ref_save(c), (unsigned)new_save(c)); bad_s++; }
		}
	}
	// load direction: every saved word with flags at 19-23 and any low 16 bits
	for( uint32 fm = 0; fm < 32; fm++ ) {
		for( uint32 lo = 0; lo < 0x10000u; lo++ ) {
			const SAVED_PIXVAL s = (fm << 19) | lo;
			n++;
			if( ref_load(s) != new_load(s) ) { if( bad_l < 3 ) printf("load mismatch s=%#x ref=%#llx new=%#llx\n", (unsigned)s, (unsigned long long)ref_load(s), (unsigned long long)new_load(s)); bad_l++; }
		}
	}
	printf("%s depth %d: %llu cases, %llu save mismatches, %llu load mismatches\n",
#if defined(R12425_CODE)
		"R12425 CODE",
#elif defined(MUTANT)
		"MUTANT",
#else
		"S2-4",
#endif
		COLOUR_DEPTH, n, bad_s, bad_l);
	return (bad_s || bad_l) ? 1 : 0;
}

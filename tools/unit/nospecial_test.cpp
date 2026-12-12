// LAB ONLY: S2-2 nospecial, exhaustive. Built against a tree (-I <tree>/src/simutrans), with that tree's image.h and the
// rgbtab of its image.cc (copied in by run_nospecial.sh). For every RGB888 colour, opaque (a = 0, what both ground-tile
// conversions pass): get_pixval(rgba, true) must equal r12424's hand-written RGB555 word
//   ((r & 0xF8) << 7) | ((g & 0xF8) << 2) | (b >> 3)
// CONTROL: get_pixval(rgba, false) must differ, and exactly on the special colours of rgbtab (31 of them).
#include <cstdio>
#include "descriptor/image.h"
#include "rgbtab.inc"

int main()
{
	image_t img;
	unsigned long cases = 0, bad_true = 0, diff_false = 0, diff_false_special = 0;
	for( uint32 rgb = 0; rgb < 0x1000000u; rgb++ ) {
		image_t::RGBA c;
		c.r = (uint8)(rgb >> 16); c.g = (uint8)(rgb >> 8); c.b = (uint8)rgb; c.a = 0;
		const STORED_PIXVAL ref = (STORED_PIXVAL)( ((c.r & 0xF8) << 7) | ((c.g & 0xF8) << 2) | (c.b >> 3) );
		cases++;
		if(  img.get_pixval(c, true) != ref  ) { bad_true++; }
		if(  img.get_pixval(c, false) != ref  ) {
			diff_false++;
			for( int i = 0; i < SPECIAL; i++ ) { if( image_t::rgbtab[i] == rgb ) { diff_false_special++; break; } }
		}
	}
	printf("cases %lu; nospecial=true vs r12424 word: %lu differ; CONTROL nospecial=false: %lu differ (%lu of them special colours, %d in rgbtab)\n",
		cases, bad_true, diff_false, diff_false_special, SPECIAL);
	return bad_true == 0 && diff_false == SPECIAL && diff_false_special == SPECIAL ? 0 : 1;
}

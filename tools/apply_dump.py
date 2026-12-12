"""apply_dump.py <src dir> - LAB ONLY, never in a candidate. Adds to a BUILD COPY of src/simutrans/descriptor/ground_desc.cc (r12377 or
testing-7 tree) a dump of every generated terrain tile, compiled only with -DSTLAB_GROUND_DUMP:
  STLAB_GROUND_DUMP=<file>   every create_textured_tile / create_alpha_tile call writes one record:
                             kind ('T' textured, 'B' binary/water, 'A' alpha), then three images: the light map, the source
                             (texture or alpha map), the generated tile; an image = int32 x, y, w, h, uint32 len, len uint16 words
                             (the RLE data exactly as the engine holds it)
  at the end of init_ground_textures() the file is closed and the program exits (0), so a run needs no termination
Exact edits, each must match once (CRLF or LF kept as found)."""
import os, sys

p = os.path.join(sys.argv[1], "src", "simutrans", "descriptor", "ground_desc.cc")
raw = open(p, "rb").read().decode("utf-8")
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")


def ed(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


HOOK = r'''
#ifdef STLAB_GROUND_DUMP   // LAB ONLY (tools/apply_dump.py)
#include <stdlib.h>
static FILE *stlab_gd = NULL;
static bool stlab_gd_tried = false;
static FILE *stlab_gd_file()
{
	if(  !stlab_gd_tried  ) {
		stlab_gd_tried = true;
		const char *p = getenv( "STLAB_GROUND_DUMP" );
		if(  p  &&  *p  ) {
			stlab_gd = fopen( p, "wb" );
		}
	}
	return stlab_gd;
}
static void stlab_gd_image(FILE *f, const image_t *img)
{
	const sint32 hdr[4] = { (sint32)img->x, (sint32)img->y, (sint32)img->w, (sint32)img->h };
	const uint32 len = img ? (uint32)img->len : 0;
	fwrite( hdr, 4, 4, f );
	fwrite( &len, 4, 1, f );
	if(  len  ) {
		for(  uint32 i = 0;  i < len;  i++  ) {
			const uint16 v = (uint16)img->data[i];
			fwrite( &v, 2, 1, f );
		}
	}
}
static void stlab_gd_record(char kind, const image_t *light, const image_t *src, const image_t *out)
{
	FILE *f = stlab_gd_file();
	if(  f == NULL  ||  light == NULL  ||  src == NULL  ||  out == NULL  ) {
		return;
	}
	fputc( kind, f );
	stlab_gd_image( f, light );
	stlab_gd_image( f, src );
	stlab_gd_image( f, out );
}
#endif
'''
ed("#define blue_comp(pix)         ((pix)&0x001f)\n#endif\n", "#define blue_comp(pix)         ((pix)&0x001f)\n#endif\n" + HOOK)
ed("\t(void)binary;\n#endif\n\timage_dest->register_image();\n\treturn image_dest;\n",
   "\t(void)binary;\n#endif\n#ifdef STLAB_GROUND_DUMP\n\tstlab_gd_record( binary ? 'B' : 'T', image_lightmap, image_texture, image_dest );\n#endif\n"
   "\timage_dest->register_image();\n\treturn image_dest;\n")
ed("\t\t} while(  *dest++ != 0  );\n\t}\n\n\timage_dest->register_image();\n",
   "\t\t} while(  *dest++ != 0  );\n\t}\n\n#ifdef STLAB_GROUND_DUMP\n\tstlab_gd_record( 'A', image_lightmap, image_alphamap, image_dest );\n#endif\n"
   "\timage_dest->register_image();\n")
a = 'DBG_DEBUG("ground_desc_t::init_ground_textures()", "Init ground textures successful");\n'
ed(a, a + "#ifdef STLAB_GROUND_DUMP\n\tif(  stlab_gd_file()  ) {\n\t\tfclose( stlab_gd );\n\t\texit( 0 );\n\t}\n#endif\n")
out = s.replace("\n", "\r\n") if crlf else s
open(p, "wb").write(out.encode("utf-8"))
print("ground dump hook applied to", p, "(CRLF)" if crlf else "(LF)")

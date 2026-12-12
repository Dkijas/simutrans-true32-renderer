"""s25.py <tree>: S2-5 - gameinfo_t::rdwr converts the minimap words at every depth, without the C++17 'if constexpr'."""
import os, sys
p = os.path.join(sys.argv[1], "src/simutrans/dataobj/gameinfo.cc")
t = open(p, newline="").read()
old = """			if constexpr (sizeof(PIXVAL) != 2) {
				// one 16 bit RGB565 word per pixel is the protocol, whatever a screen pixel is
				if (file->is_loading()) {
					NETWORK_PIXVAL c = 0;
					file->rdwr_short(c);
					map_pixval.at(x, y) = gfx->rgb_to_pixval(rgb565_to_rgb888(c));
				}
				else {
					NETWORK_PIXVAL c = rgb888_to_rgb565(gfx->get_pixval_rgb(map_pixval.at(x, y)));
					file->rdwr_short(c);
				}
			}
			else {
				file->rdwr_short(map_pixval.at(x, y));
			}
"""
new = """			// one 16 bit RGB565 word per pixel is the protocol, whatever a screen pixel is
			// (for an RGB565 PIXVAL both conversions are the identity)
			if (file->is_loading()) {
				NETWORK_PIXVAL c = 0;
				file->rdwr_short(c);
				map_pixval.at(x, y) = gfx->rgb_to_pixval(rgb565_to_rgb888(c));
			}
			else {
				NETWORK_PIXVAL c = rgb888_to_rgb565(gfx->get_pixval_rgb(map_pixval.at(x, y)));
				file->rdwr_short(c);
			}
"""
assert t.count(old) == 1
open(p, "w", newline="").write(t.replace(old, new))
print("S2-5 applied")

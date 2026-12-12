# The nospecial flag

**Mission:** XR32-UPSTREAM-MAINTAINER-FEEDBACK-01 · **Date:** 2026-12-12 · **Patch:** S2-2 (`s2/c2` = 3e53f27)

**Review point (#117):** "For the ground renderer, one should rather add "nospecial flag" and use the routine from the image." / "If the flag is true, the special colors get converted as rgb."

## 1. The patch

- **`descriptor/image.h`:** `image_t::get_pixval(RGBA rgba, bool nospecial = false)`. With `nospecial`, both special-colour loops are skipped:
  - the opaque one (`0x8000 + i`);
  - the translucent one (`0x8020 + i*31 + alpha`).
  
  A colour equal to a player or light colour is then stored as the ordinary colour it is. The depth-0 stub gets the same signature.
- **`descriptor/ground_desc.cc`:** the two places where r12424 (U2, U3) packed an RGB555 word by hand now call the routine of the image:

| Function | r12424 | S2-2 |
| --- | --- | --- |
| `create_textured_tile()` (mixed colour, `rgba.a = 0`) | `((r & 0xF8) << 7) \| ((g & 0xF8) << 2) \| (b >> 3)` | `image_dest->get_pixval(rgba, true)` |
| `create_alpha_tile()` (a special or translucent word of the alpha map) | the same expression on `get_rgba(px)` | `rgba.a = 0; image_alphamap->get_pixval(rgba, true)` |

The default stays `false`, so every other caller (the pak reader, makeobj) is unchanged.

## 2. Same words as r12424, for every colour

`tools/unit/nospecial_test.cpp`:
- It is compiled against the stage-2 tree's own `image.h` and `rgbtab`.
- It covers all 16,777,216 RGB888 colours with `a = 0`, which is what both callers pass.

| Variant | Result |
| --- | --- |
| `get_pixval(c, true)` against r12424's hand-written word | **0 differ** |
| CONTROL `get_pixval(c, false)` | 31 differ, exactly the 31 colours of `rgbtab` |
| MUTANT (the opaque loop ignores the flag) | 31 differ with the flag set: **FAIL** |

Log: `logs/unit-nospecial.txt`.

## 3. Same ground tiles on 13 paksets

**Method:**
- **Hook:** a LAB-ONLY dump hook (`tools/apply_dump.py`, `-DSTLAB_GROUND_DUMP`, never part of a candidate) records every tile `create_textured_tile()` (T), the water/binary path (B) and `create_alpha_tile()` (A) produce, word by word, at pak load.
- **Paksets:** the 13 of the LEGACY16 labs: PAK128.German 2.5 and nine keyed variants, pak64.german, pak48.Excentrique. Their identities are in `out/dumps/pakid-*.txt`.
- **Builds:** fresh SDL3 builds of r12423, r12425 and the stage-2 tip.

| Pakset | stage 2 vs r12425 | CONTROL r12423 vs r12425 (U2/U3) |
| --- | --- | --- |
| pak128.german-25c | 0 | 0 |
| -NK | 0 | 0 |
| -NK1 | 0 | 0 |
| -LA | 0 | 4 |
| -LA1 | 0 | 0 |
| -AM | 0 | 309,084 |
| -TA | 0 | 27 |
| -TK | 0 | 213 |
| -TK1 | 0 | 0 |
| -TW | 0 | 0 |
| -LB | 0 | 0 |
| pak64.german | 0 | 12,402 |
| pak48.Excentrique | 0 | 6,554 |

Differing words; record streams identical in count, kind and length everywhere (`logs/dumpdiff-standard.txt`, `logs/dumps.txt`).

**Reading:**
- The method sees changes: on 6 paksets, U2/U3 changed ground tiles between r12423 and r12425.
- S2-2 changes none of them.
- The flag is the same rule, now expressed by the image routine as prissi suggested.

## 4. XR32

The XR32 candidate inherits S2-2 unchanged. Its ground tiles are compared with the published candidate in `XR32-MAINTAINER-FEEDBACK-VALIDATION.md` §5.

## 5. nospecial is not U3

They coincide on the two callers above. They are not the same thing:

| | U3 / U2 (r12424) | nospecial |
| --- | --- | --- |
| Where | two expressions in `ground_desc.cc` | one parameter of the image's own conversion |
| Translucent input | not handled (alpha ignored, the word is opaque) | a translucent colour equal to a special one becomes an ordinary translucent colour (3-4-3 bits + alpha), not a translucent special |
| Depth | wrote an RGB555 word directly | lets `image_t` decide the stored format; the same call keeps working if that format changes |

The ground callers pass `a = 0`, so the translucent difference is not reached today. That is why the stored words are identical.

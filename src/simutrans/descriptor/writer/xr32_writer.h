/*
 * XR32 makeobj writer -- FORMAT CANDIDATE v1 serializer for makeobj.
 *
 * Under review; not part of the trunk. `XR32` is an EXPERIMENTAL tag, not a final ABI.
 *
 * The byte layout is taken from RGBA32-NODE-V1-CANDIDATE.md and is not restated or
 * "improved" here. This translation unit knows the layout; it knows nothing about how the
 * semantic records were obtained. That separation is deliberate: the extractor is
 * certified against the Python oracle on its own, and this file is certified against the
 * independent parser on its own.
 */
#ifndef DESCRIPTOR_WRITER_XR32_WRITER_H
#define DESCRIPTOR_WRITER_XR32_WRITER_H

#include <vector>
#include "obj_writer.h"
#include "xr32_semantic.h"

class obj_node_t;


/// a node waiting to be emitted after all the IMG children of its parent
struct xr32_pending_node_t {
	uint16 img_index;
	std::vector<uint8> body;
	bool night = false;    ///< XR32 night images (experiment): an XNEX node, not an XR32 one
};


class xr32_writer_t : public obj_writer_t
{
private:
	static xr32_writer_t the_instance;
	xr32_writer_t() { register_writer(false); }

public:
	static xr32_writer_t *instance() { return &the_instance; }

	obj_type get_type() const OVERRIDE { return (obj_type)C4ID('X', 'R', '3', '2'); }
	const char *get_type_name() const OVERRIDE { return "xr32"; }
};


/// XR32 night images (experiment): the night node's writer (4CC XNEX, not a format)
class xr32_xnex_writer_t : public obj_writer_t
{
private:
	static xr32_xnex_writer_t the_instance;
	xr32_xnex_writer_t() { register_writer(false); }

public:
	static xr32_xnex_writer_t *instance() { return &the_instance; }

	obj_type get_type() const OVERRIDE { return (obj_type)C4ID('X', 'N', 'E', 'X'); }
	const char *get_type_name() const OVERRIDE { return "xnex"; }
};

/// build one XNEX body: the night under plane of one image (layout in display/xr32_image.h)
void xr32_xnex_build_body(const uint8 *night_under, int w, int h, sint16 x, sint16 y, uint16 img_index,
                           std::vector<uint8> &body);

/// should the base plane be deflated? (env MAKEOBJ_XR32_DEFLATE, default yes)
bool xr32_deflate_enabled();

/**
 * Build one candidate node body.
 *
 * @param rgba     the region, w*h*4 straight RGBA8888
 * @param records  the region's semantic records, positions local to the region and sorted
 */
void xr32_build_body(const uint8 *rgba, int w, int h, sint16 x, sint16 y,
                           uint8 zoomable, uint16 img_index,
                           const std::vector<xr32_semantic_record_t> &records,
                           std::vector<uint8> &body);

/**
 * XR32 semantic masks: build one v2 node body (class registry 2).
 *
 * @param under     the region's UNDER plane, w*h*4 straight RGBA8888 (alpha = the pixel's)
 * @param contribs  the region's contributors, positions local to the region, sorted by
 *                  position then id; several may share a pixel
 */
struct xr32_sem_contrib_t {
	uint32 position;       ///< linear index into the view it belongs to
	uint8 id;              ///< semantic id, class registry 2 (0..30 == makeobj special index)
	uint8 coverage;        ///< 1..255
};
void xr32_build_body_v2(const uint8 *under, int w, int h, sint16 x, sint16 y,
                              uint8 zoomable, uint16 img_index,
                              const std::vector<xr32_sem_contrib_t> &contribs,
                              std::vector<uint8> &body);

/// the nodes accumulated while the current parent's images were written
std::vector<xr32_pending_node_t> &xr32_pending_nodes();

/// emit every pending node as a child of @p parent, then clear the list
void xr32_flush(FILE *fp, obj_node_t &parent);

#endif

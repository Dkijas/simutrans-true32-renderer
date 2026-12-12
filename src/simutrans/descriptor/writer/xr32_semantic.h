/*
 * XR32 makeobj writer -- semantic extractor for makeobj.
 *
 * Under review; not part of the trunk.
 *
 * This is a MECHANICAL PORT of the certified solver of
 * the semantic alpha probe (tools/probe.py, reconstruct()), plus the record
 * assembly of the XR32 node design (tools/records.py). Nothing here is a new
 * algorithm, a new threshold or an improvement: every constant and every tie-break is the
 * one the Python oracle uses, and the port is gated on reproducing it exactly.
 *
 * Layering, deliberately separate (the extractor knows nothing about the binary node):
 *
 *   RGBA source pixels -> xr32_extract_semantics() -> semantic records
 *   semantic records   -> the XR32 serializer (a different translation unit)
 *
 * The in-memory record below is NOT the on-disk layout. Never serialise it with sizeof.
 */
#ifndef DESCRIPTOR_WRITER_XR32_SEMANTIC_H
#define DESCRIPTOR_WRITER_XR32_SEMANTIC_H

#include <vector>
#include "../../simtypes.h"

/// semantic classes of FORMAT CANDIDATE v1
#define XR32_SEMANTIC_CLASS_PLAYER_1 (1)
#define XR32_SEMANTIC_CLASS_PLAYER_2 (2)
#define XR32_SEMANTIC_CLASS_LIGHT    (3)

/// the solver's own classes, kept verbatim so the port can be compared class by class
enum xr32_solver_class_t {
	XR32_CLEANLY_RECONSTRUCTABLE = 0,
	XR32_RECONSTRUCTABLE_WITH_ERROR,
	XR32_COMPLEX_INTERNAL_BLEND,
	XR32_NOT_AN_EDGE,
	XR32_NOT_RECONSTRUCTABLE,
	XR32_NO_UNDER_COLOUR,          ///< probe.py calls this class "AMBIGUOUS"
	XR32_SOLVER_CLASS_COUNT
};

/// the three-way reporting taxonomy the mission asks for
enum xr32_taxonomy_t {
	XR32_CLEAN = 0,
	XR32_AMBIGUOUS,
	XR32_UNRECOVERABLE,
	XR32_TAXONOMY_COUNT
};

xr32_taxonomy_t xr32_taxonomy_of(xr32_solver_class_t c);
const char *xr32_solver_class_name(xr32_solver_class_t c);
const char *xr32_taxonomy_name(xr32_taxonomy_t t);


/// one semantic record, in memory. Position is a linear index into the view it came from.
struct xr32_semantic_record_t {
	uint32 position;
	uint8  semantic_class;
	uint8  semantic_parameter;
	uint8  coverage_alpha8;
	uint8  under_r, under_g, under_b;
	bool   has_under;
};


/// one solved edge candidate, kept so the port can be diagnosed against the oracle
struct xr32_edge_candidate_t {
	uint32 y, x;
	uint8  er, eg, eb;                 ///< the observed pixel
	xr32_solver_class_t cls;
	int    marker_index;
	double residual;
	double alpha_raw;                  ///< before clamping, the value the class test uses
	double alpha_clamped;
	int    coverage;                   ///< round(alpha_clamped * 255), banker's rounding
	bool   has_under;
	uint8  under_r, under_g, under_b;
	bool   has_rival;
	uint8  rival_r, rival_g, rival_b;
	bool   touches_hole;
};


struct xr32_semantic_counters_t {
	uint32 rgba32_images_seen = 0;
	uint32 exact_marker_records = 0;
	uint32 clean_semantic_edges = 0;
	uint32 ambiguous_edges = 0;
	uint32 unrecoverable_edges = 0;
	uint32 player1_records = 0;
	uint32 player2_records = 0;
	uint32 light_marker_records = 0;
	uint32 semantic_records_total = 0;
	uint64 rgba_raw_bytes = 0;
	uint64 rgba_compressed_bytes = 0;
	uint64 semantic_bytes = 0;
	uint32 xr32_nodes_written = 0;
	uint64 extract_micros = 0;
	uint64 compress_micros = 0;
	uint64 serialise_micros = 0;
};

extern xr32_semantic_counters_t xr32_semantic_counters;


/**
 * Extract the semantic records of one RGBA view.
 *
 * @param rgba   w*h*4 bytes, straight RGBA8888, row major, NOT premultiplied and with the
 *               source alpha convention (255 = opaque), not makeobj's inverted one
 * @param out    receives the records, sorted by position, exactly as records.py orders them
 * @param edges  optional: every solved edge candidate, for the equivalence harness
 */
void xr32_extract_semantics(const uint8 *rgba, int w, int h,
                             std::vector<xr32_semantic_record_t> &out,
                             std::vector<xr32_edge_candidate_t> *edges);

/// diagnostic dump command, defined in xr32_semanticdump.cc
int xr32_semanticdump_main(const char *png, const char *recs_out, const char *cand_out,
                            int tile_size);

/// is the XR32 writer enabled at all? (env MAKEOBJ_XR32_WRITE=1)
bool xr32_writer_enabled();

/// getenv(name), or getenv(deprecated_name) with a warning: the makeobj variables were called STLAB_* before
const char *xr32_makeobj_getenv(const char *name, const char *deprecated_name);

#endif

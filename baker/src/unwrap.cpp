// Lightmap UVs (TEXCOORD_1) for the whole scene in one atlas, via xatlas.
// xatlas splits vertices along chart seams; each primitive is rebuilt from its xref table.
#include <algorithm>
#include <chrono>
#include <cstdio>

#include "common.h"
#include "xatlas.h"

bool unwrapLightmapUvs(Scene& scene, int resolution) {
  auto t0 = std::chrono::steady_clock::now();
  xatlas::Atlas* atlas = xatlas::Create();

  std::vector<std::vector<V3>> scaled;  // positions scaled by the texel density of each primitive
  std::vector<size_t> meshPrim;  // xatlas mesh index -> primitive index (baked primitives only)
  for (size_t pi = 0; pi < scene.prims.size(); ++pi) {
    const Primitive& p = scene.prims[pi];
    if (!p.baked || p.vertexLit) continue;
    scaled.emplace_back(p.pos);
    for (auto& q : scaled.back()) q *= p.density;
    meshPrim.push_back(pi);
    xatlas::MeshDecl decl;
    decl.vertexCount = uint32_t(p.pos.size());
    decl.vertexPositionData = scaled.back().data();
    decl.vertexPositionStride = sizeof(V3);
    decl.vertexNormalData = p.nrm.data();
    decl.vertexNormalStride = sizeof(V3);
    decl.indexCount = uint32_t(p.idx.size());
    decl.indexData = p.idx.data();
    decl.indexFormat = xatlas::IndexFormat::UInt32;
    xatlas::AddMeshError err = xatlas::AddMesh(atlas, decl, uint32_t(scene.prims.size()));
    if (err != xatlas::AddMeshError::Success) {
      std::fprintf(stderr, "xatlas AddMesh: %s\n", xatlas::StringForEnum(err));
      xatlas::Destroy(atlas);
      return false;
    }
  }

  xatlas::ChartOptions chart;
  chart.maxCost = 4.0f;  // fewer, larger charts: less padding overhead in a small atlas
  xatlas::PackOptions pack;
  pack.resolution = uint32_t(resolution);
  pack.texelsPerUnit = 0.0f;  // pick the density that fills one atlas of `resolution`
  pack.padding = 2;
  pack.bilinear = true;
  pack.blockAlign = false;  // block alignment only helps block-compressed textures
  xatlas::Generate(atlas, chart, pack);
  // The texel density xatlas estimates for `resolution` can overshoot it (one oversized atlas, or
  // several once the density is fixed); re-pack the same charts at a lower density until one fits.
  for (int attempt = 0;
       attempt < 20 && (atlas->atlasCount > 1 || std::max(atlas->width, atlas->height) > uint32_t(resolution));
       ++attempt) {
    float shrink = atlas->atlasCount > 1 ? 0.95f : 0.98f * float(resolution) / float(std::max(atlas->width, atlas->height));
    pack.texelsPerUnit = atlas->texelsPerUnit * shrink;
    xatlas::PackCharts(atlas, pack);
  }

  if (atlas->atlasCount != 1)
    std::fprintf(stderr, "warning: xatlas produced %u atlases, only the first is baked\n", atlas->atlasCount);
  std::printf("  atlas %ux%u, %u charts, %.1f texels/m, utilization %.0f%%\n", atlas->width, atlas->height,
              atlas->chartCount, atlas->texelsPerUnit, atlas->utilization ? atlas->utilization[0] * 100.0f : 0.0f);

  // The lightmap keeps the atlas size (<= resolution), so texel centres line up with xatlas' grid.
  scene.lightmapWidth = int(atlas->width);
  scene.lightmapHeight = int(atlas->height);
  const float invW = 1.0f / float(atlas->width), invH = 1.0f / float(atlas->height);
  for (uint32_t m = 0; m < atlas->meshCount; ++m) {
    const xatlas::Mesh& mesh = atlas->meshes[m];
    Primitive& p = scene.prims[meshPrim[m]];
    Primitive out;
    out.material = p.material;
    out.baked = true;
    out.density = p.density;
    out.name = p.name;
    out.pos.resize(mesh.vertexCount);
    out.nrm.resize(mesh.vertexCount);
    out.uv0.resize(mesh.vertexCount);
    out.uv1.resize(mesh.vertexCount);
    for (uint32_t v = 0; v < mesh.vertexCount; ++v) {
      const xatlas::Vertex& xv = mesh.vertexArray[v];
      out.pos[v] = p.pos[xv.xref];
      out.nrm[v] = p.nrm[xv.xref];
      out.uv0[v] = p.uv0[xv.xref];
      // atlasIndex -1 marks faces xatlas ignored (degenerate); they get no lightmap texels.
      out.uv1[v] = xv.atlasIndex == 0 ? V2{xv.uv[0] * invW, xv.uv[1] * invH} : V2{0, 0};
    }
    out.idx.assign(mesh.indexArray, mesh.indexArray + mesh.indexCount);
    p = std::move(out);
  }
  xatlas::Destroy(atlas);
  std::printf("  unwrap %.1f s\n",
              std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count());
  return true;
}

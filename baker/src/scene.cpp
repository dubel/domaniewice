// glTF input (cgltf) and output (hand-written .gltf + .bin with a TEXCOORD_1 lightmap channel).
#define CGLTF_IMPLEMENTATION
#include "cgltf.h"
#include "stb_image.h"

#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>

#include "common.h"

namespace fs = std::filesystem;

static int imageIndex(const cgltf_data* data, const cgltf_texture_view& view) {
  if (!view.texture || !view.texture->image) return -1;
  return int(view.texture->image - data->images);
}

static V3 xformPoint(const float m[16], const V3& p) {  // column-major 4x4
  return {m[0] * p.x + m[4] * p.y + m[8] * p.z + m[12], m[1] * p.x + m[5] * p.y + m[9] * p.z + m[13],
          m[2] * p.x + m[6] * p.y + m[10] * p.z + m[14]};
}

static V3 xformNormal(const float m[16], const V3& n) {
  // Inverse transpose of the upper 3x3 via cofactors (handles non-uniform scale).
  V3 c0(m[0], m[1], m[2]), c1(m[4], m[5], m[6]), c2(m[8], m[9], m[10]);
  V3 r0 = cross(c1, c2), r1 = cross(c2, c0), r2 = cross(c0, c1);
  return normalize(r0 * n.x + r1 * n.y + r2 * n.z);
}

static void addNode(const cgltf_data* data, const cgltf_node* node, Scene& scene) {
  if (node->mesh) {
    float world[16];
    cgltf_node_transform_world(node, world);
    for (cgltf_size p = 0; p < node->mesh->primitives_count; ++p) {
      const cgltf_primitive& src = node->mesh->primitives[p];
      if (src.type != cgltf_primitive_type_triangles) continue;
      const cgltf_accessor *pos = nullptr, *nrm = nullptr, *uv0 = nullptr;
      for (cgltf_size a = 0; a < src.attributes_count; ++a) {
        const cgltf_attribute& at = src.attributes[a];
        if (at.type == cgltf_attribute_type_position) pos = at.data;
        if (at.type == cgltf_attribute_type_normal) nrm = at.data;
        if (at.type == cgltf_attribute_type_texcoord && at.index == 0) uv0 = at.data;
      }
      if (!pos) continue;
      Primitive prim;
      prim.name = node->name ? node->name : "";
      prim.material = src.material ? int(src.material - data->materials) : -1;
      prim.pos.resize(pos->count);
      prim.nrm.resize(pos->count);
      prim.uv0.resize(pos->count);
      for (cgltf_size i = 0; i < pos->count; ++i) {
        float v[3] = {0, 0, 0};
        cgltf_accessor_read_float(pos, i, v, 3);
        prim.pos[i] = xformPoint(world, V3(v[0], v[1], v[2]));
        if (nrm) {
          cgltf_accessor_read_float(nrm, i, v, 3);
          prim.nrm[i] = xformNormal(world, V3(v[0], v[1], v[2]));
        }
        if (uv0) {
          cgltf_accessor_read_float(uv0, i, v, 2);
          prim.uv0[i] = {v[0], v[1]};
        }
      }
      if (src.indices) {
        prim.idx.resize(src.indices->count);
        for (cgltf_size i = 0; i < src.indices->count; ++i)
          prim.idx[i] = uint32_t(cgltf_accessor_read_index(src.indices, i));
      } else {
        prim.idx.resize(pos->count);
        for (cgltf_size i = 0; i < pos->count; ++i) prim.idx[i] = uint32_t(i);
      }
      if (!nrm) {  // flat normals fallback: accumulate face normals per vertex
        for (size_t t = 0; t + 2 < prim.idx.size(); t += 3) {
          const V3 &a = prim.pos[prim.idx[t]], &b = prim.pos[prim.idx[t + 1]], &c = prim.pos[prim.idx[t + 2]];
          V3 fn = cross(b - a, c - a);
          for (int k = 0; k < 3; ++k) prim.nrm[prim.idx[t + k]] += fn;
        }
        for (auto& n : prim.nrm) n = normalize(n);
      }
      scene.prims.push_back(std::move(prim));
    }
  }
  for (cgltf_size c = 0; c < node->children_count; ++c) addNode(data, node->children[c], scene);
}

bool loadGltf(const std::string& path, Scene& scene) {
  cgltf_options options{};
  cgltf_data* data = nullptr;
  if (cgltf_parse_file(&options, path.c_str(), &data) != cgltf_result_success) {
    std::fprintf(stderr, "cannot parse %s\n", path.c_str());
    return false;
  }
  if (cgltf_load_buffers(&options, data, path.c_str()) != cgltf_result_success) {
    std::fprintf(stderr, "cannot load buffers of %s\n", path.c_str());
    cgltf_free(data);
    return false;
  }

  fs::path base = fs::absolute(fs::path(path)).parent_path();
  for (cgltf_size i = 0; i < data->images_count; ++i) {
    std::string uri = data->images[i].uri ? data->images[i].uri : "";
    std::vector<char> decoded(uri.begin(), uri.end());
    decoded.push_back(0);
    cgltf_decode_uri(decoded.data());
    scene.imagePaths.push_back(uri.empty() ? "" : (base / decoded.data()).string());
  }
  scene.images.resize(data->images_count);

  for (cgltf_size i = 0; i < data->materials_count; ++i) {
    const cgltf_material& m = data->materials[i];
    Material out;
    out.name = m.name ? m.name : "";
    if (m.has_pbr_metallic_roughness) {
      const auto& pbr = m.pbr_metallic_roughness;
      out.baseColor = V3(pbr.base_color_factor[0], pbr.base_color_factor[1], pbr.base_color_factor[2]);
      out.baseAlpha = pbr.base_color_factor[3];
      out.metallic = pbr.metallic_factor;
      out.roughness = pbr.roughness_factor;
      out.baseImg = imageIndex(data, pbr.base_color_texture);
      out.mrImg = imageIndex(data, pbr.metallic_roughness_texture);
    }
    out.normalImg = imageIndex(data, m.normal_texture);
    out.normalScale = m.normal_texture.texture ? m.normal_texture.scale : 1.0f;
    out.occlusionImg = imageIndex(data, m.occlusion_texture);
    out.emissiveImg = imageIndex(data, m.emissive_texture);
    out.emissive = V3(m.emissive_factor[0], m.emissive_factor[1], m.emissive_factor[2]);
    out.masked = m.alpha_mode == cgltf_alpha_mode_mask;
    out.blend = m.alpha_mode == cgltf_alpha_mode_blend;
    out.alphaCutoff = m.alpha_cutoff;
    out.doubleSided = m.double_sided;
    scene.mats.push_back(out);
  }
  if (scene.mats.empty()) scene.mats.push_back(Material{"default"});

  const cgltf_scene* sc = data->scene ? data->scene : (data->scenes_count ? &data->scenes[0] : nullptr);
  if (sc) {
    for (cgltf_size n = 0; n < sc->nodes_count; ++n) addNode(data, sc->nodes[n], scene);
  } else {
    for (cgltf_size n = 0; n < data->nodes_count; ++n)
      if (!data->nodes[n].parent) addNode(data, &data->nodes[n], scene);
  }
  for (auto& p : scene.prims)
    if (p.material < 0) p.material = 0;
  cgltf_free(data);
  return !scene.prims.empty();
}

// Decodes the images the tracer samples: base color (albedo, alpha mask) and metallic-roughness.
void loadTracedImages(Scene& scene) {
  std::vector<bool> needed(scene.images.size(), false);
  for (const auto& m : scene.mats) {
    if (m.baseImg >= 0) needed[m.baseImg] = true;
    if (m.mrImg >= 0) needed[m.mrImg] = true;
  }
  for (size_t i = 0; i < needed.size(); ++i) {
    if (!needed[i] || scene.imagePaths[i].empty()) continue;
    int w, h, c;
    uint8_t* px = stbi_load(scene.imagePaths[i].c_str(), &w, &h, &c, 4);
    if (!px) {
      std::fprintf(stderr, "warning: cannot decode %s\n", scene.imagePaths[i].c_str());
      continue;
    }
    scene.images[i].w = w;
    scene.images[i].h = h;
    scene.images[i].rgba.assign(px, px + size_t(w) * h * 4);
    stbi_image_free(px);
  }
}

// ---------------------------------------------------------------------------------------------
// Output

namespace {

struct JsonList {
  std::string text;
  int count = 0;
  int add(const std::string& item) {
    if (count) text += ",";
    text += item;
    return count++;
  }
};

std::string esc(const std::string& s) {
  std::string out;
  for (char ch : s) {
    if (ch == '"' || ch == '\\') out += '\\';
    if (uint8_t(ch) < 0x20) continue;
    out += ch;
  }
  return out;
}

std::string fmt(const char* f, ...) __attribute__((format(printf, 1, 2)));
std::string fmt(const char* f, ...) {
  char buf[1024];
  va_list ap;
  va_start(ap, f);
  std::vsnprintf(buf, sizeof buf, f, ap);
  va_end(ap);
  return buf;
}

struct GltfBuilder {
  std::vector<uint8_t> bin;
  JsonList views, accessors;

  int addView(const void* data, size_t bytes, int target) {
    while (bin.size() % 4) bin.push_back(0);
    size_t offset = bin.size();
    bin.insert(bin.end(), (const uint8_t*)data, (const uint8_t*)data + bytes);
    return views.add(fmt("{\"buffer\":0,\"byteOffset\":%zu,\"byteLength\":%zu,\"target\":%d}", offset, bytes, target));
  }
  int addVec(const std::vector<V3>& v, bool minmax) {
    int view = addView(v.data(), v.size() * sizeof(V3), 34962);
    std::string extra;
    if (minmax) {
      V3 lo(1e30f, 1e30f, 1e30f), hi(-1e30f, -1e30f, -1e30f);
      for (const auto& p : v) {
        lo = V3(std::fmin(lo.x, p.x), std::fmin(lo.y, p.y), std::fmin(lo.z, p.z));
        hi = V3(std::fmax(hi.x, p.x), std::fmax(hi.y, p.y), std::fmax(hi.z, p.z));
      }
      extra = fmt(",\"min\":[%g,%g,%g],\"max\":[%g,%g,%g]", lo.x, lo.y, lo.z, hi.x, hi.y, hi.z);
    }
    return accessors.add(fmt("{\"bufferView\":%d,\"componentType\":5126,\"count\":%zu,\"type\":\"VEC3\"%s}", view,
                             v.size(), extra.c_str()));
  }
  int addUv(const std::vector<V2>& v) {
    int view = addView(v.data(), v.size() * sizeof(V2), 34962);
    return accessors.add(fmt("{\"bufferView\":%d,\"componentType\":5126,\"count\":%zu,\"type\":\"VEC2\"}", view, v.size()));
  }
  int addIndices(const std::vector<uint32_t>& v) {
    int view = addView(v.data(), v.size() * sizeof(uint32_t), 34963);
    return accessors.add(fmt("{\"bufferView\":%d,\"componentType\":5125,\"count\":%zu,\"type\":\"SCALAR\"}", view, v.size()));
  }
};

}  // namespace

bool writeGltf(const Scene& scene, const std::string& outDir, const std::string& name) {
  GltfBuilder b;
  JsonList prims;
  for (const auto& p : scene.prims) {
    int pos = b.addVec(p.pos, true), nrm = b.addVec(p.nrm, false), uv0 = b.addUv(p.uv0);
    std::string lightmapUv = p.baked && !p.vertexLit ? fmt(",\"TEXCOORD_1\":%d", b.addUv(p.uv1)) : "";
    if (p.vertexLit) lightmapUv = fmt(",\"_IRR\":%d", b.addVec(p.irr, false));
    int idx = b.addIndices(p.idx);
    prims.add(fmt("{\"attributes\":{\"POSITION\":%d,\"NORMAL\":%d,\"TEXCOORD_0\":%d%s},\"indices\":%d,"
                  "\"material\":%d,\"extras\":{\"nazwa\":\"%s\"}}",
                  pos, nrm, uv0, lightmapUv.c_str(), idx, p.material, esc(p.name).c_str()));
  }

  // One texture per source image; URIs point back at the source files (relative to outDir).
  JsonList images, textures;
  for (size_t i = 0; i < scene.imagePaths.size(); ++i) {
    std::string rel = fs::relative(scene.imagePaths[i], fs::absolute(outDir)).generic_string();
    images.add("{\"uri\":\"" + esc(rel) + "\"}");
    textures.add(fmt("{\"source\":%zu,\"sampler\":0}", i));
  }

  JsonList mats;
  for (const auto& m : scene.mats) {
    std::string pbr = fmt("\"baseColorFactor\":[%g,%g,%g,%g],\"metallicFactor\":%g,\"roughnessFactor\":%g", m.baseColor.x,
                          m.baseColor.y, m.baseColor.z, m.baseAlpha, m.metallic, m.roughness);
    if (m.baseImg >= 0) pbr += fmt(",\"baseColorTexture\":{\"index\":%d}", m.baseImg);
    if (m.mrImg >= 0) pbr += fmt(",\"metallicRoughnessTexture\":{\"index\":%d}", m.mrImg);
    std::string s = "{\"name\":\"" + esc(m.name) + "\",\"pbrMetallicRoughness\":{" + pbr + "}";
    if (m.normalImg >= 0) s += fmt(",\"normalTexture\":{\"index\":%d,\"scale\":%g}", m.normalImg, m.normalScale);
    if (m.occlusionImg >= 0) s += fmt(",\"occlusionTexture\":{\"index\":%d}", m.occlusionImg);
    if (m.emissiveImg >= 0) s += fmt(",\"emissiveTexture\":{\"index\":%d}", m.emissiveImg);
    if (maxComp(m.emissive) > 0) s += fmt(",\"emissiveFactor\":[%g,%g,%g]", m.emissive.x, m.emissive.y, m.emissive.z);
    if (m.masked) s += fmt(",\"alphaMode\":\"MASK\",\"alphaCutoff\":%g", m.alphaCutoff);
    if (m.blend) s += ",\"alphaMode\":\"BLEND\"";
    if (m.doubleSided) s += ",\"doubleSided\":true";
    mats.add(s + "}");
  }

  std::string binName = name + ".bin";
  std::string json =
      "{\"asset\":{\"version\":\"2.0\",\"generator\":\"gi-baker\"},\"scene\":0,\"scenes\":[{\"nodes\":[0]}],"
      "\"nodes\":[{\"mesh\":0,\"name\":\"" + esc(name) + "\"}],"
      "\"meshes\":[{\"primitives\":[" + prims.text + "]}],"
      "\"materials\":[" + mats.text + "],"
      "\"textures\":[" + textures.text + "],\"images\":[" + images.text + "],"
      "\"samplers\":[{\"magFilter\":9729,\"minFilter\":9987,\"wrapS\":10497,\"wrapT\":10497}],"
      "\"accessors\":[" + b.accessors.text + "],\"bufferViews\":[" + b.views.text + "],"
      "\"buffers\":[{\"uri\":\"" + esc(binName) + "\",\"byteLength\":" + std::to_string(b.bin.size()) + "}]}";

  std::ofstream jf(fs::path(outDir) / (name + ".gltf"), std::ios::binary);
  std::ofstream bf(fs::path(outDir) / binName, std::ios::binary);
  if (!jf || !bf) return false;
  jf << json;
  bf.write((const char*)b.bin.data(), std::streamsize(b.bin.size()));
  return bool(jf) && bool(bf);
}

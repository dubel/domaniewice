// Embree path tracer shared by the lightmap and probe bakes.
#pragma once
#include <embree4/rtcore.h>

#include <algorithm>
#include <cstring>
#include <limits>

#include "common.h"

namespace tracer {

inline constexpr float kPi = 3.14159265358979f;

struct Rng {  // PCG32
  uint64_t state, inc;
  float lead[4] = {};  // well-spread values handed out before the random ones
  int used = 4;
  Rng(uint64_t seed, uint64_t seq) : state(0), inc((seq << 1u) | 1u) {
    next();
    state += seed;
    next();
  }
  uint32_t next() {
    uint64_t old = state;
    state = old * 6364136223846793005ULL + inc;
    uint32_t xorshifted = uint32_t(((old >> 18u) ^ old) >> 27u);
    uint32_t rot = uint32_t(old >> 59u);
    return (xorshifted >> rot) | (xorshifted << ((-rot) & 31));
  }
  float uniform() { return used < 4 ? lead[used++] : float(next() >> 8) * (1.0f / 16777216.0f); }
  // Sample `s` of a texel: its first direction comes from the 4D R-sequence, shifted per texel, so directions
  // cover the hemisphere and the windows evenly. endStratum() returns to plain random numbers.
  void stratum(const float shift[4], int s) {
    static constexpr double kStep[4] = {0.8566748838545029, 0.7338918566271260, 0.6287067210378087, 0.5385972572236101};
    for (int k = 0; k < 4; ++k) {
      const double v = shift[k] + kStep[k] * (s + 1);
      lead[k] = std::fmin(float(v - std::floor(v)), 0.99999994f);
    }
    used = 0;
  }
  void endStratum() { used = 4; }
};

inline void onb(const V3& n, V3& t, V3& b) {  // Duff et al. 2017
  float s = std::copysign(1.0f, n.z);
  float a = -1.0f / (s + n.z), c = n.x * n.y * a;
  t = V3(1.0f + s * n.x * n.x * a, s * c, -s * n.x);
  b = V3(c, s + n.y * n.y * a, -n.y);
}

inline V3 cosineSample(const V3& n, Rng& rng) {
  float r = std::sqrt(rng.uniform()), phi = 2 * kPi * rng.uniform();
  V3 t, b;
  onb(n, t, b);
  float x = r * std::cos(phi), y = r * std::sin(phi), z = std::sqrt(std::fmax(0.0f, 1 - x * x - y * y));
  return normalize(t * x + b * y + n * z);
}

inline float srgbToLinear(uint8_t v) {
  static float lut[256];
  static bool init = [] {
    for (int i = 0; i < 256; ++i) {
      float c = i / 255.0f;
      lut[i] = c <= 0.04045f ? c / 12.92f : std::pow((c + 0.055f) / 1.055f, 2.4f);
    }
    return true;
  }();
  (void)init;
  return lut[v];
}

inline const uint8_t* texel(const Image& img, V2 uv) {  // nearest, repeat
  float u = uv.x - std::floor(uv.x), v = uv.y - std::floor(uv.y);
  int x = std::min(int(u * img.w), img.w - 1), y = std::min(int(v * img.h), img.h - 1);
  return &img.rgba[(size_t(y) * img.w + x) * 4];
}

struct Tri {
  uint32_t v[3];  // indices into the flattened vertex arrays
  int mat;
  bool atlas;  // lit through the lightmap, not per vertex
};

struct Tracer {
  const Scene& scene;
  const Lighting& light;
  std::vector<V3> pos, nrm;
  std::vector<V2> uv0, uv1;
  std::vector<Tri> tris;
  std::vector<std::vector<uint32_t>> geomTris;  // geomID -> primID -> tri
  float eps = 1e-3f;
  RTCDevice device = nullptr;
  RTCScene rtc = nullptr;

  explicit Tracer(const Scene& s, const Lighting& l) : scene(s), light(l) {
    for (const auto& p : scene.prims) {
      if (!p.baked) continue;
      uint32_t base = uint32_t(pos.size());
      pos.insert(pos.end(), p.pos.begin(), p.pos.end());
      nrm.insert(nrm.end(), p.nrm.begin(), p.nrm.end());
      uv0.insert(uv0.end(), p.uv0.begin(), p.uv0.end());
      uv1.insert(uv1.end(), p.uv1.begin(), p.uv1.end());
      uv1.resize(pos.size());  // vertex-lit primitives have no atlas UVs
      for (size_t t = 0; t + 2 < p.idx.size(); t += 3)
        tris.push_back({{base + p.idx[t], base + p.idx[t + 1], base + p.idx[t + 2]}, p.material, !p.vertexLit});
    }
    V3 lo(1e30f, 1e30f, 1e30f), hi(-1e30f, -1e30f, -1e30f);
    for (const auto& p : pos) {
      lo = V3(std::fmin(lo.x, p.x), std::fmin(lo.y, p.y), std::fmin(lo.z, p.z));
      hi = V3(std::fmax(hi.x, p.x), std::fmax(hi.y, p.y), std::fmax(hi.z, p.z));
    }
    eps = std::fmin(1.5e-3f, std::fmax(1e-4f, length(hi - lo) * 5e-5f));
    std::printf("  %zu triangles, %zu vertices, ray offset %.2f mm\n", tris.size(), pos.size(), eps * 1000);
    build();
  }

  ~Tracer() {
    if (rtc) rtcReleaseScene(rtc);
    if (device) rtcReleaseDevice(device);
  }

  // Rejects hits on alpha-masked texels (leaves, curtains) for both closest-hit and shadow rays.
  static void alphaFilter(const RTCFilterFunctionNArguments* args) {
    if (!args->valid[0]) return;
    auto* self = static_cast<const Tracer*>(args->geometryUserPtr);
    unsigned geom = RTCHitN_geomID(args->hit, args->N, 0), prim = RTCHitN_primID(args->hit, args->N, 0);
    const Tri& t = self->tris[self->geomTris[geom][prim]];
    float u = RTCHitN_u(args->hit, args->N, 0), v = RTCHitN_v(args->hit, args->N, 0);
    if (self->alpha(t, u, v) < self->scene.mats[t.mat].alphaCutoff) args->valid[0] = 0;
  }

  float alpha(const Tri& t, float u, float v) const {
    const Material& m = scene.mats[t.mat];
    float a = m.baseAlpha;
    if (m.baseImg >= 0 && !scene.images[m.baseImg].rgba.empty()) {
      V2 uv = lerpUv(uv0, t, u, v);
      a *= texel(scene.images[m.baseImg], uv)[3] / 255.0f;
    }
    return a;
  }

  static V2 lerpUv(const std::vector<V2>& a, const Tri& t, float u, float v) {
    float w = 1 - u - v;
    return {a[t.v[0]].x * w + a[t.v[1]].x * u + a[t.v[2]].x * v, a[t.v[0]].y * w + a[t.v[1]].y * u + a[t.v[2]].y * v};
  }

  void build() {
    device = rtcNewDevice(nullptr);
    rtc = rtcNewScene(device);
    rtcSetSceneBuildQuality(rtc, RTC_BUILD_QUALITY_HIGH);
    std::vector<uint32_t> opaque, masked;
    for (uint32_t i = 0; i < tris.size(); ++i) (scene.mats[tris[i].mat].masked ? masked : opaque).push_back(i);
    for (int pass = 0; pass < 2; ++pass) {
      const auto& list = pass ? masked : opaque;
      if (list.empty()) continue;
      RTCGeometry g = rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
      auto* vb = static_cast<float*>(rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3,
                                                             3 * sizeof(float), pos.size()));
      std::memcpy(vb, pos.data(), pos.size() * sizeof(V3));
      auto* ib = static_cast<uint32_t*>(rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3,
                                                                3 * sizeof(uint32_t), list.size()));
      for (size_t i = 0; i < list.size(); ++i)
        for (int k = 0; k < 3; ++k) ib[i * 3 + k] = tris[list[i]].v[k];
      if (pass) {
        rtcSetGeometryUserData(g, this);
        rtcSetGeometryIntersectFilterFunction(g, alphaFilter);
        rtcSetGeometryOccludedFilterFunction(g, alphaFilter);
      }
      rtcCommitGeometry(g);
      unsigned id = rtcAttachGeometry(rtc, g);
      rtcReleaseGeometry(g);
      if (geomTris.size() <= id) geomTris.resize(id + 1);
      geomTris[id] = list;
    }
    rtcCommitScene(rtc);
  }

  V3 sky(const V3& d) const {
    if (d.y < 0) return light.ground;
    float t = std::sqrt(d.y);
    return light.skyHorizon * (1 - t) + light.skyZenith * t;
  }

  bool occluded(const V3& o, const V3& d, float tfar) const {
    RTCRay ray{};
    ray.org_x = o.x; ray.org_y = o.y; ray.org_z = o.z;
    ray.dir_x = d.x; ray.dir_y = d.y; ray.dir_z = d.z;
    ray.tnear = 0; ray.tfar = tfar; ray.mask = 0xFFFFFFFF;
    rtcOccluded1(rtc, &ray);
    return ray.tfar < 0;
  }

  struct Hit {
    bool valid = false, backface = false;
    V3 p, n, ng;
    const Tri* tri = nullptr;
    float u = 0, v = 0;
  };

  Hit intersect(const V3& o, const V3& d, float tfar = std::numeric_limits<float>::infinity()) const {
    RTCRayHit rh{};
    rh.ray.org_x = o.x; rh.ray.org_y = o.y; rh.ray.org_z = o.z;
    rh.ray.dir_x = d.x; rh.ray.dir_y = d.y; rh.ray.dir_z = d.z;
    rh.ray.tnear = 0; rh.ray.tfar = tfar; rh.ray.mask = 0xFFFFFFFF;
    rh.hit.geomID = RTC_INVALID_GEOMETRY_ID;
    rh.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(rtc, &rh);
    Hit h;
    if (rh.hit.geomID == RTC_INVALID_GEOMETRY_ID) return h;
    h.valid = true;
    h.tri = &tris[geomTris[rh.hit.geomID][rh.hit.primID]];
    h.u = rh.hit.u;
    h.v = rh.hit.v;
    const V3 &a = pos[h.tri->v[0]], &b = pos[h.tri->v[1]], &c = pos[h.tri->v[2]];
    float w = 1 - h.u - h.v;
    h.p = a * w + b * h.u + c * h.v;
    h.ng = normalize(cross(b - a, c - a));  // glTF front faces are counter-clockwise
    h.n = normalize(nrm[h.tri->v[0]] * w + nrm[h.tri->v[1]] * h.u + nrm[h.tri->v[2]] * h.v);
    h.backface = dot(h.ng, d) > 0;
    if (h.backface) {  // shade the side the ray arrived from
      h.ng = -h.ng;
      h.n = -h.n;
    }
    if (dot(h.n, h.ng) < 0) h.n = h.ng;
    return h;
  }

  static bool inside(const Portal& q, const V3& p) {
    return p.x > q.lo.x && p.y > q.lo.y && p.z > q.lo.z && p.x < q.hi.x && p.y < q.hi.y && p.z < q.hi.z;
  }

  // Direction from p over the hemisphere of n. `w` corrects for sampling other than cosine (1 = plain
  // cosine sampling); 0 means the sample carries nothing. In rooms with portals: a 50/50 mixture.
  V3 sampleDir(const V3& p, const V3& n, const V3& ng, Rng& rng, float& w) const {
    const Portal* use[8];
    int count = 0;
    for (const Portal& q : light.portals)
      if (count < 8 && inside(q, p)) use[count++] = &q;
    w = 1;
    if (!count) {
      V3 d = cosineSample(n, rng);
      return dot(d, ng) <= 0 ? d - ng * (2 * dot(d, ng)) : d;
    }
    V3 d;
    if (rng.uniform() < 0.5f) {
      d = cosineSample(n, rng);
    } else {
      const Portal& q = *use[std::min(int(rng.uniform() * count), count - 1)];
      float a = rng.uniform(), b = rng.uniform();
      d = normalize(q.o + q.u * a + q.v * b - p);
    }
    float c = dot(n, d);
    if (c <= 0 || dot(ng, d) <= 0) {
      w = 0;
      return d;
    }
    float pdf = 0;
    for (int i = 0; i < count; ++i) {
      const Portal& q = *use[i];
      V3 m = cross(q.u, q.v);  // length = area
      float dn = dot(m, d);
      if (std::fabs(dn) < 1e-9f) continue;
      float t = dot(m, q.o - p) / dn;
      if (t <= 0) continue;
      V3 r = p + d * t - q.o;
      float a = dot(r, q.u) / dot(q.u, q.u), b = dot(r, q.v) / dot(q.v, q.v);
      if (a >= 0 && a <= 1 && b >= 0 && b <= 1) pdf += t * t / std::fabs(dn);
    }
    w = (c / kPi) / (0.5f * c / kPi + 0.5f * pdf / float(count));
    return d;
  }

  // Diffuse albedo at a hit: base color x (1 - metallic), linear.
  V3 albedo(const Tri& t, float u, float v) const {
    const Material& m = scene.mats[t.mat];
    V2 uv = lerpUv(uv0, t, u, v);
    V3 c = m.baseColor;
    if (m.baseImg >= 0 && !scene.images[m.baseImg].rgba.empty()) {
      const uint8_t* px = texel(scene.images[m.baseImg], uv);
      c *= V3(srgbToLinear(px[0]), srgbToLinear(px[1]), srgbToLinear(px[2]));
    }
    float metal = m.metallic;
    if (m.mrImg >= 0 && !scene.images[m.mrImg].rgba.empty()) metal *= texel(scene.images[m.mrImg], uv)[2] / 255.0f;
    c *= 1.0f - metal;
    return V3(std::fmin(c.x, 0.95f), std::fmin(c.y, 0.95f), std::fmin(c.z, 0.95f));
  }

  V3 sunSampleDir(Rng& rng) const {
    V3 t, b;
    onb(light.sunDir, t, b);
    float r = std::tan(light.sunAngularRadius) * std::sqrt(rng.uniform()), phi = 2 * kPi * rng.uniform();
    return normalize(light.sunDir + t * (r * std::cos(phi)) + b * (r * std::sin(phi)));
  }

  // Direct sun irradiance at a surface point (shadow ray towards a jittered point on the disc).
  V3 sunIrradiance(const V3& p, const V3& n, const V3& ng, Rng& rng) const {
    V3 l = sunSampleDir(rng);
    float c = dot(n, l);
    if (c <= 0 || dot(ng, l) <= 0) return {};
    if (occluded(p + ng * eps, l, std::numeric_limits<float>::infinity())) return {};
    return light.sunColor * (light.sunIrradiance * c);
  }

  // Direct irradiance from the lamps (one shadow ray each towards a random point of the sphere). `toLight` returns the
  // luminance-weighted direction. n of length 0 = no cosine: the caller weights the direction itself.
  V3 lampIrradiance(const V3& p, const V3& n, const V3& ng, Rng& rng, V3* toLight = nullptr) const {
    V3 E;
    for (const Lamp& q : light.lamps) {
      V3 t, b, axis = normalize(q.p - p);
      onb(axis, t, b);
      const float r = q.radius * 0.8f * std::sqrt(rng.uniform()), phi = 2 * kPi * rng.uniform();
      const V3 l = q.p + t * (r * std::cos(phi)) + b * (r * std::sin(phi)) - p;
      const float d2 = dot(l, l), d = std::sqrt(d2);
      const V3 u = l / d;
      const float c = dot(n, u);
      if (c <= 0 || dot(ng, u) <= 0 || d <= q.radius) continue;
      if (occluded(p + ng * eps, u, d - q.radius)) continue;
      const V3 e = q.intensity * (c / std::fmax(d2, 0.02f));
      E += e;
      if (toLight) *toLight += u * (e.x * 0.2126f + e.y * 0.7152f + e.z * 0.0722f);
    }
    return E;
  }

  // First-pass irradiance at a hit, bilinear.
  V3 gathered(const Hit& h) const {
    const int W = scene.lightmapWidth, H = scene.lightmapHeight;
    const V2 uv = lerpUv(uv1, *h.tri, h.u, h.v);
    const float x = std::fmin(std::fmax(uv.x * W - 0.5f, 0.0f), W - 1.001f), y = std::fmin(std::fmax(uv.y * H - 0.5f, 0.0f), H - 1.001f);
    const int x0 = int(x), y0 = int(y);
    const float fx = x - x0, fy = y - y0;
    const auto at = [&](int i, int j) { const float* c = &light.gather[(size_t(j) * W + i) * 3]; return V3(c[0], c[1], c[2]); };
    return (at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx) * (1 - fy) + (at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx) * fy;
  }

  // Radiance arriving at the texel from direction d (cosine-sampled), with up to `bounces` diffuse bounces.
  V3 radiance(V3 o, V3 d, int bounces, Rng& rng, bool& firstBackface) const {
    V3 L, T(1, 1, 1);
    for (int depth = 0; depth < bounces; ++depth) {
      Hit h = intersect(o, d);
      if (!h.valid) {
        L += T * sky(d);
        break;
      }
      const Material& m = scene.mats[h.tri->mat];
      if (h.backface && !m.doubleSided) {  // inside of closed geometry: absorbs, flags leaks
        if (depth == 0) firstBackface = true;
        break;
      }
      V3 a = albedo(*h.tri, h.u, h.v);
      L += T * m.emissive;
      // Two-sided and translucent surfaces have one atlas value for two faces: those paths go on as usual.
      if (!light.gather.empty() && h.tri->atlas && !m.doubleSided && m.translucent <= 0) {
        V3 E = gathered(h);
        if (light.sunIrradiance > 0 && !light.gatherHasSun) E += sunIrradiance(h.p, h.n, h.ng, rng);
        L += T * a * E * (1.0f / kPi);
        break;
      }
      if (light.sunIrradiance > 0) L += T * a * sunIrradiance(h.p, h.n, h.ng, rng) * (1.0f / kPi);
      if (!light.lamps.empty()) L += T * a * lampIrradiance(h.p, h.n, h.ng, rng) * (1.0f / kPi);
      T *= a;
      if (depth >= 2) {  // Russian roulette
        float q = std::fmin(0.95f, std::fmax(0.05f, maxComp(T)));
        if (rng.uniform() > q) break;
        T *= 1.0f / q;
      }
      if (m.translucent > 0 && rng.uniform() < m.translucent) {  // continue on the far side
        h.n = -h.n;
        h.ng = -h.ng;
      }
      o = h.p + h.ng * eps;
      float w;
      d = sampleDir(o, h.n, h.ng, rng, w);
      if (w <= 0) break;
      T *= w;
    }
    return L;
  }
};

}  // namespace tracer

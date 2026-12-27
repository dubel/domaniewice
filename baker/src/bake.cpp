// Lightmap bake: rasterize triangles into the atlas, path trace irradiance per texel with Embree,
// drop texels that sit inside geometry, denoise with Open Image Denoise, dilate into the gutters.
//
// Each texel stores irradiance E (W/m^2-like): three.js adds lightMap texels to the diffuse
// irradiance, so outgoing radiance = albedo / pi * E, the same convention the tracer uses.
#include <cmath>
#include <array>
#include <map>
#include <OpenImageDenoise/oidn.hpp>
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <limits>
#include <thread>

#include "common.h"

#include "tracer.h"

using namespace tracer;

namespace {

// Per-texel surface sample produced by rasterizing the atlas.
struct Texel {
  V3 p, n, ng;
  float size = 0;    // world-space edge length of one texel on this triangle
  uint32_t tri = 0;  // index into Tracer::tris
  int quality = -1;  // -1 empty, 0 covered at the centre, 1 covered at a sub-sample
};

std::vector<Texel> rasterize(const Tracer& tr, int W, int H) {
  std::vector<Texel> g(size_t(W) * H);
  const float offs[5][2] = {{0.5f, 0.5f}, {0.2f, 0.2f}, {0.8f, 0.2f}, {0.2f, 0.8f}, {0.8f, 0.8f}};
  for (uint32_t ti = 0; ti < tr.tris.size(); ++ti) {
    const Tri& t = tr.tris[ti];
    V2 a = tr.uv1[t.v[0]], b = tr.uv1[t.v[1]], c = tr.uv1[t.v[2]];
    float ax = a.x * W, ay = a.y * H, bx = b.x * W, by = b.y * H, cx = c.x * W, cy = c.y * H;
    float area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
    if (std::fabs(area) < 1e-12f) continue;
    int x0 = std::max(0, int(std::floor(std::fmin(ax, std::fmin(bx, cx))))),
        x1 = std::min(W - 1, int(std::ceil(std::fmax(ax, std::fmax(bx, cx))))),
        y0 = std::max(0, int(std::floor(std::fmin(ay, std::fmin(by, cy))))),
        y1 = std::min(H - 1, int(std::ceil(std::fmax(ay, std::fmax(by, cy)))));
    const V3 &pa = tr.pos[t.v[0]], &pb = tr.pos[t.v[1]], &pc = tr.pos[t.v[2]];
    V3 ng = normalize(cross(pb - pa, pc - pa));
    // Single-sided faces are only ever seen from their front (counter-clockwise) side, so bake that
    // hemisphere even when the asset's vertex normals point the other way.
    const bool oneSided = !tr.scene.mats[t.mat].doubleSided;
    const float texelSize = std::sqrt(length(cross(pb - pa, pc - pa)) / std::fabs(area));
    for (int y = y0; y <= y1; ++y)
      for (int x = x0; x <= x1; ++x) {
        Texel& out = g[size_t(y) * W + x];
        for (int s = 0; s < 5; ++s) {
          if (out.quality >= 0 && out.quality <= (s ? 1 : 0)) break;  // already as good
          float px = x + offs[s][0], py = y + offs[s][1];
          float w0 = ((bx - px) * (cy - py) - (by - py) * (cx - px)) / area;
          float w1 = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) / area;
          float w2 = 1 - w0 - w1;
          if (w0 < -1e-4f || w1 < -1e-4f || w2 < -1e-4f) continue;
          out.p = pa * w0 + pb * w1 + pc * w2;
          out.n = normalize(tr.nrm[t.v[0]] * w0 + tr.nrm[t.v[1]] * w1 + tr.nrm[t.v[2]] * w2);
          if (oneSided) {
            out.ng = ng;
            if (dot(out.n, ng) < 0) out.n = -out.n;
          } else {
            out.ng = dot(ng, out.n) < 0 ? -ng : ng;
          }
          out.size = texelSize;
          out.tri = ti;
          out.quality = s ? 1 : 0;
          break;
        }
      }
  }
  return g;
}

// Fills invalid texels (C channels each) from valid neighbours, `passes` rings outwards.
void dilate(std::vector<float>& img, std::vector<uint8_t>& valid, int W, int H, int passes, int C = 3) {
  for (int pass = 0; pass < passes; ++pass) {
    std::vector<uint8_t> next = valid;
    for (int y = 0; y < H; ++y)
      for (int x = 0; x < W; ++x) {
        size_t i = size_t(y) * W + x;
        if (valid[i]) continue;
        float s[4] = {0, 0, 0, 0};
        int n = 0;
        for (int dy = -1; dy <= 1; ++dy)
          for (int dx = -1; dx <= 1; ++dx) {
            int nx = x + dx, ny = y + dy;
            if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
            size_t j = size_t(ny) * W + nx;
            if (!valid[j]) continue;
            for (int k = 0; k < C; ++k) s[k] += img[j * C + k];
            ++n;
          }
        if (!n) continue;
        for (int k = 0; k < C; ++k) img[i * C + k] = s[k] / n;
        next[i] = 1;
      }
    valid.swap(next);
  }
}

// Charts are separated by gutters, so each connected island of covered texels is one chart.
std::vector<uint32_t> labelCharts(const std::vector<Texel>& gbuf, int W, int H) {
  std::vector<uint32_t> label(gbuf.size(), 0);
  std::vector<size_t> stack;
  uint32_t count = 0;
  for (size_t start = 0; start < gbuf.size(); ++start) {
    if (gbuf[start].quality < 0 || label[start]) continue;
    label[start] = ++count;
    stack.push_back(start);
    while (!stack.empty()) {
      const size_t i = stack.back();
      stack.pop_back();
      const int x = int(i % W), y = int(i / W);
      for (int ny = std::max(0, y - 1); ny <= std::min(H - 1, y + 1); ++ny)
        for (int nx = std::max(0, x - 1); nx <= std::min(W - 1, x + 1); ++nx) {
          const size_t j = size_t(ny) * W + nx;
          if (gbuf[j].quality < 0 || label[j]) continue;
          label[j] = count;
          stack.push_back(j);
        }
    }
  }
  return label;
}

// Buried texels take light only from their own chart; a fully buried chart stays black. Plain dilation would
// flood them from whichever chart happens to lie next to them in the atlas and light up cracks between boards.
void fillBuried(std::vector<float>& rgb, std::vector<float>& dir, std::vector<uint8_t>& valid,
                const std::vector<Texel>& gbuf, int W, int H) {
  const std::vector<uint32_t> label = labelCharts(gbuf, W, H);
  std::vector<size_t> open, rest, filled;
  for (size_t i = 0; i < gbuf.size(); ++i)
    if (gbuf[i].quality >= 0 && !valid[i]) open.push_back(i);
  for (; !open.empty(); open.swap(rest)) {
    rest.clear();
    filled.clear();
    for (size_t i : open) {
      const int x = int(i % W), y = int(i / W);
      float c[3] = {0, 0, 0}, d[4] = {0, 0, 0, 0};
      int n = 0;
      for (int ny = std::max(0, y - 1); ny <= std::min(H - 1, y + 1); ++ny)
        for (int nx = std::max(0, x - 1); nx <= std::min(W - 1, x + 1); ++nx) {
          const size_t j = size_t(ny) * W + nx;
          if (!valid[j] || label[j] != label[i]) continue;
          for (int k = 0; k < 3; ++k) c[k] += rgb[j * 3 + k];
          for (int k = 0; k < 4; ++k) d[k] += dir[j * 4 + k];
          ++n;
        }
      if (!n) {
        rest.push_back(i);
        continue;
      }
      for (int k = 0; k < 3; ++k) rgb[i * 3 + k] = c[k] / n;
      for (int k = 0; k < 4; ++k) dir[i * 4 + k] = d[k] / n;
      filled.push_back(i);
    }
    for (size_t i : filled) valid[i] = 1;
    if (filled.empty()) break;
  }
  for (size_t i : open) valid[i] = 1;  // black, and closed to dilation
}

}  // namespace

void denoise(std::vector<float>& rgb, int W, int H) {
  oidn::DeviceRef dev = oidn::newDevice(oidn::DeviceType::CPU);
  dev.commit();
  size_t bytes = rgb.size() * sizeof(float);
  oidn::BufferRef in = dev.newBuffer(bytes), out = dev.newBuffer(bytes);
  std::memcpy(in.getData(), rgb.data(), bytes);
  oidn::FilterRef f = dev.newFilter("RTLightmap");
  f.setImage("color", in, oidn::Format::Float3, W, H);
  f.setImage("output", out, oidn::Format::Float3, W, H);
  f.commit();
  f.execute();
  const char* msg = nullptr;
  if (dev.getError(msg) != oidn::Error::None) {
    std::fprintf(stderr, "warning: OIDN failed (%s), keeping the noisy lightmap\n", msg ? msg : "?");
    return;
  }
  std::memcpy(rgb.data(), out.getData(), bytes);
}

namespace {

// Mean light of every chart, per channel. Charts are packed regardless of place: a ceiling board a few texels wide can
// touch the sunlit yard, hundreds of times brighter, and the filter then smears the neighbour across the gutter, each
// channel on its own (rainbow blotches indoors). Divided by its mean, every chart looks alike to the filter.
std::vector<float> chartMeans(const std::vector<float>& rgb, const std::vector<uint8_t>& valid,
                              const std::vector<uint32_t>& label) {
  uint32_t charts = 0;
  for (size_t i = 0; i < valid.size(); ++i)
    if (valid[i]) charts = std::max(charts, label[i] + 1);
  std::vector<double> sum(size_t(charts) * 4, 0.0);
  for (size_t i = 0; i < valid.size(); ++i) {
    if (!valid[i]) continue;
    for (int k = 0; k < 3; ++k) sum[label[i] * size_t(4) + k] += rgb[i * 3 + k];
    sum[label[i] * size_t(4) + 3] += 1;
  }
  std::vector<float> mean(size_t(charts) * 3, 1.0f);
  for (size_t c = 0; c < charts; ++c) {
    const double n = std::max(sum[c * 4 + 3], 1.0), top = std::max({sum[c * 4], sum[c * 4 + 1], sum[c * 4 + 2]}) / n;
    for (int k = 0; k < 3; ++k)
      if (top > 0) mean[c * 3 + k] = float(std::max(sum[c * 4 + k] / n, top * 1e-3));  // a channel may be all black
  }
  return mean;
}

double seconds(std::chrono::steady_clock::time_point t0) {
  return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
}

// One pass over the atlas. `final` also filters the directions; the first pass only needs the light.
BakeResult tracePass(const Tracer& tr, const std::vector<Texel>& gbuf, const BakeOptions& opt, int spp, bool final) {
  const Lighting& light = tr.light;
  const int W = tr.scene.lightmapWidth, H = tr.scene.lightmapHeight;
  std::vector<float> rgb(size_t(W) * H * 3, 0.0f);
  // Directional lightmap: dominant incoming direction scaled by directionality (|sum w d| / sum w,
  // weights = luminance of each sample's contribution), xyz in world space, plus the half-Lambert
  // term of the texel's own normal in w, so the shader can rescale E for a normal-mapped normal.
  std::vector<float> dir(size_t(W) * H * 4, 0.0f);
  std::vector<uint8_t> valid(size_t(W) * H, 0), state(size_t(W) * H, 0);
  std::atomic<int> nextRow{0}, doneRows{0};
  std::atomic<size_t> leaky{0}, flipped{0};
  auto t0 = std::chrono::steady_clock::now();
  auto worker = [&] {
    for (int y; (y = nextRow.fetch_add(1)) < H;) {
      for (int x = 0; x < W; ++x) {
        size_t i = size_t(y) * W + x;
        const Texel& t = gbuf[i];
        if (t.quality < 0) continue;
        Rng rng(i * 0x9E3779B97F4A7C15ULL, 7);
        V3 E, dirSum;
        float weightSum = 0;
        int backfaces = 0;
        // A texel straddling a wall can have its sample point inside the wall's solid; tracing from
        // there (or filling it from neighbours on both sides) leaks the other side's light. Look along
        // the surface for the back of a face within ~a texel and move the sample just past it, onto
        // the visible side (texel position adjustment, as lightmappers such as Bakery do).
        V3 samplePos = t.p;
        {
          V3 tu, tv;
          onb(t.n, tu, tv);
          const V3 dirs[8] = {tu, -tu, tv, -tv, normalize(tu + tv), normalize(tu - tv), normalize(tv - tu), -normalize(tu + tv)};
          float nearest = t.size * 1.5f;
          for (const V3& d : dirs) {
            Tracer::Hit h = tr.intersect(t.p + t.ng * tr.eps, d, nearest);
            if (!h.valid || !h.backface || tr.scene.mats[h.tri->mat].doubleSided) continue;
            nearest = length(h.p - t.p);
            samplePos = h.p + d * (tr.eps * 4);
          }
        }
        // Two-sided surfaces have no reliable front: decals on a floor and closed debris piles are
        // often authored facing into the floor or into their own volume. If the normal's side is
        // enclosed (short mean free path) and the other side is clearly more open, bake that side.
        V3 n = t.n, ng = t.ng;
        if (tr.scene.mats[tr.tris[t.tri].mat].doubleSided) {
          auto openness = [&](const V3& nn, const V3& nng) {
            float sum = 0;
            for (int s = 0; s < 24; ++s) {
              Tracer::Hit h = tr.intersect(samplePos + nng * tr.eps, cosineSample(nn, rng), 2.0f);
              sum += h.valid ? length(h.p - samplePos) : 2.0f;
            }
            return sum / 24;
          };
          float front = openness(n, ng);
          if (front < 0.3f && openness(-n, -ng) > front * 2) {
            n = -n;
            ng = -ng;
            ++flipped;
          }
        }
        V3 o = samplePos + ng * tr.eps;
        auto lum = [](const V3& c) { return c.x * 0.2126f + c.y * 0.7152f + c.z * 0.0722f; };
        const float shift[4] = {rng.uniform(), rng.uniform(), rng.uniform(), rng.uniform()};
        for (int s = 0; s < spp; ++s) {
          float w;
          rng.stratum(shift, s);
          V3 d = tr.sampleDir(o, n, ng, rng, w);
          rng.endStratum();
          bool back = false;
          V3 c = w > 0 ? tr.radiance(o, d, opt.bounces, rng, back) * (kPi * w) : V3();  // E = pi * mean(L * w)
          E += c;
          dirSum += d * lum(c);
          weightSum += lum(c);
          backfaces += back;
          if (opt.includeDirectSun) {
            V3 sun = tr.sunIrradiance(samplePos, n, ng, rng);
            E += sun;
            dirSum += light.sunDir * lum(sun);
            weightSum += lum(sun);
          }
          if (!light.lamps.empty()) {
            const V3 e = tr.lampIrradiance(samplePos, n, ng, rng, &dirSum);
            E += e;
            weightSum += lum(e);
          }
        }
        // A texel that mostly sees back faces is buried in geometry; fillBuried overwrites it.
        if (backfaces > spp / 4) {
          ++leaky;
          state[i] = 2;
          continue;
        }
        state[i] = 1;
        E *= 1.0f / float(spp);
        rgb[i * 3] = E.x;
        rgb[i * 3 + 1] = E.y;
        rgb[i * 3 + 2] = E.z;
        V3 dominant = weightSum > 0 ? dirSum / weightSum : V3();  // length = directionality
        dir[i * 4] = dominant.x;
        dir[i * 4 + 1] = dominant.y;
        dir[i * 4 + 2] = dominant.z;
        dir[i * 4 + 3] = dot(n, dominant) * 0.5f + 0.5f;  // half-Lambert for the baked normal
        valid[i] = 1;
      }
      int done = ++doneRows;
      if (done % std::max(1, H / 4) == 0) {
        std::printf("  trace %3d%%  %.0f s\n", done * 100 / H, seconds(t0));
        std::fflush(stdout);
      }
    }
  };
  int threads = opt.threads > 0 ? opt.threads : int(std::thread::hardware_concurrency());
  std::vector<std::thread> pool;
  for (int i = 0; i < threads; ++i) pool.emplace_back(worker);
  for (auto& th : pool) th.join();
  double traceS = seconds(t0);
  std::printf("  trace %.1f s on %d threads, %zu texels dropped as buried, %zu two-sided texels flipped\n", traceS,
              threads, size_t(leaky), size_t(flipped));

  fillBuried(rgb, dir, valid, gbuf, W, H);

  // Dilate before denoising so the filter does not pull black gutters into chart borders,
  // then reset the gutters and dilate again from the denoised texels.
  if (opt.denoise) {
    t0 = std::chrono::steady_clock::now();
    const std::vector<uint32_t> label = labelCharts(gbuf, W, H);
    const std::vector<float> mean = chartMeans(rgb, valid, label);
    for (size_t i = 0; i < valid.size(); ++i)
      for (int k = 0; valid[i] && k < 3; ++k) rgb[i * 3 + k] /= mean[label[i] * size_t(3) + k];
    std::vector<uint8_t> v = valid;
    dilate(rgb, v, W, H, 4);
    denoise(rgb, W, H);
    for (size_t i = 0; i < valid.size(); ++i)
      for (int k = 0; valid[i] && k < 3; ++k) rgb[i * 3 + k] *= mean[label[i] * size_t(3) + k];
    // The dominant direction is as noisy as the light and shows as grain on smooth paint: filter it too.
    std::vector<uint8_t> dv = valid;
    dilate(dir, dv, W, H, 4, 4);
    std::vector<float> part(rgb.size());
    for (int pass = 0; final && pass < 2; ++pass) {
      for (size_t i = 0; i < valid.size(); ++i)
        for (int k = 0; k < 3; ++k) part[i * 3 + k] = pass ? dir[i * 4 + 3] : dir[i * 4 + k] * 0.5f + 0.5f;
      denoise(part, W, H);
      for (size_t i = 0; i < valid.size(); ++i)
        for (int k = 0; k < (pass ? 1 : 3); ++k)
          dir[i * 4 + (pass ? 3 : k)] = pass ? part[i * 3] : part[i * 3 + k] * 2 - 1;
    }
    for (size_t i = 0; i < valid.size(); ++i)
      if (!valid[i]) dir[i * 4] = dir[i * 4 + 1] = dir[i * 4 + 2] = dir[i * 4 + 3] = 0;
    std::printf("  denoise %.1f s\n", seconds(t0));
  }
  for (size_t i = 0; i < valid.size(); ++i)
    if (!valid[i]) rgb[i * 3] = rgb[i * 3 + 1] = rgb[i * 3 + 2] = 0;
  std::vector<uint8_t> dirValid = valid;
  dilate(rgb, valid, W, H, 8);
  dilate(dir, dirValid, W, H, 8, 4);
  return {std::move(rgb), std::move(state), std::move(dir)};
}

}  // namespace

BakeResult bakeLightmap(const Scene& scene, Lighting& light, const BakeOptions& opt) {
  const int W = scene.lightmapWidth, H = scene.lightmapHeight;
  auto t0 = std::chrono::steady_clock::now();
  Tracer tr(scene, light);
  std::printf("  BVH %.1f s\n", seconds(t0));

  t0 = std::chrono::steady_clock::now();
  std::vector<Texel> gbuf = rasterize(tr, W, H);
  size_t covered = std::count_if(gbuf.begin(), gbuf.end(), [](const Texel& t) { return t.quality >= 0; });
  std::printf("  raster %.1f s, %zu texels (%.0f%% of the atlas)\n", seconds(t0), covered, 100.0 * covered / gbuf.size());

  light.gather = tracePass(tr, gbuf, opt, std::max(16, opt.spp / 4), false).rgb;
  light.gatherHasSun = opt.includeDirectSun;
  return tracePass(tr, gbuf, opt, opt.spp, true);
}

// Path noise on neighbouring vertices reads as stains on cloth and enamel. Diffuse along triangle edges,
// welding vertices split by UV seams; the normal weight keeps folds and corners.
static void smoothVertices(Primitive& p, int iterations) {
  std::map<std::array<int, 3>, uint32_t> weld;
  std::vector<uint32_t> id(p.pos.size());
  std::vector<V3> nrm, irr;
  std::vector<float> count;
  for (size_t i = 0; i < p.pos.size(); ++i) {
    const V3 q = p.pos[i] * 5000.0f;
    const auto [it, fresh] = weld.try_emplace({int(std::lround(q.x)), int(std::lround(q.y)), int(std::lround(q.z))}, uint32_t(nrm.size()));
    if (fresh) { nrm.emplace_back(); irr.emplace_back(); count.push_back(0); }
    id[i] = it->second;
    nrm[id[i]] += p.nrm[i];
    irr[id[i]] += p.irr[i];
    count[id[i]] += 1;
  }
  for (size_t i = 0; i < nrm.size(); ++i) { nrm[i] = normalize(nrm[i]); irr[i] = irr[i] / count[i]; }
  for (int k = 0; k < iterations; ++k) {
    std::vector<V3> sum = irr;
    std::vector<float> weight(irr.size(), 1.0f);
    for (size_t t = 0; t + 2 < p.idx.size(); t += 3)
      for (int e = 0; e < 3; ++e) {
        const uint32_t a = id[p.idx[t + e]], b = id[p.idx[t + (e + 1) % 3]];
        const float w = 0.5f * std::pow(std::max(dot(nrm[a], nrm[b]), 0.0f), 4.0f);
        sum[a] += irr[b] * w; sum[b] += irr[a] * w; weight[a] += w; weight[b] += w;
      }
    for (size_t i = 0; i < irr.size(); ++i) irr[i] = sum[i] / weight[i];
  }
  // Hard edges welded only by position keep their own value there.
  for (size_t i = 0; i < p.pos.size(); ++i)
    if (dot(nrm[id[i]], normalize(p.nrm[i])) > 0.8f) p.irr[i] = irr[id[i]];
}

void bakeVertices(Scene& scene, const Lighting& light, const BakeOptions& opt) {
  auto t0 = std::chrono::steady_clock::now();
  size_t total = 0;
  for (const auto& p : scene.prims) total += p.vertexLit ? p.pos.size() : 0;
  if (!total) return;
  Tracer tr(scene, light);
  const int threads = opt.threads > 0 ? opt.threads : int(std::thread::hardware_concurrency());
  for (auto& p : scene.prims) {
    if (!p.vertexLit) continue;
    const bool twoSided = scene.mats[p.material].doubleSided;
    p.irr.assign(p.pos.size(), V3());
    std::atomic<size_t> next{0};
    auto worker = [&] {
      for (size_t b; (b = next.fetch_add(256)) < p.pos.size();)
        for (size_t i = b; i < std::min(b + 256, p.pos.size()); ++i) {
          Rng rng(i * 0x9E3779B97F4A7C15ULL, 23);
          const V3 n0 = normalize(p.nrm[i]);
          V3 E;
          // Rooms are lit through small openings: more samples there than under the open sky.
          bool room = false;
          for (const Portal& q : light.portals) room |= Tracer::inside(q, p.pos[i]);
          const int spp = opt.vertexSpp * (room ? 6 : 1);
          const float shift[4] = {rng.uniform(), rng.uniform(), rng.uniform(), rng.uniform()};
          for (int s = 0; s < spp; ++s) {
            // Thin cards and leaves get the mean of both sides: one value has to serve both.
            const V3 n = twoSided && (s & 1) ? -n0 : n0;
            bool back = false;
            const V3 o = p.pos[i] + n * (tr.eps * 2);
            float w;
            rng.stratum(shift, s);
            const V3 d = tr.sampleDir(o, n, n, rng, w);
            rng.endStratum();
            if (w > 0) E += tr.radiance(o, d, opt.bounces, rng, back) * (kPi * w);
            if (!light.lamps.empty()) E += tr.lampIrradiance(p.pos[i], n, n, rng);
            if (opt.includeDirectSun) E += tr.sunIrradiance(p.pos[i], n, n, rng);
          }
          p.irr[i] = E / float(spp);
        }
    };
    std::vector<std::thread> pool;
    for (int i = 0; i < threads; ++i) pool.emplace_back(worker);
    for (auto& th : pool) th.join();
  }
  for (auto& p : scene.prims)
    if (p.vertexLit) smoothVertices(p, 8);
  std::printf("  %zu vertices lit in %.1f s\n", total, seconds(t0));
}

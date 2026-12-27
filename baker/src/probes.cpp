// Probes for what the lightmap cannot cover:
//  - an irradiance grid for moving objects: per probe an ambient cube, the irradiance for normals along
//    +X, -X, +Y, -Y, +Z, -Z (18 floats), evaluated as E(n) = sum n_i^2 E(sign(n_i) axis_i). Unlike L1
//    spherical harmonics it cannot ring negative under strongly one-sided light (a sunlit floor);
//  - an equirectangular radiance map (sky, bounced light, sun on surfaces, not the sun disc) for glossy
//    reflections.
#include <atomic>
#include <chrono>
#include <cstdio>
#include <thread>

#include "tracer.h"

using namespace tracer;

namespace {

V3 uniformSphere(Rng& rng) {
  float z = 1 - 2 * rng.uniform(), r = std::sqrt(std::fmax(0.0f, 1 - z * z)), phi = 2 * kPi * rng.uniform();
  return {r * std::cos(phi), z, r * std::sin(phi)};
}

template <class F>
void parallelFor(int count, int threads, F&& body) {
  std::atomic<int> next{0};
  std::vector<std::thread> pool;
  for (int t = 0; t < threads; ++t)
    pool.emplace_back([&] {
      for (int i; (i = next.fetch_add(1)) < count;) body(i);
    });
  for (auto& th : pool) th.join();
}

int threadCount(int requested) { return requested > 0 ? requested : int(std::thread::hardware_concurrency()); }

}  // namespace

ProbeGrid bakeProbeGrid(const Scene& scene, const Lighting& light, const BakeOptions& opt) {
  const float spacing = opt.probeSpacing;
  const int spp = opt.probeSpp, bounces = opt.bounces, threads = opt.threads;
  auto t0 = std::chrono::steady_clock::now();
  Tracer tr(scene, light);
  V3 lo(1e30f, 1e30f, 1e30f), hi(-1e30f, -1e30f, -1e30f);
  for (const auto& p : tr.pos) {
    lo = V3(std::fmin(lo.x, p.x), std::fmin(lo.y, p.y), std::fmin(lo.z, p.z));
    hi = V3(std::fmax(hi.x, p.x), std::fmax(hi.y, p.y), std::fmax(hi.z, p.z));
  }
  if (opt.probeBoxSet) {
    lo = opt.probeLo;
    hi = opt.probeHi;
  }
  ProbeGrid g;
  g.spacing = spacing;
  g.origin = lo;
  g.nx = int(std::ceil((hi.x - lo.x) / spacing)) + 1;
  g.ny = int(std::ceil((hi.y - lo.y) / spacing)) + 1;
  g.nz = int(std::ceil((hi.z - lo.z) / spacing)) + 1;
  const int count = g.nx * g.ny * g.nz;
  std::atomic<size_t> relocated{0};
  g.data.assign(size_t(count) * 18, 0.0f);
  std::vector<uint8_t> valid(count, 0);

  parallelFor(count, threadCount(threads), [&](int i) {
    int x = i % g.nx, y = (i / g.nx) % g.ny, z = i / (g.nx * g.ny);
    V3 p = lo + V3(float(x), float(y), float(z)) * spacing;
    Rng rng(uint64_t(i) * 0x9E3779B97F4A7C15ULL, 11);
    V3 E[6];  // +X -X +Y -Y +Z -Z
    // A probe inside a wall sees its back faces. Move it out through the nearest back face (within
    // half a grid step) and try again, so it gathers the light of the side it is closest to instead
    // of averaging neighbours from both sides of the wall.
    for (int attempt = 0; attempt < 2; ++attempt) {
      for (auto& e : E) e = V3();
      int backfaces = 0;
      for (int s = 0; s < spp; ++s) {
        V3 d = uniformSphere(rng);
        bool back = false;
        V3 L = tr.radiance(p, d, bounces, rng, back);
        backfaces += back;
        // Cosine-weighted accumulation per axis: E(axis) = integral of L max(0, d . axis).
        E[d.x > 0 ? 0 : 1] += L * std::fabs(d.x);
        E[d.y > 0 ? 2 : 3] += L * std::fabs(d.y);
        E[d.z > 0 ? 4 : 5] += L * std::fabs(d.z);
      }
      if (backfaces <= spp / 5) break;
      if (attempt == 1) return;  // still buried: filled from neighbours below
      const V3 axes[6] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};
      float nearest = spacing * 0.5f;
      V3 moved = p;
      for (const V3& d : axes) {
        Tracer::Hit h = tr.intersect(p, d, nearest);
        if (!h.valid || !h.backface) continue;
        nearest = length(h.p - p);
        moved = h.p + d * 0.05f;
      }
      if (moved.x == p.x && moved.y == p.y && moved.z == p.z) return;
      p = moved;
      ++relocated;
    }
    for (const Lamp& q : light.lamps) {  // direct part of the bulbs, per axis
      const V3 l = q.p - p;
      const float d2 = dot(l, l), d = std::sqrt(d2);
      if (d <= q.radius || tr.occluded(p, l / d, d - q.radius)) continue;
      const V3 e = q.intensity * (float(spp) / (4 * kPi) / std::fmax(d2, 0.02f));  // cancels `norm` below
      const V3 u = l / d;
      E[u.x > 0 ? 0 : 1] += e * std::fabs(u.x);
      E[u.y > 0 ? 2 : 3] += e * std::fabs(u.y);
      E[u.z > 0 ? 4 : 5] += e * std::fabs(u.z);
    }
    if (opt.includeDirectSun && !tr.occluded(p, light.sunDir, std::numeric_limits<float>::infinity())) {
      const V3 e = light.sunColor * (light.sunIrradiance * float(spp) / (4 * kPi));
      const V3 u = light.sunDir;
      E[u.x > 0 ? 0 : 1] += e * std::fabs(u.x);
      E[u.y > 0 ? 2 : 3] += e * std::fabs(u.y);
      E[u.z > 0 ? 4 : 5] += e * std::fabs(u.z);
    }
    float norm = 4 * kPi / float(spp);  // uniform sphere pdf = 1 / 4pi
    float* out = &g.data[size_t(i) * 18];
    for (int f = 0; f < 6; ++f) {
      out[f * 3] = E[f].x * norm; out[f * 3 + 1] = E[f].y * norm; out[f * 3 + 2] = E[f].z * norm;
    }
    valid[i] = 1;
  });

  // Probes buried in walls would read black; give them the average of valid neighbours.
  size_t filled = 0;
  for (int pass = 0; pass < 6; ++pass) {
    std::vector<uint8_t> next = valid;
    for (int i = 0; i < count; ++i) {
      if (valid[i]) continue;
      int x = i % g.nx, y = (i / g.nx) % g.ny, z = i / (g.nx * g.ny), n = 0;
      float sum[18] = {};
      for (int dz = -1; dz <= 1; ++dz)
        for (int dy = -1; dy <= 1; ++dy)
          for (int dx = -1; dx <= 1; ++dx) {
            int X = x + dx, Y = y + dy, Z = z + dz;
            if (X < 0 || Y < 0 || Z < 0 || X >= g.nx || Y >= g.ny || Z >= g.nz) continue;
            int j = X + g.nx * (Y + g.ny * Z);
            if (!valid[j]) continue;
            for (int k = 0; k < 18; ++k) sum[k] += g.data[size_t(j) * 18 + k];
            ++n;
          }
      if (!n) continue;
      for (int k = 0; k < 18; ++k) g.data[size_t(i) * 18 + k] = sum[k] / n;
      next[i] = 1;
      ++filled;
    }
    valid.swap(next);
  }
  std::printf("  probes %dx%dx%d every %.2f m, %d spp: %.1f s (%zu moved out of walls, %zu buried filled)\n", g.nx,
              g.ny, g.nz, spacing, spp, std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(),
              size_t(relocated), filled);
  return g;
}

std::vector<float> bakeEnvironment(const Scene& scene, const Lighting& light, const V3& pos, int w, int h, int spp,
                                   int bounces, int threads) {
  auto t0 = std::chrono::steady_clock::now();
  Tracer tr(scene, light);
  std::vector<float> rgb(size_t(w) * h * 3, 0.0f);
  // Row 0 is the top (+Y); longitude follows three.js equirectUv: u = atan(z, x) / 2pi + 0.5.
  parallelFor(h, threadCount(threads), [&](int y) {
    for (int x = 0; x < w; ++x) {
      Rng rng(uint64_t(y * w + x) * 0x9E3779B97F4A7C15ULL, 13);
      V3 sum;
      for (int s = 0; s < spp; ++s) {
        float u = (x + rng.uniform()) / w, v = 1 - (y + rng.uniform()) / h;
        float lat = (v - 0.5f) * kPi, lon = (u - 0.5f) * 2 * kPi;
        V3 d(std::cos(lon) * std::cos(lat), std::sin(lat), std::sin(lon) * std::cos(lat));
        bool back = false;
        sum += tr.radiance(pos, d, bounces, rng, back);
      }
      sum *= 1.0f / float(spp);
      float* out = &rgb[(size_t(y) * w + x) * 3];
      out[0] = sum.x; out[1] = sum.y; out[2] = sum.z;
    }
  });
  std::printf("  environment %dx%d at (%.2f, %.2f, %.2f), %d spp: %.1f s\n", w, h, pos.x, pos.y, pos.z, spp,
              std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count());
  return rgb;
}

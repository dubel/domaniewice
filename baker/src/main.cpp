// gi-baker: offline multi-bounce diffuse GI into a lightmap for a glTF scene.
// Usage: gi-baker <scene.gltf> <outDir> [options]   (see printUsage)
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>

#include "common.h"
#include "stb_image_write.h"

namespace fs = std::filesystem;

static void printUsage() {
  std::printf(
      "usage: gi-baker <scene.gltf> <outDir> [options]\n"
      "  --res N            max lightmap resolution (default 2048)\n"
      "  --spp N            paths per texel (default 256)\n"
      "  --bounces N        max diffuse bounces (default 5)\n"
      "  --sun-az DEG       sun azimuth, 0 = +Z, 90 = +X (default 30)\n"
      "  --sun-el DEG       sun elevation (default 58)\n"
      "  --sun E            sun irradiance, same unit as three.js DirectionalLight.intensity (default 6)\n"
      "  --sun-color R,G,B  (default 1,0.88,0.72)\n"
      "  --sky R,G,B        zenith radiance (default 0.22,0.34,0.62)\n"
      "  --horizon R,G,B    horizon radiance (default 0.55,0.55,0.52)\n"
      "  --direct           also bake direct sun into texels, vertices and probes (default: it stays real-time)\n"
      "  --no-denoise       skip Open Image Denoise\n"
      "  --probes METRES    irradiance probe spacing for moving objects (default 1, 0 = no probes/env)\n"
      "  --probe-spp N      paths per probe (default 256)\n"
      "  --only-probes      rewrite probes.bin of an existing bake, nothing else\n"
      "  --env-pos X,Y,Z    reflection map position (default: centre, 2 m above the floor)\n"
      "  --room NAME X,Y,Z  extra reflection map seen from inside a room, env-NAME.hdr (repeatable; positions in rooms.json)\n"
      "  --room-spp N       paths per pixel of those (default 1024)\n"
      "  --only-rooms       write the rooms' maps of an existing bake, nothing else\n"
      "  --env-spp N        paths per reflection map pixel (default 64)\n"
      "  --threads N        (default: all cores)\n"
      "  --drop NAMES       remove primitives with these materials (comma-separated names)\n"
      "  --no-bake NAMES    keep these materials in the output but give them no lightmap and keep them\n"
      "                     out of the light transport (backdrops, effect cards)\n"
      "  --probe-materials NAMES  tell the viewer to light these from the probes (foliage, cloth);\n"
      "                     default there: two-sided alpha-tested materials\n"
      "  --vertex-materials NAMES  trace these, but store irradiance per vertex (_IRR) instead of atlas texels\n"
      "  --vertex-spp N     paths per vertex (default 128)\n"
      "  --only PREFIXES    light just the vertex-lit primitives whose names start with one of PREFIXES, in the whole scene,\n"
      "                     and write them to PREFIXES.gltf (to swap an object in an existing bake)\n"
      "  --hide PREFIXES    leave out the primitives whose names start with one of these (doors, to light a cupboard inside)\n"
      "  --density M=F,...  lightmap texel density factor per material (default 1)\n"
      "  --probe-box X,Y,Z X,Y,Z  limit the probe grid to this box\n"
      "  --ground R,G,B     radiance from below the horizon (default 0.12,0.11,0.10)\n"
      "  --lamp P I         two X,Y,Z / R,G,B triples: bulb position and intensity, E = I cos / d^2 (repeatable)\n"
      "  --portal O U V LO HI  five X,Y,Z triples: opening O + a*U + b*V lighting the room box LO..HI (repeatable)\n"
      "  --translucent A,B  thin materials passing half of the diffuse light through\n"
      "  --keep-blend       trace BLEND materials as opaque (default: as alpha-tested at 0.5)\n"
      "  --scale S          multiply positions (e.g. 0.01 for a scene modelled in centimetres)\n");
}

static std::vector<std::string> splitNames(const char* s) {
  std::vector<std::string> out;
  std::string cur;
  for (const char* c = s;; ++c) {
    if (*c == ',' || !*c) {
      if (!cur.empty()) out.push_back(cur);
      cur.clear();
      if (!*c) break;
    } else {
      cur += *c;
    }
  }
  return out;
}

static bool parseV3(const char* s, V3& out) {
  return std::sscanf(s, "%f,%f,%f", &out.x, &out.y, &out.z) == 3;
}

static float toneMapByte(float v) {  // preview only: Reinhard + sRGB-ish gamma
  v = v / (1 + v);
  return std::fmin(255.0f, std::pow(std::fmax(v, 0.0f), 1 / 2.2f) * 255.0f + 0.5f);
}

int main(int argc, char** argv) {
  if (argc < 3) {
    printUsage();
    return 1;
  }
  std::string input = argv[1], outDir = argv[2];
  BakeOptions opt;
  Lighting light;
  float sunAz = 30, sunEl = 58;
  std::vector<std::string> dropNames, noBakeNames, probeNames, vertexNames, translucentNames, densitySpecs, hiddenNames;
  std::string only;
  bool keepBlend = false;
  float scale = 1;
  for (int i = 3; i < argc; ++i) {
    std::string a = argv[i];
    auto next = [&]() -> const char* {
      if (i + 1 >= argc) {
        std::fprintf(stderr, "missing value for %s\n", a.c_str());
        std::exit(1);
      }
      return argv[++i];
    };
    bool ok = true;
    if (a == "--res") opt.resolution = std::atoi(next());
    else if (a == "--spp") opt.spp = std::atoi(next());
    else if (a == "--bounces") opt.bounces = std::atoi(next());
    else if (a == "--sun-az") sunAz = std::atof(next());
    else if (a == "--sun-el") sunEl = std::atof(next());
    else if (a == "--sun") light.sunIrradiance = std::atof(next());
    else if (a == "--sun-color") ok = parseV3(next(), light.sunColor);
    else if (a == "--sky") ok = parseV3(next(), light.skyZenith);
    else if (a == "--horizon") ok = parseV3(next(), light.skyHorizon);
    else if (a == "--ground") ok = parseV3(next(), light.ground);
    else if (a == "--lamp") {
      Lamp q;
      ok = parseV3(next(), q.p) && parseV3(next(), q.intensity);
      light.lamps.push_back(q);
    }
    else if (a == "--direct") opt.includeDirectSun = true;
    else if (a == "--no-denoise") opt.denoise = false;
    else if (a == "--probes") opt.probeSpacing = std::atof(next());
    else if (a == "--probe-spp") opt.probeSpp = std::atoi(next());
    else if (a == "--only-probes") opt.onlyProbes = true;
    else if (a == "--env-spp") opt.envSpp = std::atoi(next());
    else if (a == "--room") {
      BakeOptions::Room r;
      r.name = next();
      ok = parseV3(next(), r.pos);
      opt.rooms.push_back(r);
    }
    else if (a == "--room-spp") opt.roomSpp = std::atoi(next());
    else if (a == "--only-rooms") opt.onlyRooms = true;
    else if (a == "--env-pos") ok = opt.envPosSet = parseV3(next(), opt.envPos);
    else if (a == "--threads") opt.threads = std::atoi(next());
    else if (a == "--drop") dropNames = splitNames(next());
    else if (a == "--no-bake") noBakeNames = splitNames(next());
    else if (a == "--probe-materials") probeNames = splitNames(next());
    else if (a == "--vertex-materials") vertexNames = splitNames(next());
    else if (a == "--vertex-spp") opt.vertexSpp = std::atoi(next());
    else if (a == "--only") only = next();
    else if (a == "--hide") hiddenNames = splitNames(next());
    else if (a == "--density") densitySpecs = splitNames(next());
    else if (a == "--probe-box") {
      opt.probeBoxSet = true;
      ok = parseV3(next(), opt.probeLo) && parseV3(next(), opt.probeHi);
    }
    else if (a == "--translucent") translucentNames = splitNames(next());
    else if (a == "--portal") {
      Portal q;
      ok = parseV3(next(), q.o) && parseV3(next(), q.u) && parseV3(next(), q.v) && parseV3(next(), q.lo) && parseV3(next(), q.hi);
      light.portals.push_back(q);
    }
    else if (a == "--keep-blend") keepBlend = true;
    else if (a == "--scale") scale = std::atof(next());
    else {
      std::fprintf(stderr, "unknown option %s\n", a.c_str());
      printUsage();
      return 1;
    }
    if (!ok) {
      std::fprintf(stderr, "bad value for %s (expected R,G,B)\n", a.c_str());
      return 1;
    }
  }
  if (opt.resolution < 64 || opt.spp < 1 || opt.bounces < 1) {
    std::fprintf(stderr, "invalid --res/--spp/--bounces\n");
    return 1;
  }
  const float d2r = 3.14159265f / 180.0f;
  light.sunDir = normalize(V3(std::cos(sunEl * d2r) * std::sin(sunAz * d2r), std::sin(sunEl * d2r),
                              std::cos(sunEl * d2r) * std::cos(sunAz * d2r)));

  auto t0 = std::chrono::steady_clock::now();
  Scene scene;
  std::printf("load %s\n", input.c_str());
  if (!loadGltf(input, scene)) return 1;
  std::printf("  %zu primitives, %zu materials, %zu images\n", scene.prims.size(), scene.mats.size(),
              scene.imagePaths.size());
  auto named = [&](const std::vector<std::string>& list, int mat) {
    return std::find(list.begin(), list.end(), scene.mats[mat].name) != list.end();
  };
  auto startsWith = [](const std::string& name, const std::vector<std::string>& prefixes) {
    return std::any_of(prefixes.begin(), prefixes.end(), [&](const std::string& s) { return name.rfind(s, 0) == 0; });
  };
  size_t dropped = 0, notBaked = 0;
  for (size_t i = 0; i < scene.prims.size();) {
    if (named(dropNames, scene.prims[i].material) || startsWith(scene.prims[i].name, hiddenNames)) {
      scene.prims.erase(scene.prims.begin() + long(i));
      ++dropped;
      continue;
    }
    if (named(noBakeNames, scene.prims[i].material)) {
      scene.prims[i].baked = false;
      ++notBaked;
    }
    scene.prims[i].vertexLit = named(vertexNames, scene.prims[i].material);
    for (const auto& d : densitySpecs) {  // name=factor
      size_t eq = d.find('=');
      if (eq != std::string::npos && scene.mats[scene.prims[i].material].name == d.substr(0, eq))
        scene.prims[i].density = std::atof(d.c_str() + eq + 1);
    }
    ++i;
  }
  for (auto& m : scene.mats)
    if (std::find(translucentNames.begin(), translucentNames.end(), m.name) != translucentNames.end()) m.translucent = 0.5f;
  if (!keepBlend)
    for (auto& m : scene.mats)
      if (m.blend) {  // alpha-blended walls and foliage: cut out at 0.5 for light and shadows
        m.blend = false;
        m.masked = true;
        m.alphaCutoff = 0.5f;
      }
  V3 lo(1e30f, 1e30f, 1e30f), hi(-1e30f, -1e30f, -1e30f);
  for (auto& p : scene.prims)
    for (auto& v : p.pos) {
      v *= scale;
      if (!p.baked) continue;
      lo = V3(std::fmin(lo.x, v.x), std::fmin(lo.y, v.y), std::fmin(lo.z, v.z));
      hi = V3(std::fmax(hi.x, v.x), std::fmax(hi.y, v.y), std::fmax(hi.z, v.z));
    }
  std::printf("  baked bounds (%.2f, %.2f, %.2f) .. (%.2f, %.2f, %.2f) m\n", lo.x, lo.y, lo.z, hi.x, hi.y, hi.z);
  if (dropped || notBaked) std::printf("  %zu primitives dropped, %zu kept without a lightmap\n", dropped, notBaked);
  loadTracedImages(scene);

  const auto writeProbes = [&] {
    ProbeGrid grid = bakeProbeGrid(scene, light, opt);
    std::ofstream pf(fs::path(outDir) / "probes.bin", std::ios::binary);
    pf.write(reinterpret_cast<const char*>(grid.data.data()), std::streamsize(grid.data.size() * sizeof(float)));
    return grid;
  };
  // Rooms are lit through small windows, so their maps need many paths and a denoiser.
  const auto writeRooms = [&] {
    if (opt.rooms.empty()) return;
    std::ofstream rj(fs::path(outDir) / "rooms.json");
    rj << "{";
    for (size_t i = 0; i < opt.rooms.size(); ++i) {
      const auto& r = opt.rooms[i];
      std::vector<float> env = bakeEnvironment(scene, light, r.pos, 512, 256, opt.roomSpp, opt.bounces, opt.threads);
      if (opt.denoise) denoise(env, 512, 256);
      stbi_write_hdr((fs::path(outDir) / ("env-" + r.name + ".hdr")).string().c_str(), 512, 256, 3, env.data());
      rj << (i ? ", " : "") << "\"" << r.name << "\": [" << r.pos.x << ", " << r.pos.y << ", " << r.pos.z << "]";
    }
    rj << "}\n";
  };
  if (opt.onlyProbes || opt.onlyRooms) {
    if (opt.onlyProbes) writeProbes();
    if (opt.onlyRooms) writeRooms();
    return 0;
  }

  if (!only.empty()) {  // no first lightmap pass here, so the paths go all the way instead of ending in `gather`
    for (auto& p : scene.prims) p.vertexLit = p.vertexLit && startsWith(p.name, splitNames(only.c_str()));
    bakeVertices(scene, light, opt);
    scene.prims.erase(std::remove_if(scene.prims.begin(), scene.prims.end(), [](const Primitive& p) { return !p.vertexLit; }), scene.prims.end());
    return !scene.prims.empty() && writeGltf(scene, outDir, only) ? 0 : 1;
  }

  std::printf("unwrap\n");
  if (!unwrapLightmapUvs(scene, opt.resolution)) return 1;

  const int W = scene.lightmapWidth, H = scene.lightmapHeight;
  std::printf("bake %dx%d, %d spp, %d bounces, %s\n", W, H, opt.spp, opt.bounces,
              opt.includeDirectSun ? "sky + sun (direct and indirect)" : "sky + indirect sun");
  BakeResult baked = bakeLightmap(scene, light, opt);
  bakeVertices(scene, light, opt);
  const std::vector<float>& lightmap = baked.rgb;

  fs::create_directories(outDir);
  // Diagnostic: white = baked, red = dropped as buried (filled by dilation), black = not covered.
  std::vector<uint8_t> mask(size_t(W) * H * 3, 0);
  for (size_t i = 0; i < baked.state.size(); ++i) {
    if (baked.state[i] == 1) mask[i * 3] = mask[i * 3 + 1] = mask[i * 3 + 2] = 255;
    if (baked.state[i] == 2) mask[i * 3] = 255;
  }
  stbi_write_png((fs::path(outDir) / "lightmap-mask.png").string().c_str(), W, H, 3, mask.data(), W * 3);
  std::string hdrPath = (fs::path(outDir) / "lightmap.hdr").string();
  if (!stbi_write_hdr(hdrPath.c_str(), W, H, 3, lightmap.data())) {
    std::fprintf(stderr, "cannot write %s\n", hdrPath.c_str());
    return 1;
  }
  // Directional lightmap, 8 bit: xyz = dominant direction * directionality mapped to [0, 1], w = half-Lambert
  // of the baked normal (the shader divides by it).
  std::vector<uint8_t> dirPx(size_t(W) * H * 4);
  for (size_t i = 0; i < dirPx.size(); ++i) {
    float v = (i % 4 == 3) ? baked.dir[i] : baked.dir[i] * 0.5f + 0.5f;
    dirPx[i] = uint8_t(std::fmin(255.0f, std::fmax(0.0f, v * 255.0f + 0.5f)));
  }
  stbi_write_png((fs::path(outDir) / "lightmap-dir.png").string().c_str(), W, H, 4, dirPx.data(), W * 4);
  // RGBM in 8-bit PNG for the browser (a few MB instead of 16): (rgb * a)^2 * kRgbmRange = irradiance. The square
  // root keeps dark rooms smooth: with a linear code everything below range/255 = 0.06 fell into the first step of M,
  // with a handful of levels left per channel, which showed as coloured blotches once the exposure rose.
  const float kRgbmRange = 16.0f;
  std::vector<uint8_t> rgbm(size_t(W) * H * 4);
  for (size_t i = 0; i < size_t(W) * H; ++i) {
    float c[3];
    for (int k = 0; k < 3; ++k) c[k] = std::sqrt(std::fmax(0.0f, lightmap[i * 3 + k]) / kRgbmRange);
    float m = std::fmin(1.0f, std::fmax(std::fmax(c[0], std::fmax(c[1], c[2])), 1.0f / 255.0f));
    m = std::ceil(m * 255.0f) / 255.0f;
    for (int k = 0; k < 3; ++k)
      rgbm[i * 4 + k] = uint8_t(std::fmin(255.0f, std::fmax(0.0f, c[k] / m * 255.0f + 0.5f)));
    rgbm[i * 4 + 3] = uint8_t(m * 255.0f + 0.5f);
  }
  stbi_write_png((fs::path(outDir) / "lightmap-rgbm.png").string().c_str(), W, H, 4, rgbm.data(), W * 4);
  std::vector<uint8_t> preview(size_t(W) * H * 3);
  for (size_t i = 0; i < preview.size(); ++i) preview[i] = uint8_t(toneMapByte(lightmap[i]));
  stbi_write_png((fs::path(outDir) / "lightmap-preview.png").string().c_str(), W, H, 3, preview.data(), W * 3);

  // Probes for moving objects and a reflection map (both optional).
  std::string probeJson;
  if (opt.probeSpacing > 0) {
    std::printf("probes\n");
    ProbeGrid grid = writeProbes();
    V3 lo(1e30f, 1e30f, 1e30f), hi(-1e30f, -1e30f, -1e30f);
    for (const auto& p : scene.prims)
      for (const auto& v : (p.baked ? p.pos : std::vector<V3>{})) {
        lo = V3(std::fmin(lo.x, v.x), std::fmin(lo.y, v.y), std::fmin(lo.z, v.z));
        hi = V3(std::fmax(hi.x, v.x), std::fmax(hi.y, v.y), std::fmax(hi.z, v.z));
      }
    V3 envPos = opt.envPosSet ? opt.envPos : V3((lo.x + hi.x) / 2, lo.y + 2.0f, (lo.z + hi.z) / 2);
    const int envW = 512, envH = 256;
    std::vector<float> env = bakeEnvironment(scene, light, envPos, envW, envH, opt.envSpp, opt.bounces, opt.threads);
    stbi_write_hdr((fs::path(outDir) / "env.hdr").string().c_str(), envW, envH, 3, env.data());
    char pj[512];
    std::snprintf(pj, sizeof pj,
                  ",\n  \"probes\": {\"file\": \"probes.bin\", \"layout\": \"ambient-cube\", \"dims\": [%d, %d, %d], \"origin\": [%g, %g, %g], "
                  "\"spacing\": %g},\n  \"environment\": {\"file\": \"env.hdr\", \"position\": [%g, %g, %g]}",
                  grid.nx, grid.ny, grid.nz, grid.origin.x, grid.origin.y, grid.origin.z, grid.spacing, envPos.x,
                  envPos.y, envPos.z);
    probeJson = pj;
  }
  writeRooms();

  if (!writeGltf(scene, outDir, "scene")) {
    std::fprintf(stderr, "cannot write glTF to %s\n", outDir.c_str());
    return 1;
  }

  std::string probeMaterials;
  for (const auto& n : probeNames) probeMaterials += (probeMaterials.empty() ? "\"" : ", \"") + n + "\"";
  probeJson += ",\n  \"lightmapRGBM\": {\"file\": \"lightmap-rgbm.png\", \"range\": 16, \"power\": 2}";
  probeJson += ",\n  \"vertexLit\": true";
  if (!probeNames.empty()) probeJson += ",\n  \"probeMaterials\": [" + probeMaterials + "]";
  double total = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
  std::ofstream meta(fs::path(outDir) / "bake.json");
  char buf[2048];
  std::snprintf(buf, sizeof buf,
                "{\n  \"source\": \"%s\",\n  \"width\": %d,\n  \"height\": %d,\n  \"spp\": %d,\n  \"bounces\": %d,\n"
                "  \"directSunBaked\": %s,\n  \"sunDirection\": [%g, %g, %g],\n  \"sunColor\": [%g, %g, %g],\n"
                "  \"sunIrradiance\": %g,\n  \"skyZenith\": [%g, %g, %g],\n  \"skyHorizon\": [%g, %g, %g],\n"
                "  \"seconds\": %.1f%s\n}\n",
                fs::path(input).filename().string().c_str(), W, H, opt.spp, opt.bounces,
                opt.includeDirectSun ? "true" : "false", light.sunDir.x, light.sunDir.y, light.sunDir.z,
                light.sunColor.x, light.sunColor.y, light.sunColor.z, light.sunIrradiance, light.skyZenith.x,
                light.skyZenith.y, light.skyZenith.z, light.skyHorizon.x, light.skyHorizon.y, light.skyHorizon.z,
                total, probeJson.c_str());
  meta << buf;
  std::printf("done in %.1f s -> %s (scene.gltf, lightmap.hdr, bake.json)\n", total, outDir.c_str());
  return 0;
}

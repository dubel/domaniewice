// Shared math and scene types for the lightmap baker.
#pragma once
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>

struct V2 {
  float x = 0, y = 0;
};

struct V3 {
  float x = 0, y = 0, z = 0;
  V3() = default;
  V3(float a, float b, float c) : x(a), y(b), z(c) {}
  V3 operator+(const V3& o) const { return {x + o.x, y + o.y, z + o.z}; }
  V3 operator-(const V3& o) const { return {x - o.x, y - o.y, z - o.z}; }
  V3 operator*(const V3& o) const { return {x * o.x, y * o.y, z * o.z}; }
  V3 operator*(float s) const { return {x * s, y * s, z * s}; }
  V3 operator/(float s) const { return {x / s, y / s, z / s}; }
  V3 operator-() const { return {-x, -y, -z}; }
  V3& operator+=(const V3& o) { x += o.x; y += o.y; z += o.z; return *this; }
  V3& operator*=(const V3& o) { x *= o.x; y *= o.y; z *= o.z; return *this; }
  V3& operator*=(float s) { x *= s; y *= s; z *= s; return *this; }
};

inline float dot(const V3& a, const V3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline V3 cross(const V3& a, const V3& b) {
  return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline float length(const V3& a) { return std::sqrt(dot(a, a)); }
inline V3 normalize(const V3& a) {
  float l = length(a);
  return l > 0 ? a / l : V3(0, 1, 0);
}
inline float maxComp(const V3& a) { return std::fmax(a.x, std::fmax(a.y, a.z)); }

// RGBA8 image decoded from a glTF image (only the ones the tracer needs).
struct Image {
  int w = 0, h = 0;
  std::vector<uint8_t> rgba;
};

// The subset of glTF PBR material state the baker traces with and writes back out.
// Texture fields hold glTF image indices (one texture per image on output).
struct Material {
  std::string name;
  V3 baseColor{1, 1, 1};
  float baseAlpha = 1;
  float metallic = 1, roughness = 1;
  V3 emissive{0, 0, 0};
  int baseImg = -1, mrImg = -1, normalImg = -1, emissiveImg = -1, occlusionImg = -1;
  float normalScale = 1;
  float alphaCutoff = 0.5f;
  bool masked = false, blend = false, doubleSided = false;
  float translucent = 0;    // share of diffuse light leaving through the far side (curtains, thin cloth)
};

// One glTF triangle primitive, already in world space. uv1 is filled by the unwrap.
struct Primitive {
  std::string name;  // source node, written to the primitive's extras (the viewer moves doors and windows by it)
  int material = -1;
  bool baked = true;  // false: written out without a lightmap channel and ignored by the tracer
  bool vertexLit = false;   // traced, but lit per vertex (attribute _IRR) instead of through the atlas
  float density = 1.0f;     // lightmap texel density relative to the rest of the scene
  std::vector<V3> pos, nrm, irr;
  std::vector<V2> uv0, uv1;
  std::vector<uint32_t> idx;
};

struct Scene {
  std::vector<Primitive> prims;
  std::vector<Material> mats;
  std::vector<std::string> imagePaths;  // absolute paths of the source images
  std::vector<Image> images;            // decoded lazily, empty when unused
  int lightmapWidth = 0, lightmapHeight = 0;  // set by the unwrap
};

// A window or doorway through which a room gets its light. Points inside the room box [lo, hi] send half
// of their samples through its portals (combined with cosine sampling by the balance heuristic).
struct Portal {
  V3 o, u, v, lo, hi;  // rectangle o + a*u + b*v, a and b in 0..1
};

// Light bulb: a small sphere sampled directly. `intensity` is per channel, E = intensity * cos / d^2 (three.js PointLight).
struct Lamp {
  V3 p, intensity;
  float radius = 0.06f;  // shadow rays stop at this distance, so the bulb's own mesh does not block it
};

// Lighting setup shared by the tracer and the viewer (written to bake.json).
struct Lighting {
  V3 sunDir = normalize(V3(0.3f, 0.85f, 0.45f));  // towards the sun
  V3 sunColor{1.0f, 0.88f, 0.72f};
  float sunIrradiance = 6.0f;      // W/m^2-like units, same as three.js DirectionalLight.intensity
  float sunAngularRadius = 0.0047f; // radians (0.27 deg)
  V3 skyZenith{0.22f, 0.34f, 0.62f};  // radiance
  V3 skyHorizon{0.55f, 0.55f, 0.52f};
  V3 ground{0.12f, 0.11f, 0.10f};
  std::vector<Portal> portals;
  std::vector<Lamp> lamps;
  // Denoised irradiance of the first lightmap pass (W*H*3). Once set, paths end at the first atlas-lit surface and read
  // it there: a small sunlit patch no longer has to be found again by every path, which is what left coloured stains.
  std::vector<float> gather;
  bool gatherHasSun = false;  // the direct sun is already in `gather`
};

struct BakeOptions {
  int resolution = 2048;
  int spp = 256;
  int bounces = 5;
  bool includeDirectSun = false;  // false: sun direct stays real-time in the viewer
  bool denoise = true;
  int threads = 0;
  float probeSpacing = 1.0f;  // metres; 0 disables the probe grid and the environment map
  int probeSpp = 256;
  bool onlyProbes = false;    // rewrite probes.bin of an existing bake and stop
  int envSpp = 64;
  struct Room { std::string name; V3 pos; };
  std::vector<Room> rooms;    // extra reflection maps, one per room
  int roomSpp = 1024;
  bool onlyRooms = false;     // write the rooms' maps of an existing bake and stop
  bool envPosSet = false;
  int vertexSpp = 128;
  bool probeBoxSet = false;
  V3 probeLo, probeHi;
  V3 envPos;  // default: bounds centre, 2 m above the lowest point
};

// scene.cpp
bool loadGltf(const std::string& path, Scene& scene);
void loadTracedImages(Scene& scene);
bool writeGltf(const Scene& scene, const std::string& outDir, const std::string& name);

// unwrap.cpp
// bake.cpp: irradiance per vertex for primitives with vertexLit
void bakeVertices(Scene& scene, const struct Lighting& light, const struct BakeOptions& opt);

bool unwrapLightmapUvs(Scene& scene, int resolution);

// bake.cpp
struct BakeResult {
  std::vector<float> rgb;      // irradiance, W*H*3, dilated into the gutters
  std::vector<uint8_t> state;  // per texel: 0 not covered, 1 baked, 2 dropped as buried in geometry
  std::vector<float> dir;      // W*H*4: dominant direction * directionality (world), half-Lambert of the baked normal
};
// Leaves its first pass in light.gather, so the vertex and probe bakes that follow use it too.
BakeResult bakeLightmap(const Scene& scene, Lighting& light, const BakeOptions& opt);

// Open Image Denoise on a linear HDR image, in place.
void denoise(std::vector<float>& rgb, int W, int H);

// probes.cpp
struct ProbeGrid {
  int nx = 0, ny = 0, nz = 0;
  V3 origin;
  float spacing = 1;
  // Per probe (x fastest, then y, then z): ambient cube, irradiance RGB for normals along
  // +X, -X, +Y, -Y, +Z, -Z (18 floats).
  std::vector<float> data;
};
ProbeGrid bakeProbeGrid(const Scene& scene, const Lighting& light, const BakeOptions& opt);
// Radiance seen from `pos`, equirectangular w x h, row 0 = up, three.js longitude convention.
std::vector<float> bakeEnvironment(const Scene& scene, const Lighting& light, const V3& pos, int w, int h, int spp,
                                   int bounces, int threads);

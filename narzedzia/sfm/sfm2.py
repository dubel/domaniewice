"""SfM z zadanymi intrinsics: grupa szerokokątna (stałe f=2138, k=0,004), reszta z własną ogniskową na klatkę.
Użycie: sfm2.py nazwa "szer: seg@od-do/krok ..." "zoom: seg@od-do/krok ..." → build/sfm/nazwa/"""
import pathlib, shutil, sys, time
import zlib  # noqa: przed pycolmap
import pycolmap
from collections import Counter
ROOT = pathlib.Path(__file__).resolve().parents[2]; img = ROOT / 'build/sfm/obrazy'
name = sys.argv[1]; out = ROOT / 'build/sfm' / name; shutil.rmtree(out, ignore_errors=True); (out / 'm').mkdir(parents=True); db = out / 'db.db'
F, K = 2138.0, 0.004


def pick(spec):
    r = []
    for s in spec.split(':', 1)[1].split():
        seg, rest = s.split('@'); rng, step = rest.split('/'); a, b = map(float, rng.split('-'))
        r += [f'{seg}/{p.name}' for p in sorted((img / seg).glob('*.jpg')) if a <= float(p.stem[1:]) <= b][::int(step)]
    return r


t0 = time.time(); eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = 4000; eo.max_image_size = 1920; eo.sift.peak_threshold = 0.004
ro = pycolmap.ImageReaderOptions(); ro.camera_model = 'SIMPLE_RADIAL'; ro.camera_params = f'{F},960,540,{K}'
wide = pick(sys.argv[2]); zoom = pick(sys.argv[3]) if len(sys.argv) > 3 else []
print('szerokie', len(wide), 'zoom', len(zoom), flush=True)
pycolmap.extract_features(db, img, image_names=wide, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=ro, extraction_options=eo, device=pycolmap.Device.cpu)
if zoom: pycolmap.extract_features(db, img, image_names=zoom, camera_mode=pycolmap.CameraMode.PER_IMAGE, reader_options=ro, extraction_options=eo, device=pycolmap.Device.cpu)
print('cechy', round(time.time() - t0), flush=True)
pycolmap.match_exhaustive(db, device=pycolmap.Device.cpu); print('dopasowania', round(time.time() - t0), flush=True)
o = pycolmap.IncrementalPipelineOptions(); o.max_num_models = 5; o.min_model_size = 6; o.ba_global_frames_ratio = 1.3; o.ba_global_points_ratio = 1.3
o.mapper.init_min_tri_angle = 6; o.mapper.abs_pose_min_num_inliers = 20
if zoom: o.constant_cameras = {1}
else: o.ba_refine_focal_length = False; o.ba_refine_extra_params = False
for i, r in pycolmap.incremental_mapping(db, img, out / 'm', options=o).items():
    ims = [im.name for im in r.images.values() if im.has_pose]
    print('MODEL', i, len(ims), r.num_points3D(), round(r.compute_mean_reprojection_error(), 2), dict(Counter(n.split('/')[0] for n in ims)), flush=True)
print('razem', round(time.time() - t0), 's')

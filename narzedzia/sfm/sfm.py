"""SfM (pycolmap) dla wybranych fragmentów. Użycie: sfm.py <nazwa> <co_która_klatka> <f0> <fragment...> → build/sfm/<nazwa>/"""
import os, shutil, sys, pathlib, time
import pycolmap, numpy as np, cv2
ROOT = pathlib.Path(__file__).resolve().parents[2]
name, step, f0, segs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4:]
mode = pycolmap.CameraMode.PER_IMAGE if os.environ.get('PER_IMAGE') else pycolmap.CameraMode.PER_FOLDER
img = ROOT / 'build/sfm/obrazy'; out = ROOT / 'build/sfm' / name
shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
names = [f'{s}/{p.name}' for s in segs for p in sorted((img / s).glob('*.jpg'))[::step]]
print(len(names), 'obrazów'); t0 = time.time()
db = out / 'db.db'
ro = pycolmap.ImageReaderOptions(); ro.camera_model = 'SIMPLE_RADIAL'; ro.camera_params = f'{f0},960,540,0'
eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = 5000; eo.max_image_size = 1920; eo.sift.peak_threshold = float(os.environ.get('PEAK', 0.004))
pycolmap.extract_features(db, img, image_names=names, camera_mode=mode, reader_options=ro, extraction_options=eo, device=pycolmap.Device.cpu)
print('cechy', round(time.time() - t0)); 
if os.environ.get('SEQ'):
    po = pycolmap.SequentialPairingOptions(); po.overlap = int(os.environ['SEQ']); po.quadratic_overlap = True
    pycolmap.match_sequential(db, pairing_options=po, device=pycolmap.Device.cpu)
else:
    pycolmap.match_exhaustive(db, device=pycolmap.Device.cpu)
print('dopasowania', round(time.time() - t0))
o = pycolmap.IncrementalPipelineOptions(); o.multiple_models = True; o.max_num_models = 8; o.min_model_size = 6
o.ba_refine_extra_params = True; o.mapper.init_min_tri_angle = 4; o.mapper.abs_pose_min_num_inliers = 20
(out / 'm').mkdir()
rec = pycolmap.incremental_mapping(db, img, out / 'm', options=o)
for i, r in rec.items():
    ims = sorted(im.name for im in r.images.values() if im.has_pose)
    print(i, r.num_reg_images(), 'obrazów', r.num_points3D(), 'pkt', round(r.compute_mean_reprojection_error(), 2), 'px')
    from collections import Counter
    print('  ', dict(Counter(n.split('/')[0] for n in ims)))
    if mode == pycolmap.CameraMode.PER_FOLDER:
        print('  ', {cid: [round(float(x), 3) for x in c.params] for cid, c in r.cameras.items()})
print('razem', round(time.time() - t0), 's')

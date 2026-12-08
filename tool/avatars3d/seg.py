"""Run MediaPipe face landmarks and the multiclass selfie segmenter on each
upscaled portrait; save landmarks (npy) and class confidences (npz)."""
import sys, json
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

up, models, out = sys.argv[1:4]
fl = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=f'{models}/face_landmarker.task'),
    num_faces=1, min_face_detection_confidence=0.2, min_face_presence_confidence=0.2))
sg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=mpt.BaseOptions(model_asset_path=f'{models}/selfie_multiclass_256x256.tflite'),
    output_confidence_masks=True, output_category_mask=False))
missing = []
for n in range(1, 51):
    img = mp.Image.create_from_file(f'{up}/p{n:02d}.png')
    r = fl.detect(img)
    if r.face_landmarks:
        pts = np.array([[p.x, p.y] for p in r.face_landmarks[0]], np.float32)
        np.save(f'{out}/lm{n:02d}.npy', pts)
    else:
        missing.append(n)
    s = sg.segment(img)
    conf = np.stack([m.numpy_view().copy() for m in s.confidence_masks], 0)
    np.savez_compressed(f'{out}/seg{n:02d}.npz', conf=conf.astype(np.float16))
print('no face:', missing)

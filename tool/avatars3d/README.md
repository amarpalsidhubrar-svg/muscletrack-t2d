# 3D portrait avatars

`assets/avatars3d/` holds the 50 3D cartoon portraits (1-25 men, 26-50
women) and a mask for each. The app recolours skin, hair and eyes from the
masks (`lib/avatar_portraits.dart`), keeping the picture's shading.

How the assets were made from the 10 x 5 portrait sheet:

1. `crop_raw.py SHEET raw/ up/ EDSR_x4.pb`: crop each portrait square above
   its number label and upscale it to 384 px with EDSR x4 (OpenCV 4.x
   `dnn_superres`; model from github.com/Saafke/EDSR_Tensorflow).
2. `seg.py up/ models/ seg/`: MediaPipe face landmarks (`face_landmarker.task`)
   and the multiclass selfie segmenter (`selfie_multiclass_256x256.tflite`).
3. `build_masks.py up/ seg/ masks/ .`: skin, hair (with brows, beards and
   stubble as partial coverage) and iris masks, and each portrait's original
   colours in `masks/meta.json` (copied into `lib/avatar_portraits.dart`).
4. `export.py up/ masks/ assets/avatars3d/`.

`colour.py` has the same Lab recolouring as the app, for previews.

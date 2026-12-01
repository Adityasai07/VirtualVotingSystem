"""Build-time native ABI smoke test; no sample voter data is created."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import cv2
import dlib
import numpy as np
import face_recognition
from django.core.exceptions import ValidationError
from face_auth.services import encoding
assert np.__version__=='2.5.5', np.__version__
frame=np.zeros((256,256,3),dtype=np.uint8)
ok,jpeg=cv2.imencode('.jpg',frame)
assert ok
try:
    encoding(jpeg.tobytes())
except ValidationError as exc:
    assert 'No face detected' in str(exc), exc
else:
    raise AssertionError('Synthetic blank image unexpectedly detected as a face.')
rgb_frame=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
rgb_frame=np.ascontiguousarray(rgb_frame,dtype=np.uint8)
# A supplied box exercises native landmarks and descriptors without identity data.
vectors=face_recognition.face_encodings(rgb_frame,known_face_locations=[(32,224,224,32)])
assert len(vectors)==1 and vectors[0].shape==(128,)
print('Native face runtime passed:',np.__version__,cv2.__version__,dlib.__version__)

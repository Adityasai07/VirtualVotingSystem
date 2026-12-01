"""Face vectors exist only in request memory; reference images stay on disk."""
import base64, binascii, io, warnings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError
MAX_BYTES=5*1024*1024
TOLERANCE=0.4  # app.py recognize_face(..., tolerance=0.4)
def read_capture(data_url='', upload=None):
    if upload:
        if upload.size>MAX_BYTES: raise ValidationError('Photo must be under 5 MB.')
        raw=upload.read(MAX_BYTES+1)
    else:
        if not data_url or len(data_url)>MAX_BYTES*4//3+100: raise ValidationError('Capture and confirm a photo first (maximum 5 MB).')
        try:
            header,encoded=data_url.split(',',1)
            if header not in ('data:image/jpeg;base64','data:image/png;base64'): raise ValueError()
            raw=base64.b64decode(encoded,validate=True)
        except (ValueError,binascii.Error): raise ValidationError('Invalid image capture.')
    if len(raw)>MAX_BYTES: raise ValidationError('Photo must be under 5 MB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as im:
                if im.width*im.height>12_000_000 or min(im.size)<100: raise ValidationError('Use a photo between 100 pixels and 12 megapixels.')
                im=ImageOps.exif_transpose(im).convert('RGB')
                im.thumbnail((1280,1280))
                output=io.BytesIO();im.save(output,format='JPEG',quality=92)
                return output.getvalue()
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError,Image.DecompressionBombWarning): raise ValidationError('Unable to decode this image safely.')
def encoding(raw):
    import cv2
    import numpy as np
    import face_recognition
    frame=cv2.imdecode(np.frombuffer(raw,dtype=np.uint8),cv2.IMREAD_COLOR)
    if frame is None: raise ValidationError('Unable to decode photo.')
    rgb_frame=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
    rgb_frame=np.ascontiguousarray(rgb_frame,dtype=np.uint8)
    locations=face_recognition.face_locations(rgb_frame,model='hog')
    if len(locations)!=1: raise ValidationError('No face detected. Retake your photo.' if not locations else 'Multiple faces detected. Only one person may be in the frame.')
    rgb_frame=np.ascontiguousarray(rgb_frame,dtype=np.uint8)
    vectors=face_recognition.face_encodings(rgb_frame,known_face_locations=locations,num_jitters=1,model='small')
    if len(vectors)!=1: raise ValidationError('Face could not be encoded. Retake your photo.')
    return vectors[0]
def validate_reference(raw):
    encoding(raw)
    return ContentFile(raw,name='capture.jpg')
def matches(reference,raw):
    import face_recognition
    with reference.open('rb') as image: known=encoding(image.read())
    unknown=encoding(raw)
    return bool(face_recognition.compare_faces([known],unknown,tolerance=TOLERANCE)[0])

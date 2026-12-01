import sys,types,io
from unittest.mock import patch
from django.test import SimpleTestCase
from django.core.exceptions import ValidationError
from PIL import Image
import numpy as np
from .services import read_capture,encoding,matches
class FaceTests(SimpleTestCase):
    def test_capture_validation(self):
        for value in ['bad','data:image/jpeg;base64,!!!!','data:text/html;base64,AAAA']:
            with self.assertRaises(ValidationError):read_capture(value)
    def test_rgb_layout_and_single_face(self):
        cv=types.SimpleNamespace(IMREAD_COLOR=1,COLOR_BGR2RGB=1,imdecode=lambda *a:np.zeros((100,100,3),dtype=np.uint8),cvtColor=lambda im,*a:im[:,:,::-1])
        fr=types.SimpleNamespace()
        def locations(frame,**kw):
            self.assertTrue(frame.flags.c_contiguous);self.assertEqual(frame.dtype,np.uint8)
            return [(0,50,50,0)]
        def encodings(frame,**kw):
            self.assertTrue(frame.flags.c_contiguous);return [np.ones(128)]
        fr.face_locations=locations;fr.face_encodings=encodings
        with patch.dict(sys.modules,{'cv2':cv,'face_recognition':fr}):
            self.assertEqual(encoding(b'image').shape,(128,))
            fr.face_locations=lambda *a,**kw:[]
            with self.assertRaisesMessage(ValidationError,'No face'):encoding(b'image')
            fr.face_locations=lambda *a,**kw:[1,2]
            with self.assertRaisesMessage(ValidationError,'Multiple faces'):encoding(b'image')
    def test_preserved_tolerance(self):
        from unittest.mock import MagicMock
        reference=MagicMock();reference.open.return_value.__enter__.return_value.read.return_value=b'reference'
        fr=MagicMock();fr.compare_faces.return_value=[True]
        with patch.dict(sys.modules,{'face_recognition':fr}),patch('face_auth.services.encoding',return_value=np.ones(128)):
            self.assertTrue(matches(reference,b'capture'))
            self.assertEqual(fr.compare_faces.call_args.kwargs['tolerance'],0.4)

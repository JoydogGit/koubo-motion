"""Generate a lossless RGBA foreground from an upright constant-rate source."""
import subprocess
import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

def matte_window(source, start, end, output, segmenter, fps=24):
    camera = cv2.VideoCapture(str(source))
    try:
        if not camera.isOpened():
            raise ValueError('Cannot read video for portrait mask')
        w = int(camera.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
        camera.set(cv2.CAP_PROP_POS_FRAMES, round(start * fps))
        command = ['ffmpeg','-v','error','-n','-f','rawvideo','-pixel_format','rgba',
                   '-s',f'{w}x{h}','-r',str(fps),'-i','-','-c:v','png',str(output)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for _ in range(round((end-start)*fps)):
                ok, bgr = camera.read()
                if not ok:
                    raise ValueError('Unexpected end of video during portrait mask generation')
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                result = segmenter.segment(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb))
                mask = result.confidence_masks[0].numpy_view().squeeze()
                alpha = cv2.GaussianBlur(np.clip((mask-.18)/.64,0,1),(5,5),1.1)
                encoder.stdin.write(np.dstack((rgb,(alpha*255).astype(np.uint8))).tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('FFmpeg portrait encoding failed')
    finally:
        camera.release()

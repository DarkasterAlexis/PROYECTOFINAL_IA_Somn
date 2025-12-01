# detector_mediapipe.py
import cv2
import mediapipe as mp
import numpy as np
from config import LEFT_EYE_IDX, RIGHT_EYE_IDX
from ear_calculator import eye_aspect_ratio

mp_face_mesh = mp.solutions.face_mesh

# Inicializar FaceMesh con parámetros razonables
face_mesh = mp_face_mesh.FaceMesh(
    static_image_mode=False,
    max_num_faces=1,
    refine_landmarks=True,   # ofrece puntos de iris/párpados
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

def _landmark_list_to_xy(landmarks, img_w, img_h, indices):
    """Devuelve lista de (x,y) en pixeles para los indices dados"""
    pts = []
    for idx in indices:
        lm = landmarks[idx]
        x = int(lm.x * img_w)
        y = int(lm.y * img_h)
        pts.append((x, y))
    return pts

def procesar_frame(frame):
    """
    Entrada: frame BGR (OpenCV)
    Salida: dict con keys:
      - ear (float) o None
      - left_eye (list of 6 (x,y)) o None
      - right_eye (list of 6 (x,y)) o None
      - frame (BGR con overlays)
    """
    img_h, img_w = frame.shape[:2]
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb)

    if not results.multi_face_landmarks:
        return {"ear": None, "left_eye": None, "right_eye": None, "frame": frame}

    # tomamos la primer cara
    landmarks = results.multi_face_landmarks[0].landmark

    # obtener puntos en coordenadas de píxel
    right_eye_pts = _landmark_list_to_xy(landmarks, img_w, img_h, RIGHT_EYE_IDX)
    left_eye_pts  = _landmark_list_to_xy(landmarks, img_w, img_h, LEFT_EYE_IDX)

    # calcular EAR usando los 6 puntos
    leftEAR = eye_aspect_ratio(left_eye_pts)
    rightEAR = eye_aspect_ratio(right_eye_pts)
    ear = (leftEAR + rightEAR) / 2.0

    # dibujar contornos de ojo para visualización
    # convert to numpy arrays for drawing
    try:
        rnp = np.array(right_eye_pts, dtype=np.int32)
        lnp = np.array(left_eye_pts, dtype=np.int32)
        cv2.polylines(frame, [rnp], isClosed=True, color=(0,255,0), thickness=1)
        cv2.polylines(frame, [lnp], isClosed=True, color=(0,255,0), thickness=1)
        # opcional: dibujar puntos
        for (x,y) in right_eye_pts + left_eye_pts:
            cv2.circle(frame, (x,y), 1, (0,255,255), -1)
    except Exception:
        pass

    return {"ear": ear, "left_eye": left_eye_pts, "right_eye": right_eye_pts, "frame": frame}

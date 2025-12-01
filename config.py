# config.py
EAR_THRESHOLD = 0.25
CONSEC_FRAMES = 20
WEBCAM_INDEX = 0
LOG_FILE = "eventos_somnolencia.csv"
ALARMA_PATH = "alarma.wav"

# Landmarks usados para EAR (MediaPipe Face Mesh)
# Ojo derecho (imagen): [33, 160, 158, 133, 153, 144]
# Ojo izquierdo (imagen): [263, 387, 385, 362, 380, 373]
# Estas listas contienen 6 puntos (A,B,C,D,E,F) para calcular EAR = (|B-F| + |C-E|) / (2*|A-D|)
RIGHT_EYE_IDX = [33, 160, 158, 133, 153, 144]
LEFT_EYE_IDX  = [263, 387, 385, 362, 380, 373]

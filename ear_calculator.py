# ear_calculator.py
from math import dist

def eye_aspect_ratio(eye_points):
    """
    eye_points: lista/iterable de 6 puntos [(x,y), ...] en coordenadas imagen (pixels)
    Retorna EAR float.
    EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
    """
    if len(eye_points) != 6:
        return 0.0
    p1, p2, p3, p4, p5, p6 = eye_points
    # dist from math.dist (py3.8+)
    A = dist(p2, p6)
    B = dist(p3, p5)
    C = dist(p1, p4)
    if C == 0:
        return 0.0
    return (A + B) / (2.0 * C)

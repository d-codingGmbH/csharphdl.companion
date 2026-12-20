"""EX-180. CORDIC, three rotations without gain compensation."""
from math import atan, degrees

x, y, angle = 16, 0, 30
for shift, expected in enumerate(((16, 16), (24, 8), (22, 14))):
    direction = 1 if angle >= 0 else -1
    # Both updates use the coordinates before this rotation.
    x, y = x - direction * (y >> shift), y + direction * (x >> shift)
    angle -= direction * degrees(atan(2 ** -shift))
    if (x, y) != expected:
        raise ValueError((shift, x, y))
    print("EX-180", shift, x, y, f"residual {angle:.4f} degrees", "norm²", x*x + y*y)

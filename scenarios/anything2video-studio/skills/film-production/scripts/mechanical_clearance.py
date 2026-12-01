"""Check straight translation of fixed-size, axis-aligned parts against static solids."""
import math


def first_penetration(centers, half_size, solids):
    """Return (interval index, obstacle) for the first overlap; face contact is allowed.

    centers contains ordered 2D or 3D positions from the renderer, half_size is
    the part half-extent, and solids maps names to (lower, upper) corners in the
    same coordinates. Supply solid walls separately from slots and openings.
    """
    dim = len(half_size)
    if (dim not in (2, 3) or not centers or
            any(not math.isfinite(v) or v <= 0 for v in half_size)):
        raise ValueError("Expected positive finite half-extents and a nonempty path")
    for point in centers:
        if len(point) != dim or not all(map(math.isfinite, point)):
            raise ValueError("Invalid path coordinates")
    for name, (lo, hi) in solids.items():
        if (len(lo) != dim or len(hi) != dim or
                not all(math.isfinite(a) and math.isfinite(b) and a < b for a, b in zip(lo, hi))):
            raise ValueError("Invalid obstacle: " + name)
    for index, start in enumerate(centers[:-1] or centers):
        end = centers[min(index+1, len(centers)-1)]
        earliest = None
        for name, (lo, hi) in solids.items():
            enter, leave = 0., 1.
            for a, b, lower, upper, extent in zip(start, end, lo, hi, half_size):
                lower -= extent
                upper += extent
                if a == b:
                    if not lower < a < upper:
                        leave = enter
                        break
                else:
                    t0, t1 = sorted(((lower-a)/(b-a), (upper-a)/(b-a)))
                    enter, leave = max(enter, t0), min(leave, t1)
            if enter < leave and (earliest is None or enter < earliest[0]):
                earliest = enter, name
        if earliest is not None:
            return index, earliest[1]
    return None

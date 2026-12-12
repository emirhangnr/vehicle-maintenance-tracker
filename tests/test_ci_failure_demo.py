"""Deliberately failing test used to demonstrate that CI blocks the merge.

This file is never merged into main.
"""


def test_vehicle_km_deliberately_wrong(vehicle):
    # The fixture vehicle has 50 000 km; expecting 60 000 must fail.
    assert vehicle.current_km == 60000

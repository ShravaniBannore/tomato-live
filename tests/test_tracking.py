
import pytest

from app.tracking.service import calculate_distance


def test_same_location_distance():
    distance = calculate_distance(
        18.5204, 73.8567,
        18.5204, 73.8567
    )
    assert distance == pytest.approx(0, abs=0.001)


def test_distance_is_positive():
    distance = calculate_distance(
        18.5204, 73.8567,
        19.0760, 72.8777
    )
    assert distance > 0


def test_distance_is_symmetric():
    distance1 = calculate_distance(
        18.5204, 73.8567,
        19.0760, 72.8777
    )

    distance2 = calculate_distance(
        19.0760, 72.8777,
        18.5204, 73.8567
    )

    assert distance1 == pytest.approx(distance2)


def test_known_distance():
    distance = calculate_distance(
        18.5204, 73.8567,
        19.0760, 72.8777
    )

    assert distance == pytest.approx(120.15, abs=0.1)

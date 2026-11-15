"""Find the nearest listed sales locations using great-circle distance."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

_LOCATIONS_PATH = Path(__file__).resolve().parents[2] / "data_v4" / "operational" / "dealer_locations.json"
_EARTH_RADIUS_KM = 6371.0088


def haversine_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return the great-circle distance between two WGS84 coordinates."""
    values = (lat1, lng1, lat2, lng2)
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) for value in values):
        raise ValueError("Tọa độ phải là số hữu hạn.")
    if not -90 <= lat1 <= 90 or not -90 <= lat2 <= 90:
        raise ValueError("Vĩ độ phải nằm trong khoảng -90 đến 90.")
    if not -180 <= lng1 <= 180 or not -180 <= lng2 <= 180:
        raise ValueError("Kinh độ phải nằm trong khoảng -180 đến 180.")
    lat1_rad, lat2_rad = math.radians(lat1), math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lng = math.radians(lng2 - lng1)
    a = math.sin(delta_lat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2
    return 2 * _EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, a)))


def find_nearest_stores(
    *,
    latitude: float,
    longitude: float,
    radius_km: float = 50,
    limit: int = 5,
    locations: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return active listed showrooms that support sales, nearest first.

    Omit ``locations`` to load the bundled verified dealer snapshot. The result
    never claims the location is open now; it includes the published source and
    verification date for each returned listing.
    """
    # Validate the origin through the same coordinate validation used for destinations.
    haversine_distance_km(latitude, longitude, latitude, longitude)
    if isinstance(radius_km, bool) or not isinstance(radius_km, (int, float)) or not math.isfinite(radius_km) or not 0 <= radius_km <= 20000:
        raise ValueError("radius_km phải từ 0 đến 20.000.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit phải là số nguyên từ 1 đến 100.")

    if locations is None:
        with _LOCATIONS_PATH.open(encoding="utf-8") as stream:
            dataset = json.load(stream)
        locations = dataset.get("locations", [])
        dataset_source = dataset.get("source_url")
        verified_at = dataset.get("verified_at")
    else:
        dataset_source = None
        verified_at = None

    matches: list[dict[str, Any]] = []
    for location in locations:
        if location.get("active") is not True or location.get("sales_supported") is not True:
            continue
        lat, lng = location.get("latitude"), location.get("longitude")
        if lat is None or lng is None:
            continue
        distance = haversine_distance_km(latitude, longitude, lat, lng)
        if distance > radius_km:
            continue
        matches.append(
            {
                "location_id": location.get("location_id"),
                "dealer_id": location.get("dealer_id"),
                "name": location.get("name"),
                "address": location.get("address"),
                "province_city": location.get("province_city"),
                "latitude": lat,
                "longitude": lng,
                "phone": location.get("phone"),
                "opening_hours": location.get("opening_hours"),
                "live_open_status": location.get("live_open_status", "unknown"),
                "distance_km": round(distance, 2),
                "source_url": location.get("source_url") or dataset_source,
                "map_url": location.get("map_url"),
                "verified_at": location.get("verified_at") or verified_at,
                "is_estimate": True,
            }
        )

    matches.sort(key=lambda item: (item["distance_km"], item["name"] or ""))
    return {
        "origin": {"latitude": latitude, "longitude": longitude},
        "radius_km": float(radius_km),
        "dataset_verified_at": verified_at,
        "stores": matches[:limit],
        "count": min(len(matches), limit),
        "is_estimate": True,
        "warning": "Khoảng cách đường chim bay; giờ mở cửa là lịch công bố, chưa xác nhận trạng thái mở cửa trực tiếp.",
    }

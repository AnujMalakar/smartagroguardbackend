import openeo
from datetime import date, timedelta, datetime
from typing import List, Dict, Optional
import os
from dotenv import load_dotenv
from app.models.analysis import (
    AnalysisResult,
    VegetationIndices,
    SoilIndices,
    SoilMoisture,
)
import random

load_dotenv()


class SatelliteService:
    def __init__(self):
        self.connection = None

        # Ensure URL has https://
        raw_url = os.getenv("OPENEO_URL", "https://openeo.dataspace.copernicus.eu")
        if not raw_url.startswith("http"):
            raw_url = "https://" + raw_url
        self.openeo_url = raw_url

        self.client_id = os.getenv("COPERNICUS_CLIENT_ID")
        self.client_secret = os.getenv("COPERNICUS_CLIENT_SECRET")

        # Token expiry tracking
        self.token_expires_at: Optional[datetime] = None
        self.token_lifetime_seconds = 3600  # 1 hour

        # IMPORTANT: default mock = false
        self.use_mock_data = os.getenv("USE_MOCK_DATA", "False").lower() == "true"

        print(f"DEBUG USE_MOCK_DATA env: {os.getenv('USE_MOCK_DATA')}")
        print(f"DEBUG satellite_service.use_mock_data: {self.use_mock_data}")

        if self.use_mock_data:
            print("📊 Development mode: Using mock satellite data")
        elif not self.client_id or not self.client_secret:
            print("⚠️ WARNING: Copernicus credentials not configured in .env file!")
        else:
            print("✅ Copernicus credentials loaded successfully")

    async def connect(self, force_reconnect: bool = False):
        """Connect to Copernicus openEO API with token refresh"""

        # Check if token still valid (5-minute buffer)
        if self.connection is not None and not force_reconnect:
            if self.token_expires_at:
                time_until_expiry = (self.token_expires_at - datetime.utcnow()).total_seconds()
                if time_until_expiry > 300:
                    print(f"✅ Using existing connection (expires in {int(time_until_expiry/60)} minutes)")
                    return self.connection
                else:
                    print(f"⚠️ Token expiring soon ({int(time_until_expiry/60)} minutes), refreshing...")
                    force_reconnect = True

        if self.connection is None or force_reconnect:
            try:
                print(f"🌐 {'Re-' if force_reconnect else ''}Connecting to {self.openeo_url}...")

                # Reset connection
                self.connection = None

                # Create connection
                self.connection = openeo.connect(self.openeo_url)

                # Authenticate
                if self.client_id and self.client_secret:
                    print("🔐 Authenticating with client credentials...")
                    self.connection.authenticate_oidc_client_credentials(
                        client_id=self.client_id,
                        client_secret=self.client_secret,
                    )

                    self.token_expires_at = datetime.utcnow() + timedelta(
                        seconds=self.token_lifetime_seconds
                    )
                    print("✅ Successfully authenticated with Copernicus Data Space")
                    print(f"🔑 Token valid until: {self.token_expires_at.strftime('%Y-%m-%d %H:%M:%S')} UTC")
                else:
                    print("⚠️ No Copernicus credentials set, unauthenticated openEO connection")
                    self.token_expires_at = None

            except Exception as e:
                print(f"❌ Could not connect to openEO: {e}")
                print("📊 Will use mock data for this request")
                self.connection = None

        return self.connection

    async def calculate_indices(
        self,
        field: Dict,
        start_date: date,
        end_date: date,
        include_soil_moisture: bool = False,
    ) -> List[AnalysisResult]:
        """Calculate vegetation and soil indices for a field"""

        boundary = field["boundary"]
        field_name = field.get("name", "Unknown Field")
        field_id = field.get("id", "Unknown ID")

        print(f"\n{'=' * 60}")
        print(f"🌍 Processing field: {field_name} (ID: {field_id})")
        print(f"📅 Date range: {start_date} to {end_date}")
        print(f"📍 Boundary points: {len(boundary)}")
        print(f"💧 Include soil moisture: {include_soil_moisture}")
        print(f"{'=' * 60}\n")

        print(f"🔍 DEBUG USE_MOCK_DATA env: {os.getenv('USE_MOCK_DATA')}")
        print(f"🔍 DEBUG satellite_service.use_mock_data: {self.use_mock_data}")

        # Development mode: always mock
        if self.use_mock_data:
            print("📊 Using mock data (development mode enabled)")
            return self._get_mock_data(start_date, end_date, include_soil_moisture)

        bbox = self._get_bbox_from_boundary(boundary)

        try:
            # Connect / refresh token
            await self.connect()

            if self.connection is None:
                print("📊 Using mock data (no openEO connection)")
                return self._get_mock_data(start_date, end_date, include_soil_moisture)

            try:
                print("🛰️ Loading Sentinel-2 data from Copernicus...")

                datacube = self.connection.load_collection(
                    "SENTINEL2_L2A",
                    spatial_extent={
                        "west": bbox[0],
                        "south": bbox[1],
                        "east": bbox[2],
                        "north": bbox[3],
                    },
                    temporal_extent=[start_date.isoformat(), end_date.isoformat()],
                    bands=["B02", "B03", "B04", "B05", "B06", "B08", "B11", "B12", "SCL"],
                )

                # Cloud masking
                datacube = datacube.process("mask_scl_dilation", data=datacube, scl_band_name="SCL")

                # Bands
                b02 = datacube.band("B02")
                b03 = datacube.band("B03")
                b04 = datacube.band("B04")
                b05 = datacube.band("B05")
                b06 = datacube.band("B06")
                b08 = datacube.band("B08")
                b11 = datacube.band("B11")
                b12 = datacube.band("B12")

                # Indices
                ndvi = (b08 - b04) / (b08 + b04)
                evi = 2.5 * ((b08 - b04) / (b08 + 6.0 * b04 - 7.5 * b02 + 1.0))
                ndwi = (b03 - b08) / (b03 + b08)
                L = 0.5
                savi = ((1.0 + L) * (b08 - b04)) / (b08 + b04 + L)
                bsi = ((b11 + b04) - (b08 + b02)) / ((b11 + b04) + (b08 + b02))
                ndsi = (b04 - b08) / (b04 + b08)
                msi = b11 / b08
                bi = ((b04 * b04 + b08 * b08) / 2.0).apply(lambda x: x**0.5)
                ri = (b04 * b04) / (b02 * b03 * b03 * b03)

                # GeoJSON
                geojson = self._boundary_to_geojson(boundary)

                # Aggregate spatially (mean over polygon)
                ndvi_ts = ndvi.aggregate_spatial(geometries=geojson, reducer="mean")
                evi_ts = evi.aggregate_spatial(geometries=geojson, reducer="mean")
                ndwi_ts = ndwi.aggregate_spatial(geometries=geojson, reducer="mean")
                savi_ts = savi.aggregate_spatial(geometries=geojson, reducer="mean")
                bsi_ts = bsi.aggregate_spatial(geometries=geojson, reducer="mean")
                ndsi_ts = ndsi.aggregate_spatial(geometries=geojson, reducer="mean")
                msi_ts = msi.aggregate_spatial(geometries=geojson, reducer="mean")
                bi_ts = bi.aggregate_spatial(geometries=geojson, reducer="mean")
                ri_ts = ri.aggregate_spatial(geometries=geojson, reducer="mean")

                print("🛰️ Executing satellite data processing...")

                results_dict = {
                    "ndvi": ndvi_ts.execute(),
                    "evi": evi_ts.execute(),
                    "ndwi": ndwi_ts.execute(),
                    "savi": savi_ts.execute(),
                    "bsi": bsi_ts.execute(),
                    "ndsi": ndsi_ts.execute(),
                    "msi": msi_ts.execute(),
                    "bi": bi_ts.execute(),
                    "ri": ri_ts.execute(),
                }

                # Optional soil moisture
                soil_moisture_data = None
                if include_soil_moisture:
                    soil_moisture_data = await self._calculate_soil_moisture(
                        bbox, start_date, end_date, geojson
                    )

                # Debug: inspect structure (you can remove this later)
                print("RAW NDVI timeseries sample:", list(results_dict["ndvi"].items())[:2])

                results = self._process_timeseries(
                    results_dict, soil_moisture_data, start_date, end_date
                )
                print(f"✅ Successfully processed {len(results)} data points from Copernicus")
                return results

            except Exception as openeo_error:
                print(f"⚠️ OpenEO processing failed: {openeo_error}")
                print("📊 Falling back to mock data...")
                return self._get_mock_data(start_date, end_date, include_soil_moisture)

        except Exception as e:
            print(f"❌ Error in calculate_indices: {e}")
            print("📊 Returning mock data for testing...")
            return self._get_mock_data(start_date, end_date, include_soil_moisture)

    def _get_bbox_from_boundary(self, boundary: List[Dict]) -> List[float]:
        lats = [coord["latitude"] for coord in boundary]
        lngs = [coord["longitude"] for coord in boundary]

        bbox = [min(lngs), min(lats), max(lngs), max(lats)]
        print(
            f"📦 Bounding box calculated: West={bbox[0]:.6f}, South={bbox[1]:.6f}, East={bbox[2]:.6f}, North={bbox[3]:.6f}"
        )
        return bbox

    def _boundary_to_geojson(self, boundary: List[Dict]) -> Dict:
        coordinates = [[coord["longitude"], coord["latitude"]] for coord in boundary]
        if coordinates[0] != coordinates[-1]:
            coordinates.append(coordinates[0])

        geojson = {"type": "Polygon", "coordinates": [coordinates]}
        print(f"🗺️ GeoJSON polygon created with {len(coordinates)} points")
        return geojson

    async def _calculate_soil_moisture(
        self,
        bbox: List[float],
        start_date: date,
        end_date: date,
        geojson: Dict,
    ) -> Optional[Dict]:
        try:
            print("📡 Loading Sentinel-1 data for soil moisture...")

            s1_datacube = self.connection.load_collection(
                "SENTINEL1_GRD",
                spatial_extent={
                    "west": bbox[0],
                    "south": bbox[1],
                    "east": bbox[2],
                    "north": bbox[3],
                },
                temporal_extent=[start_date.isoformat(), end_date.isoformat()],
                bands=["VV", "VH"],
            )

            vv = s1_datacube.band("VV")
            vh = s1_datacube.band("VH")

            vv_ts = vv.aggregate_spatial(geometries=geojson, reducer="mean")
            vh_ts = vh.aggregate_spatial(geometries=geojson, reducer="mean")

            result = {"vv": vv_ts.execute(), "vh": vh_ts.execute()}

            print("✅ Sentinel-1 soil moisture data retrieved")
            return result

        except Exception as e:
            print(f"⚠️ Could not retrieve Sentinel-1 data: {e}")
            return None

    def _extract_scalar(self, value) -> float:
        """
        Extract a single float from various timeseries value formats from openEO.

        Possible shapes:
        - 0.65
        - {"mean": 0.65}
        - [{"mean": 0.65}]
        - [[0.65]]
        - [0.65]
        """
        if isinstance(value, (int, float)):
            return float(value)

        if isinstance(value, dict):
            if "mean" in value:
                return float(value["mean"])
            for v in value.values():
                if isinstance(v, (int, float)):
                    return float(v)
            return float(list(value.values())[0])

        if isinstance(value, list) and len(value) > 0:
            return self._extract_scalar(value[0])

        return float(value)

    def _process_timeseries(
        self,
        results_dict: Dict,
        soil_moisture_data: Optional[Dict],
        start_date: date,
        end_date: date,
    ) -> List[AnalysisResult]:
        """Convert Copernicus timeseries dicts into AnalysisResult list (no mock)."""
        print("⚙️ Processing timeseries data from Copernicus...")

        ndvi_series = results_dict.get("ndvi", {})
        dates = sorted(ndvi_series.keys())

        results: List[AnalysisResult] = []

        for d_str in dates:
            try:
                obs_date = datetime.fromisoformat(d_str).date()
            except Exception:
                obs_date = datetime.fromisoformat(d_str[:10]).date()

            ndvi_raw = results_dict["ndvi"].get(d_str, 0.0)
            evi_raw = results_dict["evi"].get(d_str, 0.0)
            ndwi_raw = results_dict["ndwi"].get(d_str, 0.0)
            savi_raw = results_dict["savi"].get(d_str, 0.0)

            bsi_raw = results_dict["bsi"].get(d_str, 0.0)
            ndsi_raw = results_dict["ndsi"].get(d_str, 0.0)
            msi_raw = results_dict["msi"].get(d_str, 0.0)
            bi_raw = results_dict["bi"].get(d_str, 0.0)
            ri_raw = results_dict["ri"].get(d_str, 0.0)

            vegetation = VegetationIndices(
                ndvi=round(self._extract_scalar(ndvi_raw), 3),
                evi=round(self._extract_scalar(evi_raw), 3),
                ndwi=round(self._extract_scalar(ndwi_raw), 3),
                savi=round(self._extract_scalar(savi_raw), 3),
            )

            soil = SoilIndices(
                bsi=round(self._extract_scalar(bsi_raw), 3),
                ndsi=round(self._extract_scalar(ndsi_raw), 3),
                msi=round(self._extract_scalar(msi_raw), 3),
                bi=round(self._extract_scalar(bi_raw), 3),
                ri=round(self._extract_scalar(ri_raw), 3),
            )

            soil_moisture_obj = None
            if soil_moisture_data:
                vv_raw = soil_moisture_data.get("vv", {}).get(d_str, 0.0)
                vh_raw = soil_moisture_data.get("vh", {}).get(d_str, 0.0)
                vv = self._extract_scalar(vv_raw)
                vh = self._extract_scalar(vh_raw)
                estimated = round(30 + (vv + 10) * 2, 1)
                soil_moisture_obj = SoilMoisture(
                    vv=round(vv, 2),
                    vh=round(vh, 2),
                    estimated_moisture=max(10, min(50, estimated)),
                )

            recommendation = self._get_recommendation(vegetation.ndvi)

            results.append(
                AnalysisResult(
                    date=obs_date,
                    vegetation_indices=vegetation,
                    soil_indices=soil,
                    soil_moisture=soil_moisture_obj,
                    cloud_coverage=None,  # ✅ Now valid since model allows Optional
                    recommendation=recommendation,
                )
            )

        print(f"✅ Built {len(results)} AnalysisResult items from Copernicus data")
        return results

    def _get_mock_data(
        self,
        start_date: date,
        end_date: date,
        include_soil_moisture: bool = False,
    ) -> List[AnalysisResult]:
        """Generate realistic mock data for testing"""
        print(f"📊 Generating mock satellite data from {start_date} to {end_date}")

        results: List[AnalysisResult] = []
        current_date = start_date

        while current_date <= end_date:
            base_health = random.uniform(0.4, 0.8)

            vegetation = VegetationIndices(
                ndvi=round(base_health, 3),
                evi=round(base_health * 0.7, 3),
                ndwi=round(random.uniform(-0.2, 0.3), 3),
                savi=round(base_health * 0.85, 3),
            )

            soil = SoilIndices(
                bsi=round(random.uniform(-0.3, 0.3), 3),
                ndsi=round(random.uniform(-0.5, 0.2), 3),
                msi=round(random.uniform(0.5, 1.5), 3),
                bi=round(random.uniform(0.1, 0.4), 3),
                ri=round(random.uniform(0.5, 2.5), 3),
            )

            soil_moisture_obj = None
            if include_soil_moisture:
                vv_value = random.uniform(-15, -5)
                vh_value = random.uniform(-20, -10)
                estimated = round(30 + (vv_value + 10) * 2, 1)

                soil_moisture_obj = SoilMoisture(
                    vv=round(vv_value, 2),
                    vh=round(vh_value, 2),
                    estimated_moisture=max(10, min(50, estimated)),
                )

            recommendation = self._get_recommendation(base_health)

            results.append(
                AnalysisResult(
                    date=current_date,
                    vegetation_indices=vegetation,
                    soil_indices=soil,
                    soil_moisture=soil_moisture_obj,
                    cloud_coverage=round(random.uniform(0, 40), 1),
                    recommendation=recommendation,
                )
            )

            current_date += timedelta(days=5)

        print(f"✅ Generated {len(results)} mock data points")
        return results

    def _get_recommendation(self, ndvi: float) -> str:
        if ndvi >= 0.8:
            return "Excellent crop health. Maintain current practices."
        elif ndvi >= 0.6:
            return "Good crop health. Continue monitoring."
        elif ndvi >= 0.4:
            return "Fair crop health. Consider increasing irrigation and fertilization."
        else:
            return "Poor crop health. Immediate attention required. Check for pest/disease."


# Singleton instance
satellite_service = SatelliteService()

from typing import List, Union, Dict, Any
from app.models.analysis import AnalysisResult

class RecommendationService:
    def generate_recommendations(
        self, 
        results: List[Union[AnalysisResult, Dict[str, Any]]], 
        crop_type: str = None
    ) -> List[str]:
        """Generate agronomic recommendations based on analysis results"""
        
        if not results:
            return ["No data available for recommendations"]
        
        recommendations = []
        
        # ✅ Get the latest result (handle both dict and Pydantic model)
        latest = results[-1]
        
        # ✅ Extract NDVI (works for both dict and model)
        if isinstance(latest, dict):
            ndvi = latest.get('vegetation_indices', {}).get('ndvi')
            ndwi = latest.get('vegetation_indices', {}).get('ndwi')
            msi = latest.get('soil_indices', {}).get('msi')
            bsi = latest.get('soil_indices', {}).get('bsi')
            soil_moisture = latest.get('soil_moisture')
        else:
            # Pydantic model
            ndvi = latest.vegetation_indices.ndvi
            ndwi = latest.vegetation_indices.ndwi
            msi = latest.soil_indices.msi
            bsi = latest.soil_indices.bsi
            soil_moisture = latest.soil_moisture
        
        # Vegetation health assessment
        if ndvi is not None:
            if ndvi >= 0.8:
                recommendations.append(
                    f"🌿 Excellent crop health detected (NDVI: {ndvi:.2f}). "
                    "Continue current management practices."
                )
            elif ndvi >= 0.6:
                recommendations.append(
                    f"✅ Good crop health (NDVI: {ndvi:.2f}). "
                    "Monitor regularly and maintain irrigation schedule."
                )
            elif ndvi >= 0.4:
                recommendations.append(
                    f"⚠️ Fair crop health (NDVI: {ndvi:.2f}). "
                    "Consider increasing irrigation frequency and applying balanced fertilizer."
                )
            else:
                recommendations.append(
                    f"🚨 Poor crop health detected (NDVI: {ndvi:.2f}). "
                    "Immediate attention required. Check for pest infestation, disease, or nutrient deficiency."
                )
        
        # Water stress assessment
        if ndwi is not None:
            if ndwi < -0.1:
                recommendations.append(
                    f"💧 Water stress detected (NDWI: {ndwi:.2f}). "
                    "Increase irrigation immediately to prevent yield loss."
                )
            elif ndwi > 0.3:
                recommendations.append(
                    f"🌊 High water content (NDWI: {ndwi:.2f}). "
                    "Risk of waterlogging. Improve drainage if possible."
                )
        
        # Soil moisture assessment (if available)
        if soil_moisture is not None:
            moisture_val = soil_moisture.get('estimated_moisture') if isinstance(soil_moisture, dict) else soil_moisture.estimated_moisture
            if moisture_val < 20:
                recommendations.append(
                    f"🏜️ Low soil moisture ({moisture_val:.1f}%). "
                    "Schedule irrigation within 24-48 hours."
                )
            elif moisture_val > 40:
                recommendations.append(
                    f"💦 High soil moisture ({moisture_val:.1f}%). "
                    "Delay irrigation to prevent root diseases."
                )
        
        # Soil health assessment
        if bsi is not None and bsi > 0.2:
            recommendations.append(
                f"🌱 High bare soil exposure (BSI: {bsi:.2f}). "
                "Consider cover cropping or mulching to improve soil health."
            )
        
        # Moisture stress index
        if msi is not None and msi > 1.3:
            recommendations.append(
                f"🌡️ Moisture stress indicator elevated (MSI: {msi:.2f}). "
                "Monitor crop closely and be ready to irrigate."
            )
        
        # Trend analysis (if multiple data points)
        if len(results) >= 3:
            # ✅ Handle both dict and model
            recent_ndvi = []
            for r in results[-3:]:
                if isinstance(r, dict):
                    val = r.get('vegetation_indices', {}).get('ndvi')
                else:
                    val = r.vegetation_indices.ndvi
                if val is not None:
                    recent_ndvi.append(val)
            
            if len(recent_ndvi) >= 3:
                if recent_ndvi[-1] < recent_ndvi[-2] < recent_ndvi[-3]:
                    recommendations.append(
                        "📉 Declining crop health trend detected over recent observations. "
                        "Investigate possible causes and take corrective action."
                    )
                elif recent_ndvi[-1] > recent_ndvi[-2] > recent_ndvi[-3]:
                    recommendations.append(
                        "📈 Improving crop health trend. "
                        "Current management practices are showing positive results."
                    )
        
        # Crop-specific recommendations
        if crop_type:
            crop_type_lower = crop_type.lower()
            if 'rice' in crop_type_lower or 'paddy' in crop_type_lower:
                recommendations.append(
                    "🌾 Rice-specific: Maintain 2-5cm standing water during vegetative stage. "
                    "Monitor for blast disease in high-humidity conditions."
                )
            elif 'wheat' in crop_type_lower:
                recommendations.append(
                    "🌾 Wheat-specific: Ensure adequate nitrogen during tillering stage. "
                    "Scout for rust diseases, especially after rainfall."
                )
            elif 'corn' in crop_type_lower or 'maize' in crop_type_lower:
                recommendations.append(
                    "🌽 Corn-specific: Critical water requirement during tasseling and silking. "
                    "Monitor for fall armyworm and stem borers."
                )
        
        return recommendations if recommendations else ["Crop health is within normal range. Continue monitoring."]

# Singleton instance
recommendation_service = RecommendationService()

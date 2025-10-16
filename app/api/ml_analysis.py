from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from app.db.database import get_db
from app.api.deps import get_current_user
from app.db.models import User, MLFeatures, ModelPerformance, ExternalData
from app.services.ml_engine import AdvancedMLEngine
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/ml-features/{company_id}")
async def get_ml_features(
    company_id: int,
    year: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get ML features for a specific company."""
    try:
        query = db.query(MLFeatures).filter(MLFeatures.company_id == company_id)
        if year:
            query = query.filter(MLFeatures.year == year)
        
        features = query.all()
        
        if not features:
            raise HTTPException(status_code=404, detail="No ML features found")
        
        return {
            "company_id": company_id,
            "features": [
                {
                    "year": feature.year,
                    "revenue_velocity": feature.revenue_velocity,
                    "production_efficiency": feature.production_efficiency,
                    "trade_intensity": feature.trade_intensity,
                    "price_variance": feature.price_variance,
                    "exchange_rate_impact": feature.exchange_rate_impact,
                    "sector_performance_ratio": feature.sector_performance_ratio,
                    "compliance_trend": feature.compliance_trend,
                    "risk_score": feature.risk_score,
                    "anomaly_score": feature.anomaly_score,
                    "predicted_revenue": feature.predicted_revenue,
                    "predicted_tax": feature.predicted_tax,
                    "confidence_interval_lower": feature.confidence_interval_lower,
                    "confidence_interval_upper": feature.confidence_interval_upper,
                    "model_version": feature.model_version,
                    "feature_importance_scores": feature.feature_importance_scores,
                    "model_explanation": feature.model_explanation,
                    "created_at": feature.created_at,
                    "updated_at": feature.updated_at
                }
                for feature in features
            ]
        }
    except Exception as e:
        logger.error(f"Error getting ML features for company {company_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/model-performance")
async def get_model_performance(
    year: Optional[int] = Query(None),
    model_name: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get model performance metrics."""
    try:
        query = db.query(ModelPerformance)
        if year:
            query = query.filter(ModelPerformance.year == year)
        if model_name:
            query = query.filter(ModelPerformance.model_name == model_name)
        
        performances = query.all()
        
        return {
            "performances": [
                {
                    "model_name": perf.model_name,
                    "model_version": perf.model_version,
                    "year": perf.year,
                    "accuracy": perf.accuracy,
                    "precision": perf.precision,
                    "recall": perf.recall,
                    "f1_score": perf.f1_score,
                    "roc_auc": perf.roc_auc,
                    "mse": perf.mse,
                    "mae": perf.mae,
                    "r2_score": perf.r2_score,
                    "training_samples": perf.training_samples,
                    "test_samples": perf.test_samples,
                    "feature_count": perf.feature_count,
                    "training_time_seconds": perf.training_time_seconds,
                    "created_at": perf.created_at
                }
                for perf in performances
            ]
        }
    except Exception as e:
        logger.error(f"Error getting model performance: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/train-models/{year}")
async def train_models(
    year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Train ML models for a specific year."""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        ml_engine = AdvancedMLEngine(db)
        performance = ml_engine.train_ensemble_models(year)
        
        return {
            "message": f"Models trained successfully for year {year}",
            "performance": performance
        }
    except Exception as e:
        logger.error(f"Error training models for year {year}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/predict-tax-gap/{company_id}/{year}")
async def predict_tax_gap(
    company_id: int,
    year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Predict tax gap using ML models."""
    try:
        ml_engine = AdvancedMLEngine(db)
        prediction = ml_engine.predict_tax_gap(company_id, year)
        
        if not prediction:
            raise HTTPException(status_code=404, detail="Prediction failed")
        
        return {
            "company_id": company_id,
            "year": year,
            "prediction": prediction
        }
    except Exception as e:
        logger.error(f"Error predicting tax gap for company {company_id}, year {year}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/model-explanations/{company_id}/{year}")
async def get_model_explanations(
    company_id: int,
    year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get model explanations for a specific company and year."""
    try:
        ml_engine = AdvancedMLEngine(db)
        explanations = ml_engine.get_model_explanations(company_id, year)
        
        if not explanations:
            raise HTTPException(status_code=404, detail="No explanations found")
        
        return {
            "company_id": company_id,
            "year": year,
            "explanations": explanations
        }
    except Exception as e:
        logger.error(f"Error getting model explanations for company {company_id}, year {year}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/external-data/{company_id}")
async def get_external_data(
    company_id: int,
    year: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get external data for a specific company."""
    try:
        query = db.query(ExternalData).filter(ExternalData.company_id == company_id)
        if year:
            query = query.filter(ExternalData.year == year)
        
        external_data = query.all()
        
        if not external_data:
            raise HTTPException(status_code=404, detail="No external data found")
        
        return {
            "company_id": company_id,
            "external_data": [
                {
                    "year": data.year,
                    "satellite_gas_flaring": data.satellite_gas_flaring,
                    "nighttime_lights_intensity": data.nighttime_lights_intensity,
                    "port_export_throughput": data.port_export_throughput,
                    "employee_count": data.employee_count,
                    "payroll_data": data.payroll_data,
                    "data_source": data.data_source,
                    "created_at": data.created_at,
                    "updated_at": data.updated_at
                }
                for data in external_data
            ]
        }
    except Exception as e:
        logger.error(f"Error getting external data for company {company_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/detect-anomalies/{year}")
async def detect_anomalies(
    year: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Detect anomalies using ML algorithms."""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        ml_engine = AdvancedMLEngine(db)
        anomalies = ml_engine.detect_anomalies(year)
        
        return {
            "message": f"Anomaly detection completed for year {year}",
            "anomaly_count": len(anomalies),
            "anomalies": anomalies
        }
    except Exception as e:
        logger.error(f"Error detecting anomalies for year {year}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

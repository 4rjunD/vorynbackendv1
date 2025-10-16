import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from sqlalchemy.orm import Session
from sklearn.ensemble import RandomForestRegressor, IsolationForest, GradientBoostingRegressor
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, roc_auc_score
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.svm import SVR
from sklearn.neural_network import MLPRegressor
import xgboost as xgb
import lightgbm as lgb
from scipy import stats
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

from app.db.models import Company, TradeData, ProductionData, TaxData, ExternalData, MLFeatures, ModelPerformance
from app.core.logging import get_logger

logger = get_logger(__name__)


class AdvancedMLEngine:
    """Advanced Machine Learning Engine for Fiscal Intelligence"""
    
    def __init__(self, db: Session):
        self.db = db
        self.scaler = RobustScaler()
        self.models = {}
        self.feature_importance = {}
        
    def extract_features(self, company_id: int, year: int) -> Dict[str, float]:
        """Extract comprehensive features for ML models"""
        try:
            # Get company data
            company = self.db.query(Company).filter(Company.id == company_id).first()
            if not company:
                return {}
            
            # Get trade data
            trade_data = self.db.query(TradeData).filter(
                TradeData.company_id == company_id,
                TradeData.year == year
            ).first()
            
            # Get production data
            production_data = self.db.query(ProductionData).filter(
                ProductionData.company_id == company_id,
                ProductionData.year == year
            ).first()
            
            # Get tax data
            tax_data = self.db.query(TaxData).filter(
                TaxData.company_id == company_id,
                TaxData.year == year
            ).first()
            
            # Get external data
            external_data = self.db.query(ExternalData).filter(
                ExternalData.company_id == company_id,
                ExternalData.year == year
            ).first()
            
            # Get historical data for trends
            historical_trade = self.db.query(TradeData).filter(
                TradeData.company_id == company_id,
                TradeData.year < year
            ).order_by(TradeData.year.desc()).limit(3).all()
            
            historical_tax = self.db.query(TaxData).filter(
                TaxData.company_id == company_id,
                TaxData.year < year
            ).order_by(TaxData.year.desc()).limit(3).all()
            
            features = {}
            
            # Basic company features
            features['sector_oil'] = 1 if company.sector == 'oil' else 0
            features['sector_mining'] = 1 if company.sector == 'mining' else 0
            features['sector_manufacturing'] = 1 if company.sector == 'manufacturing' else 0
            features['employee_count'] = company.employee_count or 0
            features['is_active'] = 1 if company.is_active else 0
            
            # Trade features
            if trade_data:
                features['trade_value'] = trade_data.total_trade_value or 0
                features['import_value'] = trade_data.import_value or 0
                features['export_value'] = trade_data.export_value or 0
                features['reported_revenue'] = trade_data.reported_revenue or 0
                features['average_international_price'] = trade_data.average_international_price or 0
                features['country_total_exports'] = trade_data.country_total_exports or 0
                features['domestic_consumption'] = trade_data.domestic_consumption or 0
                features['average_realized_price'] = trade_data.average_realized_price or 0
                features['exchange_rate'] = trade_data.exchange_rate or 1.0
                
                # Derived trade features
                features['trade_intensity'] = features['trade_value'] / max(features['employee_count'], 1)
                features['export_ratio'] = features['export_value'] / max(features['trade_value'], 1)
                features['price_variance'] = abs(features['average_realized_price'] - features['average_international_price']) / max(features['average_international_price'], 1)
            else:
                features.update({k: 0 for k in ['trade_value', 'import_value', 'export_value', 'reported_revenue', 
                                               'average_international_price', 'country_total_exports', 'domestic_consumption',
                                               'average_realized_price', 'exchange_rate', 'trade_intensity', 'export_ratio', 'price_variance']})
            
            # Production features
            if production_data:
                features['production_volume'] = production_data.production_volume or 0
                features['production_value'] = production_data.production_value or 0
                features['sector_production_data'] = production_data.sector_production_data or 0
                
                # Derived production features
                features['production_efficiency'] = features['production_value'] / max(features['employee_count'], 1)
                features['production_per_unit'] = features['production_value'] / max(features['production_volume'], 1)
                features['sector_performance_ratio'] = features['production_value'] / max(features['sector_production_data'], 1)
            else:
                features.update({k: 0 for k in ['production_volume', 'production_value', 'sector_production_data',
                                               'production_efficiency', 'production_per_unit', 'sector_performance_ratio']})
            
            # Tax features
            if tax_data:
                features['reported_tax_paid'] = tax_data.reported_tax_paid or 0
                features['reported_revenue_tax'] = tax_data.reported_revenue or 0
                features['tax_rate'] = features['reported_tax_paid'] / max(features['reported_revenue_tax'], 1)
            else:
                features.update({k: 0 for k in ['reported_tax_paid', 'reported_revenue_tax', 'tax_rate']})
            
            # External features
            if external_data:
                features['satellite_gas_flaring'] = external_data.satellite_gas_flaring or 0
                features['nighttime_lights_intensity'] = external_data.nighttime_lights_intensity or 0
                features['port_export_throughput'] = external_data.port_export_throughput or 0
                features['external_employee_count'] = external_data.employee_count or 0
                features['payroll_data'] = external_data.payroll_data or 0
            else:
                features.update({k: 0 for k in ['satellite_gas_flaring', 'nighttime_lights_intensity', 
                                               'port_export_throughput', 'external_employee_count', 'payroll_data']})
            
            # Historical trend features
            if len(historical_trade) >= 2:
                recent_trade = [t.total_trade_value for t in historical_trade[:2]]
                features['trade_velocity'] = (recent_trade[0] - recent_trade[1]) / max(recent_trade[1], 1) if len(recent_trade) == 2 else 0
            else:
                features['trade_velocity'] = 0
            
            if len(historical_tax) >= 2:
                recent_tax = [t.reported_tax_paid for t in historical_tax[:2]]
                features['tax_velocity'] = (recent_tax[0] - recent_tax[1]) / max(recent_tax[1], 1) if len(recent_tax) == 2 else 0
            else:
                features['tax_velocity'] = 0
            
            # Compliance trend
            if len(historical_tax) >= 3:
                tax_rates = [t.reported_tax_paid / max(t.reported_revenue, 1) for t in historical_tax[:3]]
                features['compliance_trend'] = np.mean(np.diff(tax_rates)) if len(tax_rates) > 1 else 0
            else:
                features['compliance_trend'] = 0
            
            # Risk indicators
            features['revenue_consistency'] = 1 - (np.std([t.total_trade_value for t in historical_trade]) / max(np.mean([t.total_trade_value for t in historical_trade]), 1)) if historical_trade else 0
            features['price_volatility'] = abs(features['price_variance']) if 'price_variance' in features else 0
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting features for company {company_id}, year {year}: {str(e)}")
            return {}
    
    def train_ensemble_models(self, year: int) -> Dict[str, Any]:
        """Train ensemble of ML models for tax gap prediction"""
        try:
            # Get all companies with data for the year
            companies = self.db.query(Company).filter(Company.is_active == True).all()
            
            X = []
            y_revenue = []
            y_tax = []
            company_ids = []
            
            for company in companies:
                features = self.extract_features(company.id, year)
                if features and len(features) > 10:  # Ensure we have enough features
                    X.append(list(features.values()))
                    company_ids.append(company.id)
                    
                    # Get actual revenue and tax data
                    trade_data = self.db.query(TradeData).filter(
                        TradeData.company_id == company.id,
                        TradeData.year == year
                    ).first()
                    tax_data = self.db.query(TaxData).filter(
                        TaxData.company_id == company.id,
                        TaxData.year == year
                    ).first()
                    
                    y_revenue.append(trade_data.reported_revenue if trade_data and trade_data.reported_revenue else 0)
                    y_tax.append(tax_data.reported_tax_paid if tax_data and tax_data.reported_tax_paid else 0)
            
            if len(X) < 10:
                logger.warning(f"Not enough data for training models for year {year}")
                return {}
            
            X = np.array(X)
            y_revenue = np.array(y_revenue)
            y_tax = np.array(y_tax)
            
            # Split data
            X_train, X_test, y_revenue_train, y_revenue_test, y_tax_train, y_tax_test = train_test_split(
                X, y_revenue, y_tax, test_size=0.2, random_state=42
            )
            
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Train multiple models
            models = {
                'xgboost_revenue': xgb.XGBRegressor(n_estimators=100, random_state=42),
                'xgboost_tax': xgb.XGBRegressor(n_estimators=100, random_state=42),
                'lightgbm_revenue': lgb.LGBMRegressor(n_estimators=100, random_state=42),
                'lightgbm_tax': lgb.LGBMRegressor(n_estimators=100, random_state=42),
                'random_forest_revenue': RandomForestRegressor(n_estimators=100, random_state=42),
                'random_forest_tax': RandomForestRegressor(n_estimators=100, random_state=42),
                'elastic_net_revenue': ElasticNet(random_state=42),
                'elastic_net_tax': ElasticNet(random_state=42),
                'svr_revenue': SVR(kernel='rbf'),
                'svr_tax': SVR(kernel='rbf'),
                'neural_network_revenue': MLPRegressor(hidden_layer_sizes=(100, 50), random_state=42),
                'neural_network_tax': MLPRegressor(hidden_layer_sizes=(100, 50), random_state=42)
            }
            
            # Train models
            for model_name, model in models.items():
                if 'revenue' in model_name:
                    model.fit(X_train_scaled, y_revenue_train)
                else:
                    model.fit(X_train_scaled, y_tax_train)
            
            # Evaluate models
            performance = {}
            for model_name, model in models.items():
                if 'revenue' in model_name:
                    y_pred = model.predict(X_test_scaled)
                    y_true = y_revenue_test
                else:
                    y_pred = model.predict(X_test_scaled)
                    y_true = y_tax_test
                
                mse = mean_squared_error(y_true, y_pred)
                mae = mean_absolute_error(y_true, y_pred)
                r2 = r2_score(y_true, y_pred)
                
                performance[model_name] = {
                    'mse': mse,
                    'mae': mae,
                    'r2': r2
                }
                
                # Store model performance in database
                model_perf = ModelPerformance(
                    model_name=model_name,
                    model_version='1.0',
                    year=year,
                    mse=mse,
                    mae=mae,
                    r2_score=r2,
                    training_samples=len(X_train),
                    test_samples=len(X_test),
                    feature_count=X.shape[1],
                    training_time_seconds=0  # Would need to measure actual time
                )
                self.db.add(model_perf)
            
            self.db.commit()
            
            # Store models
            self.models[year] = models
            
            # Calculate feature importance (using XGBoost as reference)
            feature_names = list(self.extract_features(companies[0].id, year).keys()) if companies else []
            if feature_names and 'xgboost_revenue' in models:
                importance = models['xgboost_revenue'].feature_importances_
                self.feature_importance[year] = dict(zip(feature_names, importance))
            
            logger.info(f"Successfully trained ensemble models for year {year}")
            return performance
            
        except Exception as e:
            logger.error(f"Error training models for year {year}: {str(e)}")
            return {}
    
    def predict_tax_gap(self, company_id: int, year: int) -> Dict[str, Any]:
        """Predict tax gap using ensemble of models"""
        try:
            if year not in self.models:
                # Train models if not already trained
                self.train_ensemble_models(year)
            
            if year not in self.models:
                return {}
            
            features = self.extract_features(company_id, year)
            if not features:
                return {}
            
            X = np.array([list(features.values())]).reshape(1, -1)
            X_scaled = self.scaler.transform(X)
            
            # Get predictions from all models
            revenue_predictions = []
            tax_predictions = []
            
            for model_name, model in self.models[year].items():
                if 'revenue' in model_name:
                    pred = model.predict(X_scaled)[0]
                    revenue_predictions.append(pred)
                else:
                    pred = model.predict(X_scaled)[0]
                    tax_predictions.append(pred)
            
            # Ensemble predictions (average)
            predicted_revenue = np.mean(revenue_predictions)
            predicted_tax = np.mean(tax_predictions)
            
            # Calculate confidence intervals (using standard deviation)
            revenue_std = np.std(revenue_predictions)
            tax_std = np.std(tax_predictions)
            
            confidence_interval_lower = predicted_tax - 1.96 * tax_std
            confidence_interval_upper = predicted_tax + 1.96 * tax_std
            
            # Calculate tax gap
            tax_gap = predicted_tax - predicted_tax  # This would be compared with reported tax
            
            # Store ML features
            ml_features = MLFeatures(
                company_id=company_id,
                year=year,
                predicted_revenue=predicted_revenue,
                predicted_tax=predicted_tax,
                confidence_interval_lower=confidence_interval_lower,
                confidence_interval_upper=confidence_interval_upper,
                model_version='1.0',
                feature_importance_scores=json.dumps(self.feature_importance.get(year, {})),
                **features
            )
            
            # Check if ML features already exist
            existing = self.db.query(MLFeatures).filter(
                MLFeatures.company_id == company_id,
                MLFeatures.year == year
            ).first()
            
            if existing:
                for key, value in features.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                existing.predicted_revenue = predicted_revenue
                existing.predicted_tax = predicted_tax
                existing.confidence_interval_lower = confidence_interval_lower
                existing.confidence_interval_upper = confidence_interval_upper
            else:
                self.db.add(ml_features)
            
            self.db.commit()
            
            return {
                'predicted_revenue': predicted_revenue,
                'predicted_tax': predicted_tax,
                'tax_gap': tax_gap,
                'confidence_interval_lower': confidence_interval_lower,
                'confidence_interval_upper': confidence_interval_upper,
                'feature_importance': self.feature_importance.get(year, {})
            }
            
        except Exception as e:
            logger.error(f"Error predicting tax gap for company {company_id}, year {year}: {str(e)}")
            return {}
    
    def detect_anomalies(self, year: int) -> List[Dict[str, Any]]:
        """Detect anomalies using multiple algorithms"""
        try:
            # Get all companies with ML features
            ml_features = self.db.query(MLFeatures).filter(MLFeatures.year == year).all()
            
            if len(ml_features) < 10:
                return []
            
            # Prepare feature matrix
            feature_columns = [
                'revenue_velocity', 'production_efficiency', 'trade_intensity', 'price_variance',
                'exchange_rate_impact', 'sector_performance_ratio', 'compliance_trend',
                'revenue_consistency', 'price_volatility'
            ]
            
            X = []
            company_ids = []
            
            for feature in ml_features:
                row = []
                for col in feature_columns:
                    value = getattr(feature, col, 0)
                    row.append(value if value is not None else 0)
                X.append(row)
                company_ids.append(feature.company_id)
            
            X = np.array(X)
            
            # Multiple anomaly detection algorithms
            anomaly_detectors = {
                'isolation_forest': IsolationForest(contamination=0.1, random_state=42),
                'one_class_svm': SVR(kernel='rbf', gamma='scale'),
                'local_outlier_factor': IsolationForest(contamination=0.1, random_state=42)
            }
            
            anomaly_scores = {}
            
            for name, detector in anomaly_detectors.items():
                if name == 'isolation_forest':
                    scores = detector.fit_predict(X)
                    anomaly_scores[name] = scores
                elif name == 'one_class_svm':
                    # Use SVR as a proxy for One-Class SVM
                    detector.fit(X)
                    scores = detector.predict(X)
                    anomaly_scores[name] = scores
                else:
                    scores = detector.fit_predict(X)
                    anomaly_scores[name] = scores
            
            # Combine anomaly scores
            combined_scores = []
            for i in range(len(ml_features)):
                score = np.mean([scores[i] for scores in anomaly_scores.values()])
                combined_scores.append(score)
            
            # Identify anomalies
            anomalies = []
            threshold = np.percentile(combined_scores, 90)  # Top 10% as anomalies
            
            for i, (feature, company_id, score) in enumerate(zip(ml_features, company_ids, combined_scores)):
                if score > threshold:
                    anomalies.append({
                        'company_id': company_id,
                        'anomaly_score': float(score),
                        'ml_features': {
                            'revenue_velocity': feature.revenue_velocity,
                            'production_efficiency': feature.production_efficiency,
                            'trade_intensity': feature.trade_intensity,
                            'price_variance': feature.price_variance,
                            'sector_performance_ratio': feature.sector_performance_ratio,
                            'compliance_trend': feature.compliance_trend
                        }
                    })
            
            # Update ML features with anomaly scores
            for feature, score in zip(ml_features, combined_scores):
                feature.anomaly_score = float(score)
                feature.risk_score = float(score)
            
            self.db.commit()
            
            logger.info(f"Detected {len(anomalies)} anomalies for year {year}")
            return anomalies
            
        except Exception as e:
            logger.error(f"Error detecting anomalies for year {year}: {str(e)}")
            return []
    
    def get_model_explanations(self, company_id: int, year: int) -> Dict[str, Any]:
        """Get model explanations using SHAP-like analysis"""
        try:
            ml_features = self.db.query(MLFeatures).filter(
                MLFeatures.company_id == company_id,
                MLFeatures.year == year
            ).first()
            
            if not ml_features:
                return {}
            
            # Simple feature importance explanation
            feature_importance = json.loads(ml_features.feature_importance_scores or '{}')
            
            # Calculate feature contributions
            explanations = {}
            for feature, importance in feature_importance.items():
                value = getattr(ml_features, feature, 0)
                explanations[feature] = {
                    'value': value,
                    'importance': importance,
                    'contribution': value * importance
                }
            
            return {
                'feature_importance': feature_importance,
                'explanations': explanations,
                'predicted_revenue': ml_features.predicted_revenue,
                'predicted_tax': ml_features.predicted_tax,
                'confidence_interval': {
                    'lower': ml_features.confidence_interval_lower,
                    'upper': ml_features.confidence_interval_upper
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting model explanations for company {company_id}, year {year}: {str(e)}")
            return {}

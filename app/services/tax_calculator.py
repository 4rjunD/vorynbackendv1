from sqlalchemy.orm import Session
from app.db.models import Company, TaxRate, TradeData, ProductionData, TaxData, TaxGap, ExternalData
from app.core.logging import get_logger
from typing import List, Optional, Dict, Any
import math
from app.services.ml_engine import AdvancedMLEngine

logger = get_logger(__name__)


class TaxCalculator:
    """Service for calculating expected taxes and tax gaps."""
    
    def __init__(self, db: Session):
        self.db = db
        self.ml_engine = AdvancedMLEngine(db)
    
    def calculate_expected_tax(self, company_id: int, year: int) -> Dict[str, Any]:
        """Calculate expected tax using advanced ML models and traditional methods."""
        company = self.db.query(Company).filter(Company.id == company_id).first()
        if not company:
            raise ValueError(f"Company {company_id} not found")
        
        # Try ML prediction first
        try:
            ml_prediction = self.ml_engine.predict_tax_gap(company_id, year)
            if ml_prediction and ml_prediction.get('predicted_tax', 0) > 0:
                return {
                    "expected_tax": ml_prediction['predicted_tax'],
                    "method": "ml_ensemble",
                    "details": {
                        "ml_prediction": ml_prediction,
                        "confidence_interval": {
                            "lower": ml_prediction.get('confidence_interval_lower', 0),
                            "upper": ml_prediction.get('confidence_interval_upper', 0)
                        }
                    }
                }
        except Exception as e:
            logger.warning(f"ML prediction failed for company {company_id}, year {year}: {str(e)}")
        
        # Fallback to traditional methods
        return self._calculate_traditional_expected_tax(company_id, year)
    
    def _calculate_traditional_expected_tax(self, company_id: int, year: int) -> Dict[str, Any]:
        """Calculate expected tax using traditional methods as fallback."""
        company = self.db.query(Company).filter(Company.id == company_id).first()
        
        # Get tax rates for the company's country and year
        tax_rate = self.db.query(TaxRate).filter(
            TaxRate.country_id == company.country_id,
            TaxRate.year == year
        ).first()
        
        if not tax_rate:
            logger.warning(f"No tax rate found for country {company.country_id}, year {year}")
            return {"expected_tax": 0.0, "method": "no_tax_rate", "details": {}}
        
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
        
        # Get external data
        external_data = self.db.query(ExternalData).filter(
            ExternalData.company_id == company_id,
            ExternalData.year == year
        ).first()
        
        # Calculate expected tax using different methods
        methods = {}
        
        # Method 1: Trade-based calculation
        if trade_data and trade_data.total_trade_value > 0:
            trade_expected = self._calculate_advanced_trade_based_tax(trade_data, tax_rate, company.sector, external_data)
            methods["trade_based"] = trade_expected
        
        # Method 2: Production-based calculation
        if production_data and production_data.production_value > 0:
            production_expected = self._calculate_advanced_production_based_tax(production_data, tax_rate, company.sector, external_data)
            methods["production_based"] = production_expected
        
        # Method 3: Revenue-based calculation
        if trade_data and trade_data.reported_revenue and trade_data.reported_revenue > 0:
            revenue_expected = self._calculate_revenue_based_tax(trade_data, tax_rate, company.sector)
            methods["revenue_based"] = revenue_expected
        
        # Choose the best method or average
        if len(methods) == 0:
            return {"expected_tax": 0.0, "method": "no_data", "details": methods}
        elif len(methods) == 1:
            method_name = list(methods.keys())[0]
            return {"expected_tax": methods[method_name], "method": method_name, "details": methods}
        else:
            # Use weighted average based on data quality
            weights = self._calculate_method_weights(methods, trade_data, production_data, external_data)
            weighted_expected = sum(methods[method] * weights.get(method, 1.0) for method in methods) / sum(weights.values())
            return {"expected_tax": weighted_expected, "method": "weighted_average", "details": methods}
    
    def _calculate_trade_based_tax(self, trade_data: TradeData, tax_rate: TaxRate, sector: str) -> float:
        """Calculate expected tax based on trade data."""
        base_rate = tax_rate.corporate_tax_rate
        
        # Apply sector-specific rate if available
        if tax_rate.sector_specific_rate and sector in ["oil", "mining"]:
            base_rate = tax_rate.sector_specific_rate
        
        # Calculate tax on trade value (simplified model)
        # In reality, this would be more complex based on profit margins, etc.
        estimated_profit_margin = self._get_sector_profit_margin(sector)
        estimated_profit = trade_data.total_trade_value * estimated_profit_margin
        expected_tax = estimated_profit * (base_rate / 100)
        
        return expected_tax
    
    def _calculate_production_based_tax(self, production_data: ProductionData, tax_rate: TaxRate, sector: str) -> float:
        """Calculate expected tax based on production data."""
        base_rate = tax_rate.corporate_tax_rate
        
        # Apply sector-specific rate if available
        if tax_rate.sector_specific_rate and sector in ["oil", "mining"]:
            base_rate = tax_rate.sector_specific_rate
        
        # Calculate tax on production value
        estimated_profit_margin = self._get_sector_profit_margin(sector)
        estimated_profit = production_data.production_value * estimated_profit_margin
        expected_tax = estimated_profit * (base_rate / 100)
        
        return expected_tax
    
    def _calculate_advanced_trade_based_tax(self, trade_data: TradeData, tax_rate: TaxRate, sector: str, external_data: ExternalData = None) -> float:
        """Calculate expected tax using advanced trade-based analysis."""
        # Use reported revenue if available, otherwise estimate from trade data
        revenue = trade_data.reported_revenue or trade_data.total_trade_value
        
        # Apply exchange rate adjustment if available
        if trade_data.exchange_rate and trade_data.exchange_rate != 1.0:
            revenue = revenue * trade_data.exchange_rate
        
        # Get sector-specific tax rate
        effective_rate = self._get_effective_tax_rate(tax_rate, sector)
        
        # Apply price variance adjustment
        price_adjustment = 1.0
        if trade_data.average_international_price and trade_data.average_realized_price:
            price_ratio = trade_data.average_realized_price / trade_data.average_international_price
            price_adjustment = min(max(price_ratio, 0.5), 2.0)  # Cap between 0.5x and 2x
        
        # Apply external data adjustments
        external_adjustment = 1.0
        if external_data:
            # Gas flaring adjustment for oil companies
            if sector == "oil" and external_data.satellite_gas_flaring:
                flaring_penalty = min(external_data.satellite_gas_flaring / 1000, 0.1)  # Up to 10% penalty
                external_adjustment -= flaring_penalty
            
            # Nighttime lights intensity (economic activity indicator)
            if external_data.nighttime_lights_intensity:
                lights_factor = min(external_data.nighttime_lights_intensity / 100, 1.0)
                external_adjustment *= (0.8 + 0.4 * lights_factor)  # 0.8 to 1.2 multiplier
        
        # Calculate expected tax
        adjusted_revenue = revenue * price_adjustment * external_adjustment
        expected_tax = adjusted_revenue * (effective_rate / 100)
        
        return expected_tax
    
    def _calculate_advanced_production_based_tax(self, production_data: ProductionData, tax_rate: TaxRate, sector: str, external_data: ExternalData = None) -> float:
        """Calculate expected tax using advanced production-based analysis."""
        # Use production value as base
        revenue = production_data.production_value
        
        # Apply sector production data comparison
        if production_data.sector_production_data and production_data.sector_production_data > 0:
            sector_ratio = production_data.production_value / production_data.sector_production_data
            # Adjust revenue based on sector performance
            revenue = revenue * (0.8 + 0.4 * sector_ratio)  # 0.8 to 1.2 multiplier
        
        # Get sector-specific tax rate
        effective_rate = self._get_effective_tax_rate(tax_rate, sector)
        
        # Apply external data adjustments
        external_adjustment = 1.0
        if external_data:
            # Port throughput adjustment
            if external_data.port_export_throughput:
                throughput_factor = min(external_data.port_export_throughput / 1000, 1.0)
                external_adjustment *= (0.9 + 0.2 * throughput_factor)  # 0.9 to 1.1 multiplier
        
        # Calculate expected tax
        adjusted_revenue = revenue * external_adjustment
        expected_tax = adjusted_revenue * (effective_rate / 100)
        
        return expected_tax
    
    def _calculate_revenue_based_tax(self, trade_data: TradeData, tax_rate: TaxRate, sector: str) -> float:
        """Calculate expected tax based on reported revenue."""
        revenue = trade_data.reported_revenue
        
        # Get effective tax rate
        effective_rate = self._get_effective_tax_rate(tax_rate, sector)
        
        # Calculate expected tax
        expected_tax = revenue * (effective_rate / 100)
        
        return expected_tax
    
    def _get_effective_tax_rate(self, tax_rate: TaxRate, sector: str) -> float:
        """Get effective tax rate considering all applicable taxes."""
        base_rate = tax_rate.corporate_tax_rate
        
        # Apply sector-specific rates
        if sector == "oil" and tax_rate.petroleum_profit_tax_rate:
            base_rate = tax_rate.petroleum_profit_tax_rate
        elif sector in ["oil", "mining"] and tax_rate.royalty_rate:
            base_rate += tax_rate.royalty_rate
        elif tax_rate.sector_specific_rate:
            base_rate = tax_rate.sector_specific_rate
        
        # Add other applicable taxes
        if tax_rate.vat_rate:
            base_rate += tax_rate.vat_rate * 0.1  # Assume 10% of revenue is subject to VAT
        if tax_rate.withholding_tax_rate:
            base_rate += tax_rate.withholding_tax_rate * 0.05  # Assume 5% withholding
        if tax_rate.local_content_levy_rate:
            base_rate += tax_rate.local_content_levy_rate
        
        return min(base_rate, 50.0)  # Cap at 50%
    
    def _calculate_method_weights(self, methods: Dict[str, float], trade_data: TradeData, production_data: ProductionData, external_data: ExternalData) -> Dict[str, float]:
        """Calculate weights for different calculation methods based on data quality."""
        weights = {}
        
        for method in methods.keys():
            if method == "trade_based":
                # Weight based on trade data completeness
                completeness = 0
                if trade_data:
                    if trade_data.reported_revenue: completeness += 0.4
                    if trade_data.average_international_price: completeness += 0.2
                    if trade_data.average_realized_price: completeness += 0.2
                    if trade_data.exchange_rate: completeness += 0.2
                weights[method] = completeness
                
            elif method == "production_based":
                # Weight based on production data completeness
                completeness = 0
                if production_data:
                    if production_data.production_value: completeness += 0.5
                    if production_data.sector_production_data: completeness += 0.3
                    if production_data.production_volume: completeness += 0.2
                weights[method] = completeness
                
            elif method == "revenue_based":
                # Weight based on revenue data quality
                completeness = 0.8 if trade_data and trade_data.reported_revenue else 0
                weights[method] = completeness
        
        # Normalize weights
        total_weight = sum(weights.values())
        if total_weight > 0:
            weights = {k: v / total_weight for k, v in weights.items()}
        else:
            weights = {k: 1.0 / len(methods) for k in methods.keys()}
        
        return weights
    
    def _get_sector_profit_margin(self, sector: str) -> float:
        """Get estimated profit margin by sector."""
        margins = {
            "oil": 0.15,      # 15% profit margin
            "mining": 0.12,   # 12% profit margin
            "manufacturing": 0.08,  # 8% profit margin
        }
        return margins.get(sector, 0.10)  # Default 10%
    
    def calculate_tax_gap(self, company_id: int, year: int) -> Optional[TaxGap]:
        """Calculate and store tax gap for a company and year."""
        # Get reported tax data
        tax_data = self.db.query(TaxData).filter(
            TaxData.company_id == company_id,
            TaxData.year == year
        ).first()
        
        if not tax_data:
            logger.warning(f"No tax data found for company {company_id}, year {year}")
            return None
        
        # Calculate expected tax
        expected_result = self.calculate_expected_tax(company_id, year)
        expected_tax = expected_result["expected_tax"]
        calculation_method = expected_result["method"]
        
        if expected_tax <= 0:
            logger.warning(f"Expected tax is zero or negative for company {company_id}, year {year}")
            return None
        
        # Calculate gap
        reported_tax = tax_data.reported_tax_paid
        tax_gap_amount = expected_tax - reported_tax
        tax_gap_ratio = (tax_gap_amount / expected_tax) * 100 if expected_tax > 0 else 0
        
        # Determine if this is an anomaly (gap > 20% of expected)
        is_anomaly = abs(tax_gap_ratio) > 20
        anomaly_score = min(abs(tax_gap_ratio) / 100, 1.0) if is_anomaly else 0.0
        
        # Create or update tax gap record
        existing_gap = self.db.query(TaxGap).filter(
            TaxGap.company_id == company_id,
            TaxGap.year == year
        ).first()
        
        if existing_gap:
            existing_gap.expected_tax = expected_tax
            existing_gap.reported_tax = reported_tax
            existing_gap.tax_gap_amount = tax_gap_amount
            existing_gap.tax_gap_ratio = tax_gap_ratio
            existing_gap.is_anomaly = is_anomaly
            existing_gap.anomaly_score = anomaly_score
            existing_gap.calculation_method = calculation_method
            tax_gap = existing_gap
        else:
            tax_gap = TaxGap(
                company_id=company_id,
                year=year,
                expected_tax=expected_tax,
                reported_tax=reported_tax,
                tax_gap_amount=tax_gap_amount,
                tax_gap_ratio=tax_gap_ratio,
                is_anomaly=is_anomaly,
                anomaly_score=anomaly_score,
                calculation_method=calculation_method
            )
            self.db.add(tax_gap)
        
        self.db.commit()
        self.db.refresh(tax_gap)
        
        logger.info(f"Calculated tax gap for company {company_id}, year {year}: {tax_gap_ratio:.2f}%")
        return tax_gap
    
    def get_tax_gap_summary(self, year: int) -> Dict[str, Any]:
        """Get summary of tax gaps for a given year."""
        gaps = self.db.query(TaxGap).filter(TaxGap.year == year).all()
        
        if not gaps:
            return {
                "total_companies": 0,
                "companies_with_gaps": 0,
                "total_expected_tax": 0.0,
                "total_reported_tax": 0.0,
                "total_tax_gap": 0.0,
                "average_gap_ratio": 0.0,
                "anomaly_count": 0,
                "year": year
            }
        
        total_expected = sum(gap.expected_tax for gap in gaps)
        total_reported = sum(gap.reported_tax for gap in gaps)
        total_gap = sum(gap.tax_gap_amount for gap in gaps)
        average_ratio = sum(gap.tax_gap_ratio for gap in gaps) / len(gaps)
        anomaly_count = sum(1 for gap in gaps if gap.is_anomaly)
        
        # Get unique companies
        company_ids = set(gap.company_id for gap in gaps)
        total_companies = len(company_ids)
        
        return {
            "total_companies": total_companies,
            "companies_with_gaps": len(gaps),
            "total_expected_tax": total_expected,
            "total_reported_tax": total_reported,
            "total_tax_gap": total_gap,
            "average_gap_ratio": average_ratio,
            "anomaly_count": anomaly_count,
            "year": year
        }
    
    def detect_anomalies(self, year: int) -> List[TaxGap]:
        """Detect tax gap anomalies using advanced ML algorithms."""
        try:
            # Use ML engine for anomaly detection
            ml_anomalies = self.ml_engine.detect_anomalies(year)
            
            # Get all tax gaps for the year
            tax_gaps = self.db.query(TaxGap).filter(TaxGap.year == year).all()
            
            if not tax_gaps:
                return []
            
            # Create anomaly mapping from ML results
            ml_anomaly_scores = {anomaly['company_id']: anomaly['anomaly_score'] for anomaly in ml_anomalies}
            
            # Update tax gaps with ML anomaly scores
            anomalies = []
            for gap in tax_gaps:
                # Get ML anomaly score
                ml_score = ml_anomaly_scores.get(gap.company_id, 0)
                
                # Traditional statistical anomaly detection
                gap_ratios = [g.tax_gap_ratio for g in tax_gaps]
                mean_ratio = sum(gap_ratios) / len(gap_ratios)
                std_ratio = math.sqrt(sum((ratio - mean_ratio) ** 2 for ratio in gap_ratios) / len(gap_ratios))
                threshold = 2 * std_ratio
                traditional_anomaly = abs(gap.tax_gap_ratio) > threshold
                
                # Combine ML and traditional detection
                is_anomaly = traditional_anomaly or ml_score > 0.7
                
                # Update anomaly status
                gap.is_anomaly = is_anomaly
                gap.anomaly_score = max(ml_score, abs(gap.tax_gap_ratio) / max(threshold, 1))
                
                if is_anomaly:
                    anomalies.append(gap)
            
            self.db.commit()
            logger.info(f"Detected {len(anomalies)} anomalies for year {year} using ML and traditional methods")
            return anomalies
            
        except Exception as e:
            logger.error(f"Error in ML anomaly detection for year {year}: {str(e)}")
            # Fallback to traditional method
            return self._detect_traditional_anomalies(year)
    
    def _detect_traditional_anomalies(self, year: int) -> List[TaxGap]:
        """Fallback traditional anomaly detection method."""
        tax_gaps = self.db.query(TaxGap).filter(TaxGap.year == year).all()
        
        if not tax_gaps:
            return []
        
        # Calculate statistics for anomaly detection
        gap_ratios = [gap.tax_gap_ratio for gap in tax_gaps]
        mean_ratio = sum(gap_ratios) / len(gap_ratios)
        std_ratio = math.sqrt(sum((ratio - mean_ratio) ** 2 for ratio in gap_ratios) / len(gap_ratios))
        
        # Define anomaly threshold (2 standard deviations)
        threshold = 2 * std_ratio
        
        anomalies = []
        for gap in tax_gaps:
            # Check if gap ratio is anomalous
            is_anomaly = abs(gap.tax_gap_ratio) > threshold
            
            # Update anomaly status
            gap.is_anomaly = is_anomaly
            gap.anomaly_score = abs(gap.tax_gap_ratio) / max(threshold, 1)
            
            if is_anomaly:
                anomalies.append(gap)
        
        self.db.commit()
        return anomalies

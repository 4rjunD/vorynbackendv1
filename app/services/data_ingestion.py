from sqlalchemy.orm import Session
from app.db.models import Company, Country, TradeData, ProductionData, TaxData, TaxRate
from app.core.logging import get_logger
from typing import List, Dict, Any, Optional
import pandas as pd
from datetime import datetime

logger = get_logger(__name__)


class DataIngestionService:
    """Service for ingesting and normalizing data from various sources."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def ingest_trade_data(self, data: List[Dict[str, Any]]) -> List[TradeData]:
        """Ingest trade data from external sources."""
        created_records = []
        
        for record in data:
            # Validate required fields
            required_fields = ["company_id", "year", "total_trade_value"]
            if not all(field in record for field in required_fields):
                logger.warning(f"Skipping trade record with missing fields: {record}")
                continue
            
            # Check if record already exists
            existing = self.db.query(TradeData).filter(
                TradeData.company_id == record["company_id"],
                TradeData.year == record["year"]
            ).first()
            
            if existing:
                # Update existing record
                for key, value in record.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                existing.updated_at = datetime.utcnow()
                created_records.append(existing)
            else:
                # Create new record
                trade_data = TradeData(**record)
                self.db.add(trade_data)
                created_records.append(trade_data)
        
        self.db.commit()
        logger.info(f"Ingested {len(created_records)} trade data records")
        return created_records
    
    def ingest_production_data(self, data: List[Dict[str, Any]]) -> List[ProductionData]:
        """Ingest production data from external sources."""
        created_records = []
        
        for record in data:
            # Validate required fields
            required_fields = ["company_id", "year", "production_volume", "production_unit", "production_value"]
            if not all(field in record for field in required_fields):
                logger.warning(f"Skipping production record with missing fields: {record}")
                continue
            
            # Check if record already exists
            existing = self.db.query(ProductionData).filter(
                ProductionData.company_id == record["company_id"],
                ProductionData.year == record["year"]
            ).first()
            
            if existing:
                # Update existing record
                for key, value in record.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                existing.updated_at = datetime.utcnow()
                created_records.append(existing)
            else:
                # Create new record
                production_data = ProductionData(**record)
                self.db.add(production_data)
                created_records.append(production_data)
        
        self.db.commit()
        logger.info(f"Ingested {len(created_records)} production data records")
        return created_records
    
    def ingest_tax_data(self, data: List[Dict[str, Any]]) -> List[TaxData]:
        """Ingest tax data from external sources."""
        created_records = []
        
        for record in data:
            # Validate required fields
            required_fields = ["company_id", "year", "reported_tax_paid", "reported_revenue"]
            if not all(field in record for field in required_fields):
                logger.warning(f"Skipping tax record with missing fields: {record}")
                continue
            
            # Check if record already exists
            existing = self.db.query(TaxData).filter(
                TaxData.company_id == record["company_id"],
                TaxData.year == record["year"]
            ).first()
            
            if existing:
                # Update existing record
                for key, value in record.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                existing.updated_at = datetime.utcnow()
                created_records.append(existing)
            else:
                # Create new record
                tax_data = TaxData(**record)
                self.db.add(tax_data)
                created_records.append(tax_data)
        
        self.db.commit()
        logger.info(f"Ingested {len(created_records)} tax data records")
        return created_records
    
    def ingest_tax_rates(self, data: List[Dict[str, Any]]) -> List[TaxRate]:
        """Ingest tax rate data."""
        created_records = []
        
        for record in data:
            # Validate required fields
            required_fields = ["country_id", "year", "corporate_tax_rate", "vat_rate"]
            if not all(field in record for field in required_fields):
                logger.warning(f"Skipping tax rate record with missing fields: {record}")
                continue
            
            # Check if record already exists
            existing = self.db.query(TaxRate).filter(
                TaxRate.country_id == record["country_id"],
                TaxRate.year == record["year"]
            ).first()
            
            if existing:
                # Update existing record
                for key, value in record.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                created_records.append(existing)
            else:
                # Create new record
                tax_rate = TaxRate(**record)
                self.db.add(tax_rate)
                created_records.append(tax_rate)
        
        self.db.commit()
        logger.info(f"Ingested {len(created_records)} tax rate records")
        return created_records
    
    def normalize_company_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize company data from various sources."""
        normalized = {
            "name": raw_data.get("name", "").strip().title(),
            "registration_number": raw_data.get("registration_number", "").strip().upper(),
            "sector": raw_data.get("sector", "").lower(),
            "country_code": raw_data.get("country_code", "").upper()
        }
        
        # Map sector names to standard values
        sector_mapping = {
            "petroleum": "oil",
            "oil & gas": "oil",
            "extractive": "mining",
            "minerals": "mining",
            "industrial": "manufacturing",
            "manufacturing": "manufacturing"
        }
        
        if normalized["sector"] in sector_mapping:
            normalized["sector"] = sector_mapping[normalized["sector"]]
        
        return normalized
    
    def link_data_across_sources(self, company_id: int, year: int) -> Dict[str, Any]:
        """Link and validate data across different sources for a company and year."""
        trade_data = self.db.query(TradeData).filter(
            TradeData.company_id == company_id,
            TradeData.year == year
        ).first()
        
        production_data = self.db.query(ProductionData).filter(
            ProductionData.company_id == company_id,
            ProductionData.year == year
        ).first()
        
        tax_data = self.db.query(TaxData).filter(
            TaxData.company_id == company_id,
            TaxData.year == year
        ).first()
        
        # Perform data validation and cross-checking
        validation_results = {
            "has_trade_data": trade_data is not None,
            "has_production_data": production_data is not None,
            "has_tax_data": tax_data is not None,
            "data_consistency": True,
            "warnings": []
        }
        
        # Check for data consistency
        if trade_data and production_data:
            # Compare values if both exist
            trade_value = trade_data.total_trade_value
            production_value = production_data.production_value
            
            # Simple consistency check (values should be in same order of magnitude)
            if trade_value > 0 and production_value > 0:
                ratio = max(trade_value, production_value) / min(trade_value, production_value)
                if ratio > 100:  # More than 100x difference
                    validation_results["warnings"].append(
                        f"Large discrepancy between trade value ({trade_value}) and production value ({production_value})"
                    )
                    validation_results["data_consistency"] = False
        
        return validation_results

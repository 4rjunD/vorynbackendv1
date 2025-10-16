import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.database import SessionLocal
from app.db.models import Country, Company, TradeData, ProductionData, TaxData, TaxRate, TaxGap
from app.core.logging import get_logger
import random

logger = get_logger(__name__)

def create_sample_data():
    db = SessionLocal()
    try:
        # Clear existing data first
        db.query(TaxGap).delete()
        db.query(TaxData).delete()
        db.query(ProductionData).delete()
        db.query(TradeData).delete()
        db.query(Company).delete()
        db.query(TaxRate).delete()
        db.query(Country).delete()
        db.commit()
        
        # Create countries first
        nigeria = Country(
            code="NGA",
            name="Nigeria",
            region="West Africa"
        )
        db.add(nigeria)
        
        ghana = Country(
            code="GHA",
            name="Ghana",
            region="West Africa"
        )
        db.add(ghana)
        
        kenya = Country(
            code="KEN",
            name="Kenya",
            region="East Africa"
        )
        db.add(kenya)
        
        db.commit()
        db.refresh(nigeria)
        db.refresh(ghana)
        db.refresh(kenya)
        
        # Create companies
        company1 = Company(
            name="Nigerian Oil Corp",
            registration_number="NOC001",
            country_id=nigeria.id,
            sector="Oil & Gas",
            industry_classification="Petroleum",
            employee_count=5000
        )
        db.add(company1)
        
        company2 = Company(
            name="Ghana Mining Ltd",
            registration_number="GML001",
            country_id=ghana.id,
            sector="Mining",
            industry_classification="Gold Mining",
            employee_count=2000
        )
        db.add(company2)
        
        company3 = Company(
            name="Kenya Manufacturing Inc",
            registration_number="KMI001",
            country_id=kenya.id,
            sector="Manufacturing",
            industry_classification="Textiles",
            employee_count=1500
        )
        db.add(company3)
        
        db.commit()
        db.refresh(company1)
        db.refresh(company2)
        db.refresh(company3)
        
        # Create tax rates
        tax_rate1 = TaxRate(
            country_id=nigeria.id,
            year=2022,
            corporate_tax_rate=0.30,
            vat_rate=0.075,
            sector_specific_rate=0.20,
            royalty_rate=0.125,
            petroleum_profit_tax_rate=0.50,
            withholding_tax_rate=0.10,
            local_content_levy_rate=0.05,
            currency="USD"
        )
        db.add(tax_rate1)
        
        tax_rate2 = TaxRate(
            country_id=ghana.id,
            year=2022,
            corporate_tax_rate=0.25,
            vat_rate=0.125,
            sector_specific_rate=0.15,
            royalty_rate=0.10,
            petroleum_profit_tax_rate=0.35,
            withholding_tax_rate=0.08,
            local_content_levy_rate=0.03,
            currency="USD"
        )
        db.add(tax_rate2)
        
        tax_rate3 = TaxRate(
            country_id=kenya.id,
            year=2022,
            corporate_tax_rate=0.30,
            vat_rate=0.16,
            sector_specific_rate=0.25,
            royalty_rate=0.08,
            petroleum_profit_tax_rate=0.30,
            withholding_tax_rate=0.12,
            local_content_levy_rate=0.04,
            currency="USD"
        )
        db.add(tax_rate3)
        
        # Create sample data for each company
        for company in [company1, company2, company3]:
            for year in [2022, 2023, 2024]:
                # Trade data
                trade_data = TradeData(
                    company_id=company.id,
                    year=year,
                    import_value=random.randint(1000000, 10000000),
                    export_value=random.randint(2000000, 15000000),
                    total_trade_value=random.randint(3000000, 25000000),
                    reported_revenue=random.randint(5000000, 20000000),
                    average_international_price=random.uniform(50, 200),
                    country_total_exports=random.randint(100000000, 500000000),
                    domestic_consumption=random.randint(50000000, 200000000),
                    average_realized_price=random.uniform(40, 180),
                    exchange_rate=random.uniform(400, 600),
                    currency="USD",
                    data_source="Government Trade Data"
                )
                db.add(trade_data)
                
                # Production data
                production_data = ProductionData(
                    company_id=company.id,
                    year=year,
                    production_volume=random.randint(100000, 1000000),
                    production_unit="barrels" if company.sector == "Oil & Gas" else "tons",
                    production_value=random.randint(5000000, 25000000),
                    sector_production_data=random.randint(10000000, 50000000),
                    currency="USD",
                    data_source="Industry Reports"
                )
                db.add(production_data)
                
                # Tax data
                tax_data = TaxData(
                    company_id=company.id,
                    year=year,
                    reported_tax_paid=random.randint(500000, 3000000),
                    reported_revenue=random.randint(5000000, 20000000),
                    currency="USD",
                    data_source="Tax Authority"
                )
                db.add(tax_data)
                
                # Tax gaps
                expected_tax = random.randint(800000, 4000000)
                reported_tax = random.randint(500000, 3000000)
                tax_gap_amount = expected_tax - reported_tax
                tax_gap_ratio = tax_gap_amount / expected_tax if expected_tax > 0 else 0
                
                tax_gap = TaxGap(
                    company_id=company.id,
                    year=year,
                    expected_tax=expected_tax,
                    reported_tax=reported_tax,
                    tax_gap_amount=tax_gap_amount,
                    tax_gap_ratio=tax_gap_ratio,
                    is_anomaly=tax_gap_ratio > 0.2,
                    anomaly_score=random.uniform(0.1, 0.9),
                    calculation_method="ML_Enhanced",
                    notes=f"Tax gap analysis for {company.name} in {year}"
                )
                db.add(tax_gap)
        
        db.commit()
        logger.info("Sample data created successfully!")
        
    except Exception as e:
        logger.error(f"Error creating sample data: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    create_sample_data()

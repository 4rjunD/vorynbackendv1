import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.database import SessionLocal
from app.db.models import Company, TradeData, ProductionData, TaxData, TaxRate
from app.core.logging import get_logger
import random

logger = get_logger(__name__)

def create_sample_data():
    db = SessionLocal()
    try:
        # Clear existing data first
        db.query(TaxData).delete()
        db.query(ProductionData).delete()
        db.query(TradeData).delete()
        db.query(Company).delete()
        db.query(TaxRate).delete()
        db.commit()
        
        # Create sample companies
        company1 = Company(
            name="Nigerian Oil Corp",
            sector="Oil & Gas",
            country="Nigeria",
            industry_classification="Petroleum",
            employee_count=5000
        )
        db.add(company1)
        db.flush()  # Get the ID
        
        company2 = Company(
            name="Ghana Mining Ltd",
            sector="Mining",
            country="Ghana",
            industry_classification="Gold Mining",
            employee_count=2000
        )
        db.add(company2)
        db.flush()  # Get the ID
        
        company3 = Company(
            name="Kenya Manufacturing Inc",
            sector="Manufacturing",
            country="Kenya",
            industry_classification="Textiles",
            employee_count=1500
        )
        db.add(company3)
        db.flush()  # Get the ID
        
        # Create sample trade data for company1
        for year in [2022, 2023, 2024]:
            trade_data = TradeData(
                company_id=company1.id,
                year=year,
                import_value=random.randint(1000000, 10000000),
                export_value=random.randint(2000000, 15000000),
                reported_revenue=random.randint(5000000, 20000000),
                average_international_price=random.uniform(50, 200),
                country_total_exports=random.randint(100000000, 500000000),
                domestic_consumption=random.randint(50000000, 200000000),
                average_realized_price=random.uniform(40, 180),
                exchange_rate=random.uniform(400, 600)
            )
            db.add(trade_data)
        
        # Create sample trade data for company2
        for year in [2022, 2023, 2024]:
            trade_data = TradeData(
                company_id=company2.id,
                year=year,
                import_value=random.randint(1000000, 10000000),
                export_value=random.randint(2000000, 15000000),
                reported_revenue=random.randint(5000000, 20000000),
                average_international_price=random.uniform(50, 200),
                country_total_exports=random.randint(100000000, 500000000),
                domestic_consumption=random.randint(50000000, 200000000),
                average_realized_price=random.uniform(40, 180),
                exchange_rate=random.uniform(400, 600)
            )
            db.add(trade_data)
        
        # Create sample trade data for company3
        for year in [2022, 2023, 2024]:
            trade_data = TradeData(
                company_id=company3.id,
                year=year,
                import_value=random.randint(1000000, 10000000),
                export_value=random.randint(2000000, 15000000),
                reported_revenue=random.randint(5000000, 20000000),
                average_international_price=random.uniform(50, 200),
                country_total_exports=random.randint(100000000, 500000000),
                domestic_consumption=random.randint(50000000, 200000000),
                average_realized_price=random.uniform(40, 180),
                exchange_rate=random.uniform(400, 600)
            )
            db.add(trade_data)
        
        # Create sample production data
        for company in [company1, company2, company3]:
            for year in [2022, 2023, 2024]:
                production_data = ProductionData(
                    company_id=company.id,
                    year=year,
                    production_volume=random.randint(100000, 1000000),
                    production_value=random.randint(5000000, 25000000),
                    sector_production_data=random.randint(10000000, 50000000)
                )
                db.add(production_data)
        
        # Create sample tax rates
        tax_rate1 = TaxRate(
            country="Nigeria",
            year=2022,
            corporate_tax_rate=0.30,
            vat_rate=0.075,
            sector_specific_rate=0.20,
            royalty_rate=0.125,
            petroleum_profit_tax_rate=0.50,
            withholding_tax_rate=0.10,
            local_content_levy_rate=0.05
        )
        db.add(tax_rate1)
        
        tax_rate2 = TaxRate(
            country="Ghana",
            year=2022,
            corporate_tax_rate=0.25,
            vat_rate=0.125,
            sector_specific_rate=0.15,
            royalty_rate=0.10,
            petroleum_profit_tax_rate=0.35,
            withholding_tax_rate=0.08,
            local_content_levy_rate=0.03
        )
        db.add(tax_rate2)
        
        tax_rate3 = TaxRate(
            country="Kenya",
            year=2022,
            corporate_tax_rate=0.30,
            vat_rate=0.16,
            sector_specific_rate=0.25,
            royalty_rate=0.08,
            petroleum_profit_tax_rate=0.30,
            withholding_tax_rate=0.12,
            local_content_levy_rate=0.04
        )
        db.add(tax_rate3)
        
        # Create sample tax data
        for company in [company1, company2, company3]:
            for year in [2022, 2023, 2024]:
                tax_data = TaxData(
                    company_id=company.id,
                    year=year,
                    reported_tax=random.randint(500000, 3000000),
                    expected_tax=random.randint(800000, 4000000),
                    tax_gap_amount=random.randint(100000, 1000000),
                    tax_gap_ratio=random.uniform(0.1, 0.4)
                )
                db.add(tax_data)
        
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

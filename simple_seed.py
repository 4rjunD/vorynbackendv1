import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.database import SessionLocal, engine
from app.db.models import Base
from app.core.logging import get_logger
import random

logger = get_logger(__name__)

def create_tables():
    # Create all tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")

def create_sample_data():
    db = SessionLocal()
    try:
        # Create tables first
        create_tables()
        
        # Import models after creating tables
        from app.db.models import Company, TradeData, ProductionData, TaxData, TaxRate
        
        # Create sample companies
        company1 = Company()
        company1.name = "Nigerian Oil Corp"
        company1.sector = "Oil & Gas"
        company1.country = "Nigeria"
        company1.industry_classification = "Petroleum"
        company1.employee_count = 5000
        db.add(company1)
        
        company2 = Company()
        company2.name = "Ghana Mining Ltd"
        company2.sector = "Mining"
        company2.country = "Ghana"
        company2.industry_classification = "Gold Mining"
        company2.employee_count = 2000
        db.add(company2)
        
        company3 = Company()
        company3.name = "Kenya Manufacturing Inc"
        company3.sector = "Manufacturing"
        company3.country = "Kenya"
        company3.industry_classification = "Textiles"
        company3.employee_count = 1500
        db.add(company3)
        
        db.commit()
        db.refresh(company1)
        db.refresh(company2)
        db.refresh(company3)
        
        # Create sample trade data
        for company in [company1, company2, company3]:
            for year in [2022, 2023, 2024]:
                trade_data = TradeData()
                trade_data.company_id = company.id
                trade_data.year = year
                trade_data.import_value = random.randint(1000000, 10000000)
                trade_data.export_value = random.randint(2000000, 15000000)
                trade_data.reported_revenue = random.randint(5000000, 20000000)
                trade_data.average_international_price = random.uniform(50, 200)
                trade_data.country_total_exports = random.randint(100000000, 500000000)
                trade_data.domestic_consumption = random.randint(50000000, 200000000)
                trade_data.average_realized_price = random.uniform(40, 180)
                trade_data.exchange_rate = random.uniform(400, 600)
                db.add(trade_data)
        
        # Create sample production data
        for company in [company1, company2, company3]:
            for year in [2022, 2023, 2024]:
                production_data = ProductionData()
                production_data.company_id = company.id
                production_data.year = year
                production_data.production_volume = random.randint(100000, 1000000)
                production_data.production_value = random.randint(5000000, 25000000)
                production_data.sector_production_data = random.randint(10000000, 50000000)
                db.add(production_data)
        
        # Create sample tax data
        for company in [company1, company2, company3]:
            for year in [2022, 2023, 2024]:
                tax_data = TaxData()
                tax_data.company_id = company.id
                tax_data.year = year
                tax_data.reported_tax = random.randint(500000, 3000000)
                tax_data.expected_tax = random.randint(800000, 4000000)
                tax_data.tax_gap_amount = random.randint(100000, 1000000)
                tax_data.tax_gap_ratio = random.uniform(0.1, 0.4)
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

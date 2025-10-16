#!/usr/bin/env python3
"""
Seed script to populate the database with dummy data for testing.
Run this after setting up the database and running migrations.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import sessionmaker
from app.db.database import engine
from app.db.models import (
    User, Country, Company, TradeData, ProductionData, TaxData, TaxRate, TaxGap
)
from app.core.security import get_password_hash
from app.services.tax_calculator import TaxCalculator
from app.core.logging import setup_logging, get_logger
import random
from datetime import datetime

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Create database session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()


def create_users():
    """Create sample users."""
    logger.info("Creating users...")
    
    # Admin user
    admin_user = User(
        username="admin",
        email="admin@voryn.com",
        hashed_password=get_password_hash("admin123"),
        is_admin=True,
        is_active=True
    )
    db.add(admin_user)
    
    # Regular user
    regular_user = User(
        username="analyst",
        email="analyst@voryn.com",
        hashed_password=get_password_hash("analyst123"),
        is_admin=False,
        is_active=True
    )
    db.add(regular_user)
    
    db.commit()
    logger.info("Users created successfully")


def create_countries():
    """Create sample countries."""
    logger.info("Creating countries...")
    
    countries_data = [
        {"code": "NGA", "name": "Nigeria", "region": "Africa"},
        {"code": "GHA", "name": "Ghana", "region": "Africa"},
        {"code": "KEN", "name": "Kenya", "region": "Africa"},
        {"code": "ZAF", "name": "South Africa", "region": "Africa"},
        {"code": "EGY", "name": "Egypt", "region": "Africa"},
    ]
    
    for country_data in countries_data:
        country = Country(**country_data)
        db.add(country)
    
    db.commit()
    logger.info("Countries created successfully")


def create_companies():
    """Create sample companies."""
    logger.info("Creating companies...")
    
    # Get countries
    countries = db.query(Country).all()
    country_map = {country.code: country.id for country in countries}
    
    companies_data = [
        {
            "name": "Nigerian Oil Corporation",
            "registration_number": "NOC001",
            "country_id": country_map["NGA"],
            "sector": "oil"
        },
        {
            "name": "Ghana Mining Ltd",
            "registration_number": "GML002",
            "country_id": country_map["GHA"],
            "sector": "mining"
        },
        {
            "name": "Kenya Manufacturing Co",
            "registration_number": "KMC003",
            "country_id": country_map["KEN"],
            "sector": "manufacturing"
        },
        {
            "name": "South African Steel Works",
            "registration_number": "SASW004",
            "country_id": country_map["ZAF"],
            "sector": "manufacturing"
        },
        {
            "name": "Egypt Petroleum",
            "registration_number": "EP005",
            "country_id": country_map["EGY"],
            "sector": "oil"
        },
        {
            "name": "West African Gold Mines",
            "registration_number": "WAGM006",
            "country_id": country_map["GHA"],
            "sector": "mining"
        },
        {
            "name": "Nigerian Textiles Ltd",
            "registration_number": "NTL007",
            "country_id": country_map["NGA"],
            "sector": "manufacturing"
        },
        {
            "name": "Kenya Tea Plantations",
            "registration_number": "KTP008",
            "country_id": country_map["KEN"],
            "sector": "manufacturing"
        }
    ]
    
    for company_data in companies_data:
        company = Company(**company_data)
        db.add(company)
    
    db.commit()
    logger.info("Companies created successfully")


def create_tax_rates():
    """Create sample tax rates."""
    logger.info("Creating tax rates...")
    
    countries = db.query(Country).all()
    years = [2020, 2021, 2022, 2023]
    
    for country in countries:
        for year in years:
            # Base corporate tax rate varies by country
            base_rates = {
                "NGA": 30.0,  # Nigeria
                "GHA": 25.0,  # Ghana
                "KEN": 30.0,  # Kenya
                "ZAF": 28.0,  # South Africa
                "EGY": 22.5,  # Egypt
            }
            
            corporate_rate = base_rates.get(country.code, 25.0)
            vat_rate = 15.0  # Standard VAT rate
            
            # Sector-specific rates for oil and mining
            sector_rate = None
            if country.code in ["NGA", "EGY"]:  # Oil-producing countries
                sector_rate = corporate_rate + 5.0  # Higher rate for oil
            elif country.code in ["GHA", "ZAF"]:  # Mining countries
                sector_rate = corporate_rate + 3.0  # Higher rate for mining
            
            tax_rate = TaxRate(
                country_id=country.id,
                year=year,
                corporate_tax_rate=corporate_rate,
                vat_rate=vat_rate,
                sector_specific_rate=sector_rate
            )
            db.add(tax_rate)
    
    db.commit()
    logger.info("Tax rates created successfully")


def create_trade_data():
    """Create sample trade data."""
    logger.info("Creating trade data...")
    
    companies = db.query(Company).all()
    years = [2020, 2021, 2022, 2023]
    
    for company in companies:
        for year in years:
            # Generate realistic trade values based on sector
            base_values = {
                "oil": (50000000, 200000000),      # $50M - $200M
                "mining": (30000000, 150000000),   # $30M - $150M
                "manufacturing": (10000000, 80000000)  # $10M - $80M
            }
            
            min_val, max_val = base_values.get(company.sector, (10000000, 50000000))
            total_trade = random.randint(min_val, max_val)
            
            # Split between imports and exports
            import_ratio = random.uniform(0.3, 0.7)
            import_value = total_trade * import_ratio
            export_value = total_trade * (1 - import_ratio)
            
            trade_data = TradeData(
                company_id=company.id,
                year=year,
                import_value=import_value,
                export_value=export_value,
                total_trade_value=total_trade,
                currency="USD",
                data_source="UN Comtrade"
            )
            db.add(trade_data)
    
    db.commit()
    logger.info("Trade data created successfully")


def create_production_data():
    """Create sample production data."""
    logger.info("Creating production data...")
    
    companies = db.query(Company).all()
    years = [2020, 2021, 2022, 2023]
    
    for company in companies:
        for year in years:
            # Generate production data based on sector
            if company.sector == "oil":
                volume = random.randint(1000000, 5000000)  # barrels
                unit = "barrels"
                price_per_unit = random.uniform(60, 100)  # USD per barrel
            elif company.sector == "mining":
                volume = random.randint(100000, 1000000)  # tons
                unit = "tons"
                price_per_unit = random.uniform(1000, 5000)  # USD per ton
            else:  # manufacturing
                volume = random.randint(10000, 100000)  # units
                unit = "units"
                price_per_unit = random.uniform(100, 1000)  # USD per unit
            
            production_value = volume * price_per_unit
            
            production_data = ProductionData(
                company_id=company.id,
                year=year,
                production_volume=volume,
                production_unit=unit,
                production_value=production_value,
                currency="USD",
                data_source="Industry Reports"
            )
            db.add(production_data)
    
    db.commit()
    logger.info("Production data created successfully")


def create_tax_data():
    """Create sample tax data."""
    logger.info("Creating tax data...")
    
    companies = db.query(Company).all()
    years = [2020, 2021, 2022, 2023]
    
    for company in companies:
        for year in years:
            # Get trade data to base revenue on
            trade_data = db.query(TradeData).filter(
                TradeData.company_id == company.id,
                TradeData.year == year
            ).first()
            
            if trade_data:
                # Revenue is typically 80-120% of trade value
                revenue_multiplier = random.uniform(0.8, 1.2)
                reported_revenue = trade_data.total_trade_value * revenue_multiplier
                
                # Tax paid is typically 15-35% of revenue (varies by country/sector)
                tax_rate_multiplier = random.uniform(0.15, 0.35)
                reported_tax = reported_revenue * tax_rate_multiplier
                
                # Add some variation to make some companies underreport
                if random.random() < 0.3:  # 30% chance of underreporting
                    reported_tax *= random.uniform(0.5, 0.9)  # Underreport by 10-50%
                
                tax_data = TaxData(
                    company_id=company.id,
                    year=year,
                    reported_tax_paid=reported_tax,
                    reported_revenue=reported_revenue,
                    currency="USD",
                    data_source="Tax Authority"
                )
                db.add(tax_data)
    
    db.commit()
    logger.info("Tax data created successfully")


def calculate_tax_gaps():
    """Calculate tax gaps for all companies and years."""
    logger.info("Calculating tax gaps...")
    
    calculator = TaxCalculator(db)
    companies = db.query(Company).all()
    years = [2020, 2021, 2022, 2023]
    
    calculated_count = 0
    error_count = 0
    
    for company in companies:
        for year in years:
            try:
                tax_gap = calculator.calculate_tax_gap(company.id, year)
                if tax_gap:
                    calculated_count += 1
            except Exception as e:
                logger.warning(f"Error calculating tax gap for company {company.id}, year {year}: {str(e)}")
                error_count += 1
    
    logger.info(f"Tax gaps calculated: {calculated_count} successful, {error_count} errors")


def main():
    """Main seeding function."""
    logger.info("Starting database seeding...")
    
    try:
        create_users()
        create_countries()
        create_companies()
        create_tax_rates()
        create_trade_data()
        create_production_data()
        create_tax_data()
        calculate_tax_gaps()
        
        logger.info("Database seeding completed successfully!")
        
        # Print summary
        user_count = db.query(User).count()
        country_count = db.query(Country).count()
        company_count = db.query(Company).count()
        tax_gap_count = db.query(TaxGap).count()
        
        print(f"\n=== Seeding Summary ===")
        print(f"Users created: {user_count}")
        print(f"Countries created: {country_count}")
        print(f"Companies created: {company_count}")
        print(f"Tax gaps calculated: {tax_gap_count}")
        print(f"\nDefault credentials:")
        print(f"Admin: admin / admin123")
        print(f"Analyst: analyst / analyst123")
        print(f"\nAPI available at: http://localhost:8000")
        print(f"API docs at: http://localhost:8000/docs")
        
    except Exception as e:
        logger.error(f"Error during seeding: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.database import get_db
from app.db.models import Company, Country, TradeData, ProductionData, TaxData, TaxGap
from app.schemas.company import (
    CompanyCreate, CompanyUpdate, CompanyResponse, CompanyInsights,
    TradeDataCreate, TradeDataResponse,
    ProductionDataCreate, ProductionDataResponse,
    TaxDataCreate, TaxDataResponse,
    TaxGapResponse, TaxGapSummary
)
from app.api.deps import get_current_user, get_current_admin_user
from app.services.tax_calculator import TaxCalculator
from app.services.data_ingestion import DataIngestionService
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/", response_model=List[CompanyResponse])
def get_companies(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    sector: Optional[str] = Query(None),
    country_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get list of companies with optional filtering."""
    query = db.query(Company)
    
    if sector:
        query = query.filter(Company.sector == sector)
    if country_id:
        query = query.filter(Company.country_id == country_id)
    
    companies = query.offset(skip).limit(limit).all()
    return companies


@router.get("/{company_id}", response_model=CompanyResponse)
def get_company(
    company_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get a specific company by ID."""
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    return company


@router.post("/", response_model=CompanyResponse)
def create_company(
    company_data: CompanyCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    """Create a new company."""
    # Check if company already exists
    existing_company = db.query(Company).filter(
        Company.registration_number == company_data.registration_number
    ).first()
    
    if existing_company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Company with this registration number already exists"
        )
    
    # Verify country exists
    country = db.query(Country).filter(Country.id == company_data.country_id).first()
    if not country:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Country not found"
        )
    
    company = Company(**company_data.dict())
    db.add(company)
    db.commit()
    db.refresh(company)
    
    logger.info(f"Created company: {company.name} (ID: {company.id})")
    return company


@router.put("/{company_id}", response_model=CompanyResponse)
def update_company(
    company_id: int,
    company_data: CompanyUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    """Update a company."""
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    update_data = company_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(company, field, value)
    
    db.commit()
    db.refresh(company)
    
    logger.info(f"Updated company: {company.name} (ID: {company.id})")
    return company


@router.delete("/{company_id}")
def delete_company(
    company_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    """Delete a company (soft delete)."""
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    company.is_active = False
    db.commit()
    
    logger.info(f"Soft deleted company: {company.name} (ID: {company.id})")
    return {"message": "Company deleted successfully"}


@router.get("/{company_id}/insights", response_model=CompanyInsights)
def get_company_insights(
    company_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get comprehensive insights for a company."""
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    # Get latest tax gap
    latest_tax_gap = db.query(TaxGap).filter(
        TaxGap.company_id == company_id
    ).order_by(TaxGap.year.desc()).first()
    
    # Get all trade data
    trade_data = db.query(TradeData).filter(
        TradeData.company_id == company_id
    ).order_by(TradeData.year.desc()).all()
    
    # Get all production data
    production_data = db.query(ProductionData).filter(
        ProductionData.company_id == company_id
    ).order_by(ProductionData.year.desc()).all()
    
    # Get all tax data
    tax_data = db.query(TaxData).filter(
        TaxData.company_id == company_id
    ).order_by(TaxData.year.desc()).all()
    
    # Get all tax gaps
    tax_gaps = db.query(TaxGap).filter(
        TaxGap.company_id == company_id
    ).order_by(TaxGap.year.desc()).all()
    
    return CompanyInsights(
        company=company,
        latest_tax_gap=latest_tax_gap,
        trade_data=trade_data,
        production_data=production_data,
        tax_data=tax_data,
        tax_gaps=tax_gaps
    )


@router.post("/{company_id}/facts/trade", response_model=TradeDataResponse)
def add_trade_data(
    company_id: int,
    trade_data: TradeDataCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    """Add trade data for a company."""
    # Verify company exists
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    # Check if data already exists for this year
    existing = db.query(TradeData).filter(
        TradeData.company_id == company_id,
        TradeData.year == trade_data.year
    ).first()
    
    if existing:
        # Update existing record
        for field, value in trade_data.dict().items():
            if field != "company_id" and hasattr(existing, field):
                setattr(existing, field, value)
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # Create new record
        trade_record = TradeData(company_id=company_id, **trade_data.dict())
        db.add(trade_record)
        db.commit()
        db.refresh(trade_record)
        return trade_record


@router.post("/{company_id}/facts/production", response_model=ProductionDataResponse)
def add_production_data(
    company_id: int,
    production_data: ProductionDataCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    """Add production data for a company."""
    # Verify company exists
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    # Check if data already exists for this year
    existing = db.query(ProductionData).filter(
        ProductionData.company_id == company_id,
        ProductionData.year == production_data.year
    ).first()
    
    if existing:
        # Update existing record
        for field, value in production_data.dict().items():
            if field != "company_id" and hasattr(existing, field):
                setattr(existing, field, value)
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # Create new record
        production_record = ProductionData(company_id=company_id, **production_data.dict())
        db.add(production_record)
        db.commit()
        db.refresh(production_record)
        return production_record


@router.post("/{company_id}/facts/tax", response_model=TaxDataResponse)
def add_tax_data(
    company_id: int,
    tax_data: TaxDataCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    """Add tax data for a company."""
    # Verify company exists
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    # Check if data already exists for this year
    existing = db.query(TaxData).filter(
        TaxData.company_id == company_id,
        TaxData.year == tax_data.year
    ).first()
    
    if existing:
        # Update existing record
        for field, value in tax_data.dict().items():
            if field != "company_id" and hasattr(existing, field):
                setattr(existing, field, value)
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # Create new record
        tax_record = TaxData(company_id=company_id, **tax_data.dict())
        db.add(tax_record)
        db.commit()
        db.refresh(tax_record)
        return tax_record

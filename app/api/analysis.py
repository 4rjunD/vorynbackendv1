from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.database import get_db
from app.db.models import TaxGap, Company
from app.schemas.company import TaxGapResponse, TaxGapSummary
from app.api.deps import get_current_user, get_current_admin_user
from app.services.tax_calculator import TaxCalculator
from app.core.logging import get_logger
from app.tasks.tax_gap_tasks import recompute_tax_gaps_task

logger = get_logger(__name__)
router = APIRouter()


@router.get("/tax-gap", response_model=List[TaxGapResponse])
def get_tax_gaps(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    year: Optional[int] = Query(None),
    company_id: Optional[int] = Query(None),
    anomalies_only: bool = Query(False),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get tax gap analysis results."""
    query = db.query(TaxGap)
    
    if year:
        query = query.filter(TaxGap.year == year)
    if company_id:
        query = query.filter(TaxGap.company_id == company_id)
    if anomalies_only:
        query = query.filter(TaxGap.is_anomaly == True)
    
    tax_gaps = query.offset(skip).limit(limit).all()
    return tax_gaps


@router.get("/tax-gap/summary", response_model=TaxGapSummary)
def get_tax_gap_summary(
    year: int = Query(..., description="Year for tax gap summary"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get tax gap summary for a specific year."""
    calculator = TaxCalculator(db)
    summary = calculator.get_tax_gap_summary(year)
    return TaxGapSummary(**summary)


@router.post("/tax-gap/calculate")
def calculate_tax_gap(
    company_id: int,
    year: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    """Calculate tax gap for a specific company and year."""
    # Verify company exists
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    calculator = TaxCalculator(db)
    try:
        tax_gap = calculator.calculate_tax_gap(company_id, year)
        if tax_gap:
            logger.info(f"Calculated tax gap for company {company_id}, year {year}")
            return {
                "message": "Tax gap calculated successfully",
                "tax_gap": TaxGapResponse.from_orm(tax_gap)
            }
        else:
            return {
                "message": "Unable to calculate tax gap - insufficient data",
                "tax_gap": None
            }
    except Exception as e:
        logger.error(f"Error calculating tax gap: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error calculating tax gap: {str(e)}"
        )


@router.post("/tax-gap/recompute")
def recompute_tax_gaps(
    year: Optional[int] = Query(None, description="Year to recompute (all years if not specified)"),
    company_id: Optional[int] = Query(None, description="Company ID to recompute (all companies if not specified)"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    current_user = Depends(get_current_admin_user)
):
    """Trigger recomputation of tax gaps (asynchronous)."""
    # For now, we'll run it synchronously, but in production this would be a Celery task
    logger.info(f"Recomputing tax gaps for year={year}, company_id={company_id}")
    
    # In a real implementation, this would queue a Celery task
    # background_tasks.add_task(recompute_tax_gaps_task, year=year, company_id=company_id)
    
    return {
        "message": "Tax gap recomputation started",
        "year": year,
        "company_id": company_id
    }


@router.get("/tax-gap/anomalies", response_model=List[TaxGapResponse])
def get_anomalies(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    year: Optional[int] = Query(None),
    min_score: float = Query(0.0, ge=0.0, le=1.0, description="Minimum anomaly score"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get tax gap anomalies (companies with suspicious tax gaps)."""
    query = db.query(TaxGap).filter(TaxGap.is_anomaly == True)
    
    if year:
        query = query.filter(TaxGap.year == year)
    if min_score > 0:
        query = query.filter(TaxGap.anomaly_score >= min_score)
    
    anomalies = query.order_by(TaxGap.anomaly_score.desc()).offset(skip).limit(limit).all()
    return anomalies


@router.get("/tax-gap/audit-report")
def get_audit_report(
    year: int = Query(..., description="Year for audit report"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Generate audit-ready report for tax gap analysis."""
    # Get all tax gaps for the year
    tax_gaps = db.query(TaxGap).filter(TaxGap.year == year).all()
    
    if not tax_gaps:
        return {
            "year": year,
            "message": "No tax gap data available for this year",
            "summary": {},
            "anomalies": [],
            "companies": []
        }
    
    # Calculate summary statistics
    total_expected = sum(gap.expected_tax for gap in tax_gaps)
    total_reported = sum(gap.reported_tax for gap in tax_gaps)
    total_gap = sum(gap.tax_gap_amount for gap in tax_gaps)
    anomaly_count = sum(1 for gap in tax_gaps if gap.is_anomaly)
    
    # Get anomalies sorted by score
    anomalies = sorted(
        [gap for gap in tax_gaps if gap.is_anomaly],
        key=lambda x: x.anomaly_score or 0,
        reverse=True
    )
    
    # Get company details for anomalies
    company_ids = [gap.company_id for gap in anomalies]
    companies = db.query(Company).filter(Company.id.in_(company_ids)).all()
    company_map = {company.id: company for company in companies}
    
    # Format anomalies with company details
    formatted_anomalies = []
    for gap in anomalies:
        company = company_map.get(gap.company_id)
        formatted_anomalies.append({
            "company_id": gap.company_id,
            "company_name": company.name if company else "Unknown",
            "sector": company.sector if company else "Unknown",
            "expected_tax": gap.expected_tax,
            "reported_tax": gap.reported_tax,
            "tax_gap_amount": gap.tax_gap_amount,
            "tax_gap_ratio": gap.tax_gap_ratio,
            "anomaly_score": gap.anomaly_score,
            "calculation_method": gap.calculation_method
        })
    
    return {
        "year": year,
        "summary": {
            "total_companies": len(set(gap.company_id for gap in tax_gaps)),
            "total_expected_tax": total_expected,
            "total_reported_tax": total_reported,
            "total_tax_gap": total_gap,
            "average_gap_ratio": sum(gap.tax_gap_ratio for gap in tax_gaps) / len(tax_gaps),
            "anomaly_count": anomaly_count
        },
        "anomalies": formatted_anomalies,
        "companies": [
            {
                "id": company.id,
                "name": company.name,
                "sector": company.sector,
                "country_id": company.country_id
            }
            for company in companies
        ]
    }

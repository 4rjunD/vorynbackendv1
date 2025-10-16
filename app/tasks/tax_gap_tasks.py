from celery import current_task
from sqlalchemy.orm import sessionmaker
from app.db.database import engine
from app.db.models import Company, TaxGap
from app.services.tax_calculator import TaxCalculator
from app.core.logging import get_logger
from app.tasks.celery_app import celery_app

logger = get_logger(__name__)

# Create database session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@celery_app.task(bind=True)
def recompute_tax_gaps_task(self, year=None, company_id=None):
    """Recompute tax gaps for specified year and/or company."""
    db = SessionLocal()
    try:
        # Build query
        query = db.query(Company)
        if company_id:
            query = query.filter(Company.id == company_id)
        
        companies = query.all()
        total_companies = len(companies)
        
        logger.info(f"Starting tax gap recomputation for {total_companies} companies")
        
        calculator = TaxCalculator(db)
        processed = 0
        errors = 0
        
        for company in companies:
            try:
                # Update task progress
                self.update_state(
                    state="PROGRESS",
                    meta={
                        "current": processed,
                        "total": total_companies,
                        "status": f"Processing company {company.name}"
                    }
                )
                
                # Calculate tax gap for each year
                if year:
                    years_to_process = [year]
                else:
                    # Get all years with data for this company
                    years = db.query(TaxGap.year).filter(
                        TaxGap.company_id == company.id
                    ).distinct().all()
                    years_to_process = [y[0] for y in years]
                
                for year_to_process in years_to_process:
                    try:
                        calculator.calculate_tax_gap(company.id, year_to_process)
                    except Exception as e:
                        logger.error(f"Error calculating tax gap for company {company.id}, year {year_to_process}: {str(e)}")
                        errors += 1
                
                processed += 1
                
            except Exception as e:
                logger.error(f"Error processing company {company.id}: {str(e)}")
                errors += 1
                processed += 1
        
        logger.info(f"Completed tax gap recomputation. Processed: {processed}, Errors: {errors}")
        
        return {
            "status": "completed",
            "processed": processed,
            "total": total_companies,
            "errors": errors
        }
        
    except Exception as e:
        logger.error(f"Tax gap recomputation failed: {str(e)}")
        self.update_state(
            state="FAILURE",
            meta={"error": str(e)}
        )
        raise
    finally:
        db.close()


@celery_app.task
def cleanup_old_data_task(days_old=365):
    """Clean up old data (placeholder for future implementation)."""
    logger.info(f"Cleanup task triggered for data older than {days_old} days")
    # Implementation would go here
    return {"status": "completed", "message": "Cleanup completed"}


@celery_app.task
def data_validation_task():
    """Run data validation checks (placeholder for future implementation)."""
    logger.info("Data validation task triggered")
    # Implementation would go here
    return {"status": "completed", "message": "Validation completed"}

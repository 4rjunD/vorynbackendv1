from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CountryBase(BaseModel):
    code: str
    name: str
    region: str


class CountryCreate(CountryBase):
    pass


class CountryResponse(CountryBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class CompanyBase(BaseModel):
    name: str
    registration_number: str
    country_id: int
    sector: str


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    registration_number: Optional[str] = None
    country_id: Optional[int] = None
    sector: Optional[str] = None
    is_active: Optional[bool] = None


class CompanyResponse(CompanyBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    country: CountryResponse
    
    class Config:
        from_attributes = True


class TradeDataBase(BaseModel):
    year: int
    import_value: float = 0.0
    export_value: float = 0.0
    total_trade_value: float
    currency: str = "USD"
    data_source: str


class TradeDataCreate(TradeDataBase):
    company_id: int


class TradeDataResponse(TradeDataBase):
    id: int
    company_id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ProductionDataBase(BaseModel):
    year: int
    production_volume: float
    production_unit: str
    production_value: float
    currency: str = "USD"
    data_source: str


class ProductionDataCreate(ProductionDataBase):
    company_id: int


class ProductionDataResponse(ProductionDataBase):
    id: int
    company_id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class TaxRateBase(BaseModel):
    country_id: int
    year: int
    corporate_tax_rate: float
    vat_rate: float
    sector_specific_rate: Optional[float] = None
    currency: str = "USD"


class TaxRateCreate(TaxRateBase):
    pass


class TaxRateResponse(TaxRateBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class TaxDataBase(BaseModel):
    year: int
    reported_tax_paid: float
    reported_revenue: float
    currency: str = "USD"
    data_source: str


class TaxDataCreate(TaxDataBase):
    company_id: int


class TaxDataResponse(TaxDataBase):
    id: int
    company_id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class TaxGapBase(BaseModel):
    year: int
    expected_tax: float
    reported_tax: float
    tax_gap_amount: float
    tax_gap_ratio: float
    is_anomaly: bool = False
    anomaly_score: Optional[float] = None
    calculation_method: str
    notes: Optional[str] = None


class TaxGapCreate(TaxGapBase):
    company_id: int


class TaxGapResponse(TaxGapBase):
    id: int
    company_id: int
    created_at: datetime
    updated_at: Optional[datetime]
    company: CompanyResponse
    
    class Config:
        from_attributes = True


class CompanyInsights(BaseModel):
    company: CompanyResponse
    latest_tax_gap: Optional[TaxGapResponse]
    trade_data: List[TradeDataResponse]
    production_data: List[ProductionDataResponse]
    tax_data: List[TaxDataResponse]
    tax_gaps: List[TaxGapResponse]


class TaxGapSummary(BaseModel):
    total_companies: int
    companies_with_gaps: int
    total_expected_tax: float
    total_reported_tax: float
    total_tax_gap: float
    average_gap_ratio: float
    anomaly_count: int
    year: int

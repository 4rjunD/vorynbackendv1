from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Country(Base):
    __tablename__ = "countries"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(3), unique=True, index=True, nullable=False)  # ISO country code
    name = Column(String(100), nullable=False)
    region = Column(String(50), nullable=False)  # e.g., "Africa", "Asia"
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Company(Base):
    __tablename__ = "companies"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    registration_number = Column(String(50), unique=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    sector = Column(String(50), nullable=False, index=True)  # oil, mining, manufacturing
    industry_classification = Column(String(100), nullable=True)  # More detailed industry classification
    employee_count = Column(Integer, nullable=True)  # Employee count
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    country = relationship("Country", back_populates="companies")
    trade_data = relationship("TradeData", back_populates="company")
    production_data = relationship("ProductionData", back_populates="company")
    tax_data = relationship("TaxData", back_populates="company")
    tax_gaps = relationship("TaxGap", back_populates="company")
    external_data = relationship("ExternalData", back_populates="company")
    ml_features = relationship("MLFeatures", back_populates="company")


class TradeData(Base):
    __tablename__ = "trade_data"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    import_value = Column(Float, default=0.0)
    export_value = Column(Float, default=0.0)
    total_trade_value = Column(Float, nullable=False)
    reported_revenue = Column(Float, nullable=True)  # Reported revenue/sales
    average_international_price = Column(Float, nullable=True)  # Average international price of product
    country_total_exports = Column(Float, nullable=True)  # Country's total exports of that product
    domestic_consumption = Column(Float, nullable=True)  # Domestic consumption
    average_realized_price = Column(Float, nullable=True)  # Average realized price
    exchange_rate = Column(Float, nullable=True)  # Exchange rate (local/USD)
    currency = Column(String(3), default="USD")
    data_source = Column(String(100), nullable=False)  # e.g., "UN Comtrade", "Custom"
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    company = relationship("Company", back_populates="trade_data")
    
    __table_args__ = (
        Index('idx_company_year', 'company_id', 'year'),
    )


class ProductionData(Base):
    __tablename__ = "production_data"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    production_volume = Column(Float, nullable=False)
    production_unit = Column(String(20), nullable=False)  # e.g., "barrels", "tons", "units"
    production_value = Column(Float, nullable=False)
    sector_production_data = Column(Float, nullable=True)  # Production data for the sector
    currency = Column(String(3), default="USD")
    data_source = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    company = relationship("Company", back_populates="production_data")
    
    __table_args__ = (
        Index('idx_company_year_prod', 'company_id', 'year'),
    )


class TaxRate(Base):
    __tablename__ = "tax_rates"
    
    id = Column(Integer, primary_key=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    corporate_tax_rate = Column(Float, nullable=False)  # as percentage
    vat_rate = Column(Float, nullable=False)  # as percentage
    sector_specific_rate = Column(Float, nullable=True)  # for oil/mining sectors
    royalty_rate = Column(Float, nullable=True)  # Royalty rates (oil/mining)
    petroleum_profit_tax_rate = Column(Float, nullable=True)  # Petroleum profit tax rate (for upstream)
    withholding_tax_rate = Column(Float, nullable=True)  # Withholding tax rate
    local_content_levy_rate = Column(Float, nullable=True)  # Local content levy rate
    currency = Column(String(3), default="USD")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    country = relationship("Country")
    
    __table_args__ = (
        Index('idx_country_year_tax', 'country_id', 'year'),
    )


class TaxData(Base):
    __tablename__ = "tax_data"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    reported_tax_paid = Column(Float, nullable=False)
    reported_revenue = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    data_source = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    company = relationship("Company", back_populates="tax_data")
    
    __table_args__ = (
        Index('idx_company_year_tax_data', 'company_id', 'year'),
    )


class TaxGap(Base):
    __tablename__ = "tax_gaps"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    expected_tax = Column(Float, nullable=False)
    reported_tax = Column(Float, nullable=False)
    tax_gap_amount = Column(Float, nullable=False)
    tax_gap_ratio = Column(Float, nullable=False)  # gap as percentage of expected
    is_anomaly = Column(Boolean, default=False)
    anomaly_score = Column(Float, nullable=True)  # 0-1 scale
    calculation_method = Column(String(50), nullable=False)  # e.g., "trade_based", "production_based"
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    company = relationship("Company", back_populates="tax_gaps")
    
    __table_args__ = (
        Index('idx_company_year_gap', 'company_id', 'year'),
        Index('idx_anomaly', 'is_anomaly'),
    )


class ExternalData(Base):
    __tablename__ = "external_data"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    satellite_gas_flaring = Column(Float, nullable=True)  # Satellite gas flaring (for oil)
    nighttime_lights_intensity = Column(Float, nullable=True)  # Nighttime lights intensity
    port_export_throughput = Column(Float, nullable=True)  # Port export throughput
    employee_count = Column(Integer, nullable=True)  # Employee count
    payroll_data = Column(Float, nullable=True)  # Payroll data
    data_source = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    company = relationship("Company", back_populates="external_data")
    
    __table_args__ = (
        Index('idx_company_year_external', 'company_id', 'year'),
    )


class MLFeatures(Base):
    __tablename__ = "ml_features"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    
    # Feature engineering variables
    revenue_velocity = Column(Float, nullable=True)  # Rate of revenue change
    production_efficiency = Column(Float, nullable=True)  # Production per employee
    trade_intensity = Column(Float, nullable=True)  # Trade value per production unit
    price_variance = Column(Float, nullable=True)  # Price variance from international average
    exchange_rate_impact = Column(Float, nullable=True)  # Exchange rate impact on revenue
    sector_performance_ratio = Column(Float, nullable=True)  # Company vs sector performance
    compliance_trend = Column(Float, nullable=True)  # Historical compliance trend
    risk_score = Column(Float, nullable=True)  # ML-calculated risk score
    anomaly_score = Column(Float, nullable=True)  # ML anomaly detection score
    
    # Model predictions
    predicted_revenue = Column(Float, nullable=True)
    predicted_tax = Column(Float, nullable=True)
    confidence_interval_lower = Column(Float, nullable=True)
    confidence_interval_upper = Column(Float, nullable=True)
    
    # Model metadata
    model_version = Column(String(50), nullable=True)
    feature_importance_scores = Column(Text, nullable=True)  # JSON string of feature importance
    model_explanation = Column(Text, nullable=True)  # SHAP/LIME explanations
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    company = relationship("Company", back_populates="ml_features")
    
    __table_args__ = (
        Index('idx_company_year_ml', 'company_id', 'year'),
    )


class ModelPerformance(Base):
    __tablename__ = "model_performance"
    
    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False)
    model_version = Column(String(50), nullable=False)
    year = Column(Integer, nullable=False)
    
    # Performance metrics
    accuracy = Column(Float, nullable=True)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    roc_auc = Column(Float, nullable=True)
    mse = Column(Float, nullable=True)
    mae = Column(Float, nullable=True)
    r2_score = Column(Float, nullable=True)
    
    # Model metadata
    training_samples = Column(Integer, nullable=True)
    test_samples = Column(Integer, nullable=True)
    feature_count = Column(Integer, nullable=True)
    training_time_seconds = Column(Float, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index('idx_model_year', 'model_name', 'year'),
    )


# Add back_populates for Country
Country.companies = relationship("Company", back_populates="country")

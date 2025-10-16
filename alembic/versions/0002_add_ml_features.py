"""Add ML features and external data tables

Revision ID: 0002_add_ml_features
Revises: 0001_initial_migration
Create Date: 2024-01-01 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0002_add_ml_features'
down_revision = '0001_initial_migration'
branch_labels = None
depends_on = None


def upgrade():
    # Add new columns to companies table
    op.add_column('companies', sa.Column('industry_classification', sa.String(100), nullable=True))
    op.add_column('companies', sa.Column('employee_count', sa.Integer(), nullable=True))
    
    # Add new columns to trade_data table
    op.add_column('trade_data', sa.Column('reported_revenue', sa.Float(), nullable=True))
    op.add_column('trade_data', sa.Column('average_international_price', sa.Float(), nullable=True))
    op.add_column('trade_data', sa.Column('country_total_exports', sa.Float(), nullable=True))
    op.add_column('trade_data', sa.Column('domestic_consumption', sa.Float(), nullable=True))
    op.add_column('trade_data', sa.Column('average_realized_price', sa.Float(), nullable=True))
    op.add_column('trade_data', sa.Column('exchange_rate', sa.Float(), nullable=True))
    
    # Add new columns to production_data table
    op.add_column('production_data', sa.Column('sector_production_data', sa.Float(), nullable=True))
    
    # Add new columns to tax_rates table
    op.add_column('tax_rates', sa.Column('royalty_rate', sa.Float(), nullable=True))
    op.add_column('tax_rates', sa.Column('petroleum_profit_tax_rate', sa.Float(), nullable=True))
    op.add_column('tax_rates', sa.Column('withholding_tax_rate', sa.Float(), nullable=True))
    op.add_column('tax_rates', sa.Column('local_content_levy_rate', sa.Float(), nullable=True))
    
    # Create external_data table
    op.create_table('external_data',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('satellite_gas_flaring', sa.Float(), nullable=True),
        sa.Column('nighttime_lights_intensity', sa.Float(), nullable=True),
        sa.Column('port_export_throughput', sa.Float(), nullable=True),
        sa.Column('employee_count', sa.Integer(), nullable=True),
        sa.Column('payroll_data', sa.Float(), nullable=True),
        sa.Column('data_source', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_company_year_external', 'external_data', ['company_id', 'year'], unique=False)
    
    # Create ml_features table
    op.create_table('ml_features',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('revenue_velocity', sa.Float(), nullable=True),
        sa.Column('production_efficiency', sa.Float(), nullable=True),
        sa.Column('trade_intensity', sa.Float(), nullable=True),
        sa.Column('price_variance', sa.Float(), nullable=True),
        sa.Column('exchange_rate_impact', sa.Float(), nullable=True),
        sa.Column('sector_performance_ratio', sa.Float(), nullable=True),
        sa.Column('compliance_trend', sa.Float(), nullable=True),
        sa.Column('risk_score', sa.Float(), nullable=True),
        sa.Column('anomaly_score', sa.Float(), nullable=True),
        sa.Column('predicted_revenue', sa.Float(), nullable=True),
        sa.Column('predicted_tax', sa.Float(), nullable=True),
        sa.Column('confidence_interval_lower', sa.Float(), nullable=True),
        sa.Column('confidence_interval_upper', sa.Float(), nullable=True),
        sa.Column('model_version', sa.String(50), nullable=True),
        sa.Column('feature_importance_scores', sa.Text(), nullable=True),
        sa.Column('model_explanation', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_company_year_ml', 'ml_features', ['company_id', 'year'], unique=False)
    
    # Create model_performance table
    op.create_table('model_performance',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('model_name', sa.String(100), nullable=False),
        sa.Column('model_version', sa.String(50), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('accuracy', sa.Float(), nullable=True),
        sa.Column('precision', sa.Float(), nullable=True),
        sa.Column('recall', sa.Float(), nullable=True),
        sa.Column('f1_score', sa.Float(), nullable=True),
        sa.Column('roc_auc', sa.Float(), nullable=True),
        sa.Column('mse', sa.Float(), nullable=True),
        sa.Column('mae', sa.Float(), nullable=True),
        sa.Column('r2_score', sa.Float(), nullable=True),
        sa.Column('training_samples', sa.Integer(), nullable=True),
        sa.Column('test_samples', sa.Integer(), nullable=True),
        sa.Column('feature_count', sa.Integer(), nullable=True),
        sa.Column('training_time_seconds', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_model_year', 'model_performance', ['model_name', 'year'], unique=False)


def downgrade():
    # Drop new tables
    op.drop_index('idx_model_year', table_name='model_performance')
    op.drop_table('model_performance')
    op.drop_index('idx_company_year_ml', table_name='ml_features')
    op.drop_table('ml_features')
    op.drop_index('idx_company_year_external', table_name='external_data')
    op.drop_table('external_data')
    
    # Remove new columns from tax_rates table
    op.drop_column('tax_rates', 'local_content_levy_rate')
    op.drop_column('tax_rates', 'withholding_tax_rate')
    op.drop_column('tax_rates', 'petroleum_profit_tax_rate')
    op.drop_column('tax_rates', 'royalty_rate')
    
    # Remove new columns from production_data table
    op.drop_column('production_data', 'sector_production_data')
    
    # Remove new columns from trade_data table
    op.drop_column('trade_data', 'exchange_rate')
    op.drop_column('trade_data', 'average_realized_price')
    op.drop_column('trade_data', 'domestic_consumption')
    op.drop_column('trade_data', 'country_total_exports')
    op.drop_column('trade_data', 'average_international_price')
    op.drop_column('trade_data', 'reported_revenue')
    
    # Remove new columns from companies table
    op.drop_column('companies', 'employee_count')
    op.drop_column('companies', 'industry_classification')

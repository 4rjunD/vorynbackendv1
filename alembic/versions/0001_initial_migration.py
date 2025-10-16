"""Initial migration

Revision ID: 0001
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create users table
    op.create_table('users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=100), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('is_admin', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)

    # Create countries table
    op.create_table('countries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=3), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('region', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_countries_id'), 'countries', ['id'], unique=False)
    op.create_index(op.f('ix_countries_code'), 'countries', ['code'], unique=True)

    # Create companies table
    op.create_table('companies',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('registration_number', sa.String(length=50), nullable=True),
        sa.Column('country_id', sa.Integer(), nullable=False),
        sa.Column('sector', sa.String(length=50), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['country_id'], ['countries.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_companies_id'), 'companies', ['id'], unique=False)
    op.create_index(op.f('ix_companies_name'), 'companies', ['name'], unique=False)
    op.create_index(op.f('ix_companies_registration_number'), 'companies', ['registration_number'], unique=True)
    op.create_index(op.f('ix_companies_sector'), 'companies', ['sector'], unique=False)

    # Create trade_data table
    op.create_table('trade_data',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('import_value', sa.Float(), nullable=True),
        sa.Column('export_value', sa.Float(), nullable=True),
        sa.Column('total_trade_value', sa.Float(), nullable=False),
        sa.Column('currency', sa.String(length=3), nullable=True),
        sa.Column('data_source', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_trade_data_id'), 'trade_data', ['id'], unique=False)
    op.create_index(op.f('ix_trade_data_year'), 'trade_data', ['year'], unique=False)
    op.create_index('idx_company_year', 'trade_data', ['company_id', 'year'], unique=False)

    # Create production_data table
    op.create_table('production_data',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('production_volume', sa.Float(), nullable=False),
        sa.Column('production_unit', sa.String(length=20), nullable=False),
        sa.Column('production_value', sa.Float(), nullable=False),
        sa.Column('currency', sa.String(length=3), nullable=True),
        sa.Column('data_source', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_production_data_id'), 'production_data', ['id'], unique=False)
    op.create_index(op.f('ix_production_data_year'), 'production_data', ['year'], unique=False)
    op.create_index('idx_company_year_prod', 'production_data', ['company_id', 'year'], unique=False)

    # Create tax_rates table
    op.create_table('tax_rates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('country_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('corporate_tax_rate', sa.Float(), nullable=False),
        sa.Column('vat_rate', sa.Float(), nullable=False),
        sa.Column('sector_specific_rate', sa.Float(), nullable=True),
        sa.Column('currency', sa.String(length=3), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['country_id'], ['countries.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tax_rates_id'), 'tax_rates', ['id'], unique=False)
    op.create_index(op.f('ix_tax_rates_year'), 'tax_rates', ['year'], unique=False)
    op.create_index('idx_country_year_tax', 'tax_rates', ['country_id', 'year'], unique=False)

    # Create tax_data table
    op.create_table('tax_data',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('reported_tax_paid', sa.Float(), nullable=False),
        sa.Column('reported_revenue', sa.Float(), nullable=False),
        sa.Column('currency', sa.String(length=3), nullable=True),
        sa.Column('data_source', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tax_data_id'), 'tax_data', ['id'], unique=False)
    op.create_index(op.f('ix_tax_data_year'), 'tax_data', ['year'], unique=False)
    op.create_index('idx_company_year_tax_data', 'tax_data', ['company_id', 'year'], unique=False)

    # Create tax_gaps table
    op.create_table('tax_gaps',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('expected_tax', sa.Float(), nullable=False),
        sa.Column('reported_tax', sa.Float(), nullable=False),
        sa.Column('tax_gap_amount', sa.Float(), nullable=False),
        sa.Column('tax_gap_ratio', sa.Float(), nullable=False),
        sa.Column('is_anomaly', sa.Boolean(), nullable=True),
        sa.Column('anomaly_score', sa.Float(), nullable=True),
        sa.Column('calculation_method', sa.String(length=50), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tax_gaps_id'), 'tax_gaps', ['id'], unique=False)
    op.create_index(op.f('ix_tax_gaps_year'), 'tax_gaps', ['year'], unique=False)
    op.create_index('idx_company_year_gap', 'tax_gaps', ['company_id', 'year'], unique=False)
    op.create_index('idx_anomaly', 'tax_gaps', ['is_anomaly'], unique=False)


def downgrade() -> None:
    op.drop_index('idx_anomaly', table_name='tax_gaps')
    op.drop_index('idx_company_year_gap', table_name='tax_gaps')
    op.drop_index(op.f('ix_tax_gaps_year'), table_name='tax_gaps')
    op.drop_index(op.f('ix_tax_gaps_id'), table_name='tax_gaps')
    op.drop_table('tax_gaps')
    op.drop_index('idx_company_year_tax_data', table_name='tax_data')
    op.drop_index(op.f('ix_tax_data_year'), table_name='tax_data')
    op.drop_index(op.f('ix_tax_data_id'), table_name='tax_data')
    op.drop_table('tax_data')
    op.drop_index('idx_country_year_tax', table_name='tax_rates')
    op.drop_index(op.f('ix_tax_rates_year'), table_name='tax_rates')
    op.drop_index(op.f('ix_tax_rates_id'), table_name='tax_rates')
    op.drop_table('tax_rates')
    op.drop_index('idx_company_year_prod', table_name='production_data')
    op.drop_index(op.f('ix_production_data_year'), table_name='production_data')
    op.drop_index(op.f('ix_production_data_id'), table_name='production_data')
    op.drop_table('production_data')
    op.drop_index('idx_company_year', table_name='trade_data')
    op.drop_index(op.f('ix_trade_data_year'), table_name='trade_data')
    op.drop_index(op.f('ix_trade_data_id'), table_name='trade_data')
    op.drop_table('trade_data')
    op.drop_index(op.f('ix_companies_sector'), table_name='companies')
    op.drop_index(op.f('ix_companies_registration_number'), table_name='companies')
    op.drop_index(op.f('ix_companies_name'), table_name='companies')
    op.drop_index(op.f('ix_companies_id'), table_name='companies')
    op.drop_table('companies')
    op.drop_index(op.f('ix_countries_code'), table_name='countries')
    op.drop_index(op.f('ix_countries_id'), table_name='countries')
    op.drop_table('countries')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_index(op.f('ix_users_username'), table_name='users')
    op.drop_index(op.f('ix_users_id'), table_name='users')
    op.drop_table('users')

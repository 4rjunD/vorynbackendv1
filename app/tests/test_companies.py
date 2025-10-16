import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.db.database import get_db
from app.db.models import User, Country, Company
from app.core.security import get_password_hash

client = TestClient(app)


@pytest.fixture
def test_admin_user(db: Session):
    """Create a test admin user."""
    user = User(
        username="admin",
        email="admin@example.com",
        hashed_password=get_password_hash("admin123"),
        is_active=True,
        is_admin=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def test_country(db: Session):
    """Create a test country."""
    country = Country(
        code="TST",
        name="Test Country",
        region="Test Region"
    )
    db.add(country)
    db.commit()
    db.refresh(country)
    return country


@pytest.fixture
def test_company(db: Session, test_country):
    """Create a test company."""
    company = Company(
        name="Test Company",
        registration_number="TEST001",
        country_id=test_country.id,
        sector="manufacturing",
        is_active=True
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


def get_auth_headers(token):
    """Helper to get authorization headers."""
    return {"Authorization": f"Bearer {token}"}


def test_create_company_success(test_admin_user, test_country):
    """Test successful company creation."""
    # Login as admin
    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": "admin", "password": "admin123"}
    )
    token = login_response.json()["access_token"]
    
    # Create company
    response = client.post(
        "/api/v1/companies/",
        json={
            "name": "New Company",
            "registration_number": "NEW001",
            "country_id": test_country.id,
            "sector": "oil"
        },
        headers=get_auth_headers(token)
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "New Company"
    assert data["sector"] == "oil"


def test_create_company_unauthorized():
    """Test company creation without authentication."""
    response = client.post(
        "/api/v1/companies/",
        json={
            "name": "New Company",
            "registration_number": "NEW001",
            "country_id": 1,
            "sector": "oil"
        }
    )
    assert response.status_code == 401


def test_get_companies(test_company):
    """Test getting list of companies."""
    response = client.get("/api/v1/companies/")
    assert response.status_code == 401  # Requires authentication
    
    # Create a regular user for testing
    from app.db.models import User
    from app.core.security import get_password_hash
    
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("testpassword"),
        is_active=True,
        is_admin=False
    )
    db = next(get_db())
    db.add(user)
    db.commit()
    
    # Login
    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "testpassword"}
    )
    token = login_response.json()["access_token"]
    
    # Get companies
    response = client.get(
        "/api/v1/companies/",
        headers=get_auth_headers(token)
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(company["name"] == "Test Company" for company in data)


def test_get_company_by_id(test_company):
    """Test getting a specific company by ID."""
    # Create a regular user for testing
    from app.db.models import User
    from app.core.security import get_password_hash
    
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("testpassword"),
        is_active=True,
        is_admin=False
    )
    db = next(get_db())
    db.add(user)
    db.commit()
    
    # Login
    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "testpassword"}
    )
    token = login_response.json()["access_token"]
    
    # Get company
    response = client.get(
        f"/api/v1/companies/{test_company.id}",
        headers=get_auth_headers(token)
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Company"
    assert data["id"] == test_company.id


def test_get_company_not_found():
    """Test getting a non-existent company."""
    # Create a regular user for testing
    from app.db.models import User
    from app.core.security import get_password_hash
    
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("testpassword"),
        is_active=True,
        is_admin=False
    )
    db = next(get_db())
    db.add(user)
    db.commit()
    
    # Login
    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "testpassword"}
    )
    token = login_response.json()["access_token"]
    
    # Get non-existent company
    response = client.get(
        "/api/v1/companies/99999",
        headers=get_auth_headers(token)
    )
    assert response.status_code == 404


def test_update_company(test_admin_user, test_company):
    """Test updating a company."""
    # Login as admin
    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": "admin", "password": "admin123"}
    )
    token = login_response.json()["access_token"]
    
    # Update company
    response = client.put(
        f"/api/v1/companies/{test_company.id}",
        json={
            "name": "Updated Company Name",
            "sector": "mining"
        },
        headers=get_auth_headers(token)
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Company Name"
    assert data["sector"] == "mining"


def test_delete_company(test_admin_user, test_company):
    """Test soft deleting a company."""
    # Login as admin
    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": "admin", "password": "admin123"}
    )
    token = login_response.json()["access_token"]
    
    # Delete company
    response = client.delete(
        f"/api/v1/companies/{test_company.id}",
        headers=get_auth_headers(token)
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Company deleted successfully"

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.security import get_password_hash

# Test the password hashing
try:
    hash1 = get_password_hash("admin123")
    hash2 = get_password_hash("analyst123")
    print("Password hashing works!")
    print(f"Admin hash: {hash1[:20]}...")
    print(f"Analyst hash: {hash2[:20]}...")
except Exception as e:
    print(f"Error: {e}")

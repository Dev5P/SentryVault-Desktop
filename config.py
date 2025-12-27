import os

class Config:
    # Database Configuration
    # Replace the values below with your actual MySQL credentials
    DB_HOST = 'localhost'
    DB_USER = 'root'      # Default MySQL user
    DB_PASS = 'password'  # Replace with your MySQL password
    DB_NAME = 'password_manager_db'
    
    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}/{DB_NAME}"
    
    # Encryption Key (For demo purposes, storing here. In prod, use environment variable)
    # This key is used to encrypt/decrypt the stored passwords.
    # YOU MUST KEEP THIS SAFE. IF LOST, DATA CANNOT BE RECOVERED.
    # Generate one using: cryptography.fernet.Fernet.generate_key()
    ENCRYPTION_KEY = b'CHANGE_ME_TO_A_VALID_FERNET_KEY_OR_GENERATE_NEW_ONE' 

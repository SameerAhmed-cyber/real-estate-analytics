import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Database
    SQLALCHEMY_DATABASE_URI ='sqlite:///realestate.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    
    # APIs
    ZILLOW_API_KEY = os.getenv('ZILLOW_API_KEY', 'your-zillow-api-key')
    STRIPE_API_KEY = os.getenv('STRIPE_API_KEY', 'your-stripe-api-key')
    STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET', 'your-webhook-secret')
    
    # App
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-app-secret-key')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
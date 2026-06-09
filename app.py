from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from datetime import datetime, timedelta
import requests
import stripe
import json

from models import db, bcrypt, User, Property, Subscription, PropertyAnalytics
from config import Config
from auth import token_required, admin_required

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
CORS(app)
db.init_app(app)
bcrypt.init_app(app)
jwt = JWTManager(app)

# Stripe
stripe.api_key = app.config['STRIPE_API_KEY']

# Create tables
with app.app_context():
    db.create_all()

# ============================================
# AUTHENTICATION ROUTES
# ============================================

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register new user"""
    data = request.get_json()
    
    # Check if user exists
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'message': 'User already exists'}), 400
    
    # Create new user
    user = User(
        email=data['email'],
        first_name=data.get('first_name'),
        last_name=data.get('last_name'),
        role=data.get('role', 'user')
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    # Create access token
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    return jsonify({
        'message': 'User created successfully',
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user"""
    data = request.get_json()
    
    user = User.query.filter_by(email=data['email']).first()
    
    if not user or not user.check_password(data['password']):
        return jsonify({'message': 'Invalid credentials'}), 401
    
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    return jsonify({
        'message': 'Login successful',
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }), 200

@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user info"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'message': 'User not found'}), 404
    
    return jsonify({'user': user.to_dict()}), 200

@app.route('/api/auth/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user (client-side token removal)"""
    return jsonify({'message': 'Logged out successfully'}), 200

# ============================================
# PROPERTY ROUTES
# ============================================

@app.route('/api/properties', methods=['GET'])
@jwt_required()
def get_properties():
    """Get all properties for current user"""
    user_id = get_jwt_identity()
    
    # Get query parameters for filtering
    city = request.args.get('city')
    state = request.args.get('state')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    bedrooms = request.args.get('bedrooms', type=int)
    
    query = Property.query.filter_by(user_id=user_id)
    
    if city:
        query = query.filter(Property.city.ilike(f'%{city}%'))
    if state:
        query = query.filter(Property.state == state)
    if min_price:
        query = query.filter(Property.price >= min_price)
    if max_price:
        query = query.filter(Property.price <= max_price)
    if bedrooms:
        query = query.filter(Property.bedrooms == bedrooms)
    
    properties = query.all()
    
    return jsonify({
        'properties': [p.to_dict() for p in properties],
        'total': len(properties)
    }), 200

@app.route('/api/properties/<int:property_id>', methods=['GET'])
@jwt_required()
def get_property(property_id):
    """Get single property details"""
    user_id = get_jwt_identity()
    property = Property.query.filter_by(id=property_id, user_id=user_id).first()
    
    if not property:
        return jsonify({'message': 'Property not found'}), 404
    
    # Get analytics
    analytics = PropertyAnalytics.query.filter_by(property_id=property.id).first()
    
    return jsonify({
        'property': property.to_dict(),
        'analytics': analytics.to_dict() if analytics else None
    }), 200

@app.route('/api/properties', methods=['POST'])
@jwt_required()
def create_property():
    """Create new property"""
    user_id = get_jwt_identity()
    data = request.get_json()
    
    property = Property(
        address=data['address'],
        city=data['city'],
        state=data['state'],
        zip_code=data.get('zip_code'),
        price=data['price'],
        bedrooms=data.get('bedrooms'),
        bathrooms=data.get('bathrooms'),
        square_feet=data.get('square_feet'),
        property_type=data.get('property_type'),
        latitude=data.get('latitude'),
        longitude=data.get('longitude'),
        user_id=user_id
    )
    
    # Calculate price per sqft
    if property.square_feet and property.price:
        property.price_per_sqft = property.price / property.square_feet
    
    db.session.add(property)
    db.session.commit()
    
    # Create analytics record
    analytics = PropertyAnalytics(property_id=property.id)
    db.session.add(analytics)
    db.session.commit()
    
    return jsonify({
        'message': 'Property created successfully',
        'property': property.to_dict()
    }), 201

@app.route('/api/properties/<int:property_id>', methods=['PUT'])
@jwt_required()
def update_property(property_id):
    """Update property"""
    user_id = get_jwt_identity()
    property = Property.query.filter_by(id=property_id, user_id=user_id).first()
    
    if not property:
        return jsonify({'message': 'Property not found'}), 404
    
    data = request.get_json()
    
    # Update fields
    for key, value in data.items():
        if hasattr(property, key):
            setattr(property, key, value)
    
    # Recalculate price per sqft
    if property.square_feet and property.price:
        property.price_per_sqft = property.price / property.square_feet
    
    db.session.commit()
    
    return jsonify({
        'message': 'Property updated successfully',
        'property': property.to_dict()
    }), 200

@app.route('/api/properties/<int:property_id>', methods=['DELETE'])
@jwt_required()
def delete_property(property_id):
    """Delete property"""
    user_id = get_jwt_identity()
    property = Property.query.filter_by(id=property_id, user_id=user_id).first()
    
    if not property:
        return jsonify({'message': 'Property not found'}), 404
    
    db.session.delete(property)
    db.session.commit()
    
    return jsonify({'message': 'Property deleted successfully'}), 200

# ============================================
# ZILLOW API INTEGRATION
# ============================================

@app.route('/api/zillow/search', methods=['GET'])
@jwt_required()
def search_zillow():
    """Search properties via Zillow API"""
    location = request.args.get('location')
    
    if not location:
        return jsonify({'message': 'Location required'}), 400
    
    # Simulated Zillow API response (replace with actual API call)
    # In production, use: requests.get('https://api.zillow.com/...')
    
    mock_properties = [
        {
            'address': f'123 Main St, {location}',
            'price': 500000,
            'bedrooms': 3,
            'bathrooms': 2,
            'square_feet': 1800,
            'zillow_id': 'Z123456',
            'latitude': 37.7749,
            'longitude': -122.4194
        },
        {
            'address': f'456 Oak Ave, {location}',
            'price': 750000,
            'bedrooms': 4,
            'bathrooms': 3,
            'square_feet': 2400,
            'zillow_id': 'Z789012',
            'latitude': 37.7849,
            'longitude': -122.4094
        }
    ]
    
    return jsonify({'properties': mock_properties}), 200

@app.route('/api/zillow/property/<zillow_id>', methods=['GET'])
@jwt_required()
def get_zillow_property(zillow_id):
    """Get detailed property info from Zillow"""
    # Simulated detailed response
    property_data = {
        'zillow_id': zillow_id,
        'address': '123 Main St',
        'price': 550000,
        'estimated_value': 565000,
        'rent_estimate': 3200,
        'price_history': [
            {'date': '2023-01-01', 'price': 500000},
            {'date': '2023-06-01', 'price': 525000},
            {'date': '2024-01-01', 'price': 550000}
        ],
        'schools': [
            {'name': 'Washington Elementary', 'rating': 8},
            {'name': 'Lincoln Middle', 'rating': 7}
        ]
    }
    
    return jsonify(property_data), 200

# ============================================
# ANALYTICS DASHBOARD
# ============================================

@app.route('/api/analytics/summary', methods=['GET'])
@jwt_required()
def get_analytics_summary():
    """Get dashboard analytics summary"""
    user_id = get_jwt_identity()
    
    properties = Property.query.filter_by(user_id=user_id).all()
    
    if not properties:
        return jsonify({
            'total_properties': 0,
            'total_value': 0,
            'average_price': 0,
            'properties_by_type': {},
            'monthly_trend': []
        }), 200
    
    total_value = sum(p.price for p in properties)
    avg_price = total_value / len(properties)
    
    # Properties by type
    property_types = {}
    for p in properties:
        ptype = p.property_type or 'Other'
        property_types[ptype] = property_types.get(ptype, 0) + 1
    
    # Monthly trend (last 6 months)
    monthly_trend = []
    for i in range(6):
        month = datetime.now() - timedelta(days=30 * i)
        monthly_trend.append({
            'month': month.strftime('%B'),
            'value': total_value * (0.95 + i * 0.01)
        })
    
    return jsonify({
        'total_properties': len(properties),
        'total_value': total_value,
        'average_price': round(avg_price, 2),
        'properties_by_type': property_types,
        'monthly_trend': monthly_trend
    }), 200

@app.route('/api/analytics/property-performance', methods=['GET'])
@jwt_required()
def get_property_performance():
    """Get property performance metrics"""
    user_id = get_jwt_identity()
    
    properties = Property.query.filter_by(user_id=user_id).all()
    
    performance = []
    for prop in properties:
        analytics = PropertyAnalytics.query.filter_by(property_id=prop.id).first()
        performance.append({
            'address': prop.address,
            'price': prop.price,
            'views': analytics.views if analytics else 0,
            'saves': analytics.saves if analytics else 0,
            'inquiries': analytics.inquiries if analytics else 0,
            'engagement_rate': round(((analytics.views or 0) * 100 / 1000), 2)  # Mock calculation
        })
    
    return jsonify({'performance': performance}), 200

# ============================================
# STRIPE BILLING
# ============================================

@app.route('/api/create-checkout-session', methods=['POST'])
@jwt_required()
def create_checkout_session():
    """Create Stripe checkout session"""
    user_id = get_jwt_identity()
    data = request.get_json()
    plan = data.get('plan', 'pro')
    
    # Price IDs (replace with your Stripe price IDs)
    price_ids = {
        'basic': 'price_basic_xxx',
        'pro': 'price_pro_xxx',
        'enterprise': 'price_enterprise_xxx'
    }
    
    try:
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': price_ids.get(plan),
                'quantity': 1,
            }],
            mode='subscription',
            success_url='https://yourdomain.com/success',
            cancel_url='https://yourdomain.com/cancel',
            metadata={'user_id': user_id}
        )
        
        return jsonify({'sessionId': checkout_session.id}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/webhook/stripe', methods=['POST'])
def stripe_webhook():
    """Handle Stripe webhooks"""
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get('Stripe-Signature')
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, app.config['STRIPE_WEBHOOK_SECRET']
        )
    except ValueError:
        return jsonify({'error': 'Invalid payload'}), 400
    except stripe.error.SignatureVerificationError:
        return jsonify({'error': 'Invalid signature'}), 400
    
    # Handle the event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        handle_successful_subscription(session)
    
    return jsonify({'status': 'success'}), 200

def handle_successful_subscription(session):
    """Handle successful subscription"""
    user_id = session['metadata']['user_id']
    subscription = Subscription(
        user_id=user_id,
        stripe_customer_id=session['customer'],
        stripe_subscription_id=session['subscription'],
        plan=session['metadata'].get('plan', 'pro'),
        status='active',
        current_period_start=datetime.now(),
        current_period_end=datetime.now() + timedelta(days=30)
    )
    
    db.session.add(subscription)
    db.session.commit()

# ============================================
# HEALTH CHECK
# ============================================

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'database': 'connected' if db.engine else 'disconnected'
    }), 200

# ============================================
# RUN APP
# ============================================

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=app.config['DEBUG'])
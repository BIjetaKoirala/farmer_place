cat > README.md << 'EOF'
# Farmer's Marketplace

A Django web app where buyers order fresh produce directly from farmers.

## Features
- Buyer and farmer accounts
- Produce listings with search and filters
- Cart, checkout and order history
- Simulated QR and eSewa payment options

## Run locally
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py runserver

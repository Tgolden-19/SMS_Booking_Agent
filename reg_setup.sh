#!/bin/bash

set -e  # Exit on error

# Variables
DOMAIN="yourdomain.com"   # ← Replace this with your actual domain
EMAIL="your@email.com"    # ← Used for Let's Encrypt registration

echo "🟢 Updating and installing dependencies..."
sudo apt update
sudo apt install -y python3 python3-pip python3-venv nginx certbot python3-certbot-nginx git ufw

echo "🟢 Setting up firewall (UFW)..."
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw --force enable

echo "🟢 Creating Python virtual environment..."
python3 -m venv ~/fastapi-venv
source ~/fastapi-venv/bin/activate

echo "🟢 Installing Python libraries..."
pip install --upgrade pip
pip install fastapi uvicorn python-multipart twilio psycopg2-binary python-dotenv

echo "🟢 Configuring NGINX for $DOMAIN..."
sudo tee /etc/nginx/sites-available/fastapi > /dev/null <<EOF
server {
    listen 80;
    server_name $DOMAIN;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    }
}
EOF

echo "🟢 Enabling NGINX site and restarting..."
sudo ln -s /etc/nginx/sites-available/fastapi /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

echo "🟢 Acquiring SSL certificate with Let's Encrypt..."
sudo certbot --noninteractive --nginx --agree-tos -m $EMAIL -d $DOMAIN

echo "✅ Server setup complete!"
echo "➡ Make sure your FastAPI app is running with:"
echo "   uvicorn app:app --host 127.0.0.1 --port 8000"
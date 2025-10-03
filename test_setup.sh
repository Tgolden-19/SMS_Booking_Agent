#!/bin/bash

# Update system
sudo yum update -y

# Install Python 3 and pip
sudo yum install python3 -y

# Upgrade pip
python3 -m pip install --upgrade pip

# Install virtual environment
python3 -m pip install virtualenv

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install FastAPI, Uvicorn, PostgreSQL driver, dotenv
pip install fastapi uvicorn psycopg2-binary python-dotenv openai pydantic requests twilio python-multipart

# Install PostgreSQL client (optional for testing DB connection)
sudo yum install postgresql -y

# Install NGINX (optional, for later use with HTTPS)
sudo amazon-linux-extras enable nginx1
sudo yum install nginx -y

# Allow port 8000 in firewall (UFW isn't used on Amazon Linux, so we rely on EC2 SGs)
echo "⚠️ Make sure to allow TCP port 8000 in your EC2 Security Group manually."

echo ""
echo "Setup complete. To start your app run:"
echo "source venv/bin/activate"
echo "uvicorn app:app --host 0.0.0.0 --port 8000"
echo "Access to test: curl -X POST 44.203.57.232:8000/test \
 -H "Content-Type: text/plain" \
  --data "Hello, this is a test message""
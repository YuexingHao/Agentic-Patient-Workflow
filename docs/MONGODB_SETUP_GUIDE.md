# MongoDB Setup Guide for Novitas Data Processing Pipeline

This guide provides detailed instructions for setting up MongoDB for the Novitas data processing pipeline. MongoDB is used to store processed and structured data extracted from uploaded files.

## Table of Contents

1. [Overview](#overview)
2. [Installation Options](#installation-options)
3. [Local MongoDB Setup](#local-mongodb-setup)
4. [MongoDB Atlas (Cloud) Setup](#mongodb-atlas-cloud-setup)
5. [Configuration](#configuration)
6. [Testing the Connection](#testing-the-connection)
7. [Security Considerations](#security-considerations)
8. [Troubleshooting](#troubleshooting)
9. [Next Steps](#next-steps)

---

## Overview

The Novitas pipeline uses MongoDB to store processed data with the following structure:

- **5 Collections** (one per upload category):
  - `medical_dictionaries` - For medical codes and terminology
  - `clinical_data` - For patient clinical data
  - `reference_data` - For guidelines, protocols, research
  - `medical_conversations` - For dialogue and transcripts
  - `epidemiology_data` - For surveillance and statistics

- **Each document** represents one extracted data item from a file
- **Each document** includes classification fields (primary_type, secondary_type, content_category)

---

## Installation Options

You have three main options for MongoDB:

1. **Local MongoDB** - Install on your machine (best for development)
2. **MongoDB Atlas** - Cloud-hosted MongoDB (best for production)
3. **Docker MongoDB** - Run MongoDB in a container (good for development)

Choose the option that best fits your needs. For development, we recommend local MongoDB or Docker. For production, use MongoDB Atlas.

---

## Local MongoDB Setup

### macOS Installation

#### Option 1: Using Homebrew (Recommended)

```bash
# Install MongoDB Community Edition
brew tap mongodb/brew
brew install mongodb-community

# Start MongoDB service
brew services start mongodb-community

# Verify installation
mongosh --version
```

#### Option 2: Using MongoDB Installer

1. Download MongoDB Community Server from: https://www.mongodb.com/try/download/community
2. Select macOS, choose your version, and download the `.tgz` file
3. Extract and move to `/usr/local/mongodb`:
   ```bash
   tar -zxvf mongodb-macos-x86_64-*.tgz
   sudo mv mongodb-macos-x86_64-* /usr/local/mongodb
   ```
4. Add to PATH:
   ```bash
   export PATH=/usr/local/mongodb/bin:$PATH
   echo 'export PATH=/usr/local/mongodb/bin:$PATH' >> ~/.zshrc
   ```
5. Create data directory:
   ```bash
   sudo mkdir -p /usr/local/var/mongodb
   sudo chown $(whoami) /usr/local/var/mongodb
   ```
6. Start MongoDB:
   ```bash
   mongod --dbpath /usr/local/var/mongodb
   ```

### Linux Installation

#### Ubuntu/Debian

```bash
# Import MongoDB public GPG key
wget -qO - https://www.mongodb.org/static/pgp/server-7.0.asc | sudo apt-key add -

# Add MongoDB repository
echo "deb [ arch=amd64,arm64 ] https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/7.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-7.0.list

# Update package list
sudo apt-get update

# Install MongoDB
sudo apt-get install -y mongodb-org

# Start MongoDB service
sudo systemctl start mongod
sudo systemctl enable mongod

# Verify installation
mongosh --version
```

#### CentOS/RHEL

```bash
# Create MongoDB repository file
sudo vi /etc/yum.repos.d/mongodb-org-7.0.repo

# Add the following content:
[mongodb-org-7.0]
name=MongoDB Repository
baseurl=https://repo.mongodb.org/yum/redhat/$releasever/mongodb-org/7.0/x86_64/
gpgcheck=1
enabled=1
gpgkey=https://www.mongodb.org/static/pgp/server-7.0.asc

# Install MongoDB
sudo yum install -y mongodb-org

# Start MongoDB service
sudo systemctl start mongod
sudo systemctl enable mongod
```

### Windows Installation

1. Download MongoDB Community Server from: https://www.mongodb.com/try/download/community
2. Select Windows, choose your version (MSI installer recommended)
3. Run the installer and follow the setup wizard
4. Choose "Complete" installation
5. Install MongoDB as a Windows Service (recommended)
6. MongoDB will start automatically after installation

### Verify Local Installation

```bash
# Connect to MongoDB shell
mongosh

# In MongoDB shell, test connection
> db.runCommand({ ping: 1 })
# Should return: { ok: 1 }
```

---

## MongoDB Atlas (Cloud) Setup

MongoDB Atlas is MongoDB's cloud-hosted service. It's free for development and provides automatic backups, monitoring, and scaling.

### Step 1: Create Atlas Account

1. Go to https://www.mongodb.com/cloud/atlas/register
2. Sign up for a free account
3. Verify your email address

### Step 2: Create a Cluster

1. Log in to MongoDB Atlas
2. Click "Build a Database"
3. Choose "M0 Free" tier (free forever, perfect for development)
4. Select your preferred cloud provider and region
5. Click "Create"

### Step 3: Create Database User

1. In the "Database Access" section, click "Add New Database User"
2. Choose "Password" authentication
3. Enter a username and strong password (save these!)
4. Set user privileges to "Atlas admin" (or "Read and write to any database")
5. Click "Add User"

### Step 4: Configure Network Access

1. In the "Network Access" section, click "Add IP Address"
2. For development, click "Allow Access from Anywhere" (0.0.0.0/0)
   - **Note**: For production, restrict to specific IPs
3. Click "Confirm"

### Step 5: Get Connection String

1. In the "Database" section, click "Connect"
2. Choose "Connect your application"
3. Select "Python" and version "3.12 or later"
4. Copy the connection string (looks like):
   ```
   mongodb+srv://<username>:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```
5. Replace `<username>` and `<password>` with your database user credentials

---

## Docker MongoDB Setup

If you prefer using Docker, you can run MongoDB in a container:

### Step 1: Pull MongoDB Image

```bash
docker pull mongo:7.0
```

### Step 2: Run MongoDB Container

```bash
# Create data directory
mkdir -p ~/mongodb-data

# Run MongoDB container
docker run -d \
  --name mongodb \
  -p 27017:27017 \
  -v ~/mongodb-data:/data/db \
  mongo:7.0

# Verify container is running
docker ps
```

### Step 3: Connect to MongoDB

```bash
# Connect using mongosh
docker exec -it mongodb mongosh

# Or connect from host
mongosh mongodb://localhost:27017
```

### Docker Compose (Alternative)

Create a `docker-compose.yml` file:

```yaml
version: '3.8'
services:
  mongodb:
    image: mongo:7.0
    container_name: novitas-mongodb
    ports:
      - "27017:27017"
    volumes:
      - mongodb-data:/data/db
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: your-password-here
    restart: unless-stopped

volumes:
  mongodb-data:
```

Then run:

```bash
docker-compose up -d
```

---

## Configuration

### Step 1: Update Environment Variables

1. Copy `env.example` to `.env`:
   ```bash
   cp env.example .env
   ```

2. Edit `.env` and set MongoDB configuration:

   **For Local MongoDB:**
   ```bash
   MONGODB_CONNECTION_STRING=mongodb://localhost:27017
   MONGODB_DATABASE_NAME=novitas_data
   ```

   **For MongoDB Atlas:**
   ```bash
   MONGODB_CONNECTION_STRING=mongodb+srv://username:password@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
   MONGODB_DATABASE_NAME=novitas_data
   ```

   **For Docker MongoDB with Authentication:**
   ```bash
   MONGODB_CONNECTION_STRING=mongodb://admin:password@localhost:27017/?authSource=admin
   MONGODB_DATABASE_NAME=novitas_data
   ```

### Step 2: Install Python Dependencies

```bash
# Install all dependencies (includes pymongo)
make install

# Or install just data dependencies
make install-data
```

### Step 3: Verify Configuration

The MongoDB connection will be tested automatically when you use the `MongoDBStorage` class. If there's an issue, you'll see an error message.

---

## Testing the Connection

### Option 1: Using Python Script

Create a test script `test_mongodb.py`:

```python
#!/usr/bin/env python3
"""Test MongoDB connection."""

from utils.mongodb_storage import MongoDBStorage

try:
    # Initialize MongoDB storage
    mongo = MongoDBStorage()
    
    # Test connection
    print("✅ Successfully connected to MongoDB!")
    print(f"Database: {mongo.database_name}")
    
    # List collections
    collections = mongo.list_collections()
    print(f"Collections: {collections}")
    
    # Close connection
    mongo.close()
    
except Exception as e:
    print(f"❌ Failed to connect to MongoDB: {e}")
    print("\nTroubleshooting:")
    print("1. Check your MONGODB_CONNECTION_STRING in .env")
    print("2. Ensure MongoDB is running")
    print("3. Check network/firewall settings")
```

Run it:

```bash
python test_mongodb.py
```

### Option 2: Using MongoDB Shell

```bash
# Connect to MongoDB
mongosh

# Or with connection string
mongosh "mongodb://localhost:27017"

# Test connection
> db.runCommand({ ping: 1 })
# Should return: { ok: 1 }

# List databases
> show dbs

# Use novitas_data database
> use novitas_data

# List collections
> show collections
```

### Option 3: Using Web Interface

Once the web interface is running, the MongoDB connection will be tested automatically when you process a file. Check the logs for any connection errors.

---

## Security Considerations

### For Development

- Local MongoDB without authentication is fine for development
- Use `mongodb://localhost:27017` connection string

### For Production

1. **Enable Authentication:**
   ```bash
   # Create admin user
   mongosh
   > use admin
   > db.createUser({
       user: "admin",
       pwd: "strong-password",
       roles: [ { role: "userAdminAnyDatabase", db: "admin" } ]
     })
   ```

2. **Use Secure Connection String:**
   ```bash
   MONGODB_CONNECTION_STRING=mongodb://username:password@host:27017/database?authSource=admin
   ```

3. **Restrict Network Access:**
   - For MongoDB Atlas: Only allow specific IP addresses
   - For local MongoDB: Use firewall rules

4. **Use Environment Variables:**
   - Never commit `.env` file to version control
   - Use secure secret management in production

5. **Enable SSL/TLS:**
   - MongoDB Atlas uses SSL by default
   - For local MongoDB, configure SSL certificates

---

## Troubleshooting

### Connection Refused

**Error:** `ConnectionFailure: [Errno 61] Connection refused`

**Solutions:**
1. Check if MongoDB is running:
   ```bash
   # macOS/Linux
   brew services list  # or systemctl status mongod
   
   # Docker
   docker ps
   ```
2. Start MongoDB if not running:
   ```bash
   # macOS
   brew services start mongodb-community
   
   # Linux
   sudo systemctl start mongod
   
   # Docker
   docker start mongodb
   ```

### Authentication Failed

**Error:** `Authentication failed`

**Solutions:**
1. Verify username and password in connection string
2. Check if user exists:
   ```bash
   mongosh
   > use admin
   > db.getUsers()
   ```
3. Ensure `authSource` is correct in connection string

### Timeout Errors

**Error:** `ServerSelectionTimeoutError`

**Solutions:**
1. Check network connectivity
2. Verify MongoDB host and port are correct
3. Check firewall rules
4. For MongoDB Atlas, ensure your IP is whitelisted

### Database Not Found

**Error:** Database doesn't exist

**Note:** MongoDB creates databases automatically when you first write to them. This is normal behavior. The `novitas_data` database will be created when you process your first file.

### Port Already in Use

**Error:** `Port 27017 is already in use`

**Solutions:**
1. Find process using port:
   ```bash
   # macOS/Linux
   lsof -i :27017
   ```
2. Kill the process or use a different port
3. Check if another MongoDB instance is running

### Permission Denied

**Error:** `Permission denied` when accessing data directory

**Solutions:**
1. Check directory permissions:
   ```bash
   ls -la /usr/local/var/mongodb
   ```
2. Fix permissions:
   ```bash
   sudo chown -R $(whoami) /usr/local/var/mongodb
   ```

---

## Next Steps

After setting up MongoDB:

1. **Verify Connection:**
   - Run the test script or use mongosh
   - Ensure you can connect successfully

2. **Configure Environment:**
   - Update `.env` with your MongoDB connection string
   - Set `MONGODB_DATABASE_NAME`

3. **Test with Pipeline:**
   - Upload a file via web interface
   - Click "Process" button
   - Check MongoDB for inserted documents

4. **View Data:**
   ```bash
   mongosh
   > use novitas_data
   > db.medical_dictionaries.find().limit(5)
   ```

5. **Monitor Collections:**
   - Use MongoDB Compass (GUI tool) for visual inspection
   - Or use mongosh for command-line queries

---

## Additional Resources

- **MongoDB Documentation:** https://docs.mongodb.com/
- **MongoDB Atlas:** https://www.mongodb.com/cloud/atlas
- **PyMongo Documentation:** https://pymongo.readthedocs.io/
- **MongoDB Compass:** https://www.mongodb.com/products/compass (GUI tool)

---

## Quick Reference

### Connection Strings

**Local (no auth):**
```
mongodb://localhost:27017
```

**Local (with auth):**
```
mongodb://username:password@localhost:27017/database?authSource=admin
```

**MongoDB Atlas:**
```
mongodb+srv://username:password@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
```

**Docker:**
```
mongodb://admin:password@localhost:27017/?authSource=admin
```

### Common Commands

```bash
# Start MongoDB (macOS)
brew services start mongodb-community

# Start MongoDB (Linux)
sudo systemctl start mongod

# Connect to MongoDB
mongosh

# List databases
show dbs

# Use database
use novitas_data

# List collections
show collections

# Count documents
db.medical_dictionaries.countDocuments()

# Find documents
db.medical_dictionaries.find().limit(5)
```

---

**Last Updated:** 2024-01-XX  
**Version:** 1.0

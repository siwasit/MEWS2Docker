# MEWS2Docker

A FastAPI-based application for Medical Early Warning System (MEWS) with Firebase integration.

## Prerequisites

- Python 3.9 or higher
- Docker (for containerized deployment)
- Firebase project with Firestore database
- Fly.io account (for deployment)

## Local Development Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/MEWS2Docker.git
cd MEWS2Docker
```

2. Create and activate a virtual environment:
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
   - Copy `.env.example` to `.env`
   - Fill in your Firebase credentials in the `.env` file:
     ```
     FIREBASE_PROJECT_ID=your-project-id
     FIREBASE_PRIVATE_KEY_ID=your-private-key-id
     FIREBASE_PRIVATE_KEY=your-private-key
     FIREBASE_CLIENT_EMAIL=your-client-email@your-project.iam.gserviceaccount.com
     FIREBASE_CLIENT_ID=your-client-id
     FIREBASE_AUTH_URI=https://accounts.google.com/o/oauth2/auth
     FIREBASE_TOKEN_URI=https://oauth2.googleapis.com/token
     FIREBASE_AUTH_PROVIDER_X509_CERT_URL=https://www.googleapis.com/oauth2/v1/certs
     FIREBASE_CLIENT_X509_CERT_URL=https://www.googleapis.com/robot/v1/metadata/x509/your-service-account
     FIREBASE_UNIVERSE_DOMAIN=googleapis.com
     ```

5. Run the application locally:
```bash
uvicorn app.main:app --reload
```

The application will be available at `http://localhost:8000`

## Docker Deployment

1. Build the Docker image:
```bash
docker build -t mews2docker .
```

2. Run the container:
```bash
docker run -p 8080:8080 --env-file .env mews2docker
```

## Fly.io Deployment

1. Install the Fly.io CLI:
   - Windows: `scoop install flyctl`
   - Linux/Mac: `curl -L https://fly.io/install.sh | sh`

2. Login to Fly.io:
```bash
flyctl auth login
```

3. Set up your Fly.io configuration:
   - Copy `fly.toml.example` to `fly.toml`
   - Update the configuration with your app name and Firebase credentials

4. Deploy to Fly.io:
```bash
flyctl deploy --debug
```

## API Endpoints

- `GET /`: Root endpoint with API status and available endpoints
- `POST /authenticate/signup`: User registration
- `POST /authenticate/login`: User login
- `POST /authenticate/create-session-cookie`: Create session cookie
- `POST /authenticate/verify_session_cookie`: Verify session cookie
- `POST /authenticate/logout`: User logout
- `GET /stream_patients`: Real-time patient updates stream
- `GET /stream_users`: Real-time user updates stream

## Project Structure

```
MEWS2Docker/
├── app/
│   ├── main.py              # Main FastAPI application
│   ├── firebase_config.py   # Firebase configuration
│   ├── firebase_db.py       # Firestore database operations
│   ├── model.py            # Data models
│   └── services/           # API service modules
├── .env                    # Environment variables (not in git)
├── .gitignore             # Git ignore rules
├── Dockerfile             # Docker configuration
├── fly.toml              # Fly.io configuration (not in git)
├── fly.toml.example      # Fly.io configuration template
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## Security Considerations

1. Never commit sensitive files:
   - `.env`
   - `fly.toml`
   - Firebase service account JSON files

2. Use environment variables for all sensitive data
3. Keep your Firebase credentials secure
4. Regularly rotate API keys and credentials

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

[Your License Here]

## Support

For support, please contact [Your Contact Information] 
PropHub Backend

Project Overview

PropHub is a property and tenancy management platform designed to simplify property management for landlords and tenants.

This repository contains the backend API of PropHub, developed using Python and FastAPI. It handles application logic, authentication, database operations, and communication between the frontend and database.

Live Demo

- Live Backend API: [PropHub Backend](https://prophub-backend.vercel.app/)
- Interactive API Documentation: [Swagger UI](https://prophub-backend.vercel.app/docs)

Features

Authentication
- User registration and login.
- User authentication and authorization.
- Google authentication integration.
- Protected API endpoints.

Property Management
- Property management operations.
- Unit management.
- Property-related information.

Tenant Management
- Tenant records and information.
- Tenant-related operations.
- Move-out notice management.

Payment Management
- Payment records.
- Payment history.
- Paystack payment integration.
- Checkout creation.
- Transaction verification.
- Payment webhook handling.

Maintenance Management
- Maintenance-related API operations.
- Maintenance request management.

Dashboard
- Dashboard information.
- User-specific application data.

Technologies Used

- Python – Backend programming language.
- FastAPI – Framework for building REST APIs.
- SQLAlchemy – Database ORM.
- Pydantic – Data validation and serialization.
- PostgreSQL – Database support.
- SQLite – Local development database.
- Uvicorn – ASGI server.
- Pytest – Backend testing framework.
- Paystack – Payment integration.

Installation and Setup

Prerequisites:

- Python 3
- pip
- Git

1. Clone the repository:

git clone https://github.com/prophub-backend.git

2. Navigate to the project directory:

cd prophub-backend

3. Create a virtual environment:

python3 -m venv .venv

Activate the virtual environment on Linux or macOS:

source .venv/bin/activate

On Windows:

.venv\Scripts\activate

4. Install dependencies:

pip install -r requirements.txt


6. Run the backend server:

uvicorn app.main:app --reload

API Documentation

PropHub uses FastAPI to generate interactive API documentation.

- Swagger UI: [Local API Documentation](http://127.0.0.1:8000/docs)
- ReDoc: [Local ReDoc Documentation](http://127.0.0.1:8000/redoc)

The documentation provides information about available API endpoints, request parameters, and response formats.

Main API Modules

The backend contains functionality for:

- Authentication
- Properties
- Units
- Tenants
- Dashboard
- Payments
- Maintenance

For the available endpoints and their request formats, visit the [Live Swagger Documentation](https://prophub-backend.vercel.app/docs).

Testing

The backend uses Pytest for automated testing.

Run all tests:
pytest


Run an individual test file:

pytest tests/test_file_name.py

Deployment

The backend API is deployed on Vercel.

- Live API: [PropHub Backend](https://prophub-backend.vercel.app/)
- Interactive API Documentation: [Swagger UI](https://prophub-backend.vercel.app/docs)

GitHub Repositories

- Backend Repository: PropHub Backend
- Frontend Repository: PropHub Frontend

Related Links

- Live Frontend Demo: [PropHub Application](https://prophub-frontend-teal.vercel.app/home)
- Live Backend API: [PropHub API](https://prophub-backend.vercel.app/)
- API Documentation: [Swagger Documentation](https://prophub-backend.vercel.app/docs)


 prophub-backend
backend for prophub

 Database design (ERD)

![PropHub ERD](docs/erd.png)

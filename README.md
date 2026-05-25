This microservice 

Requirements
- Python 3.11+
- Docker Desktop (https://www.docker.com/products/docker-desktop/)

Setup

Clone the repo and open a terminal in the project folder

Create and activate a virtual environment
    Windows: 
        python -m venv venv
        
        venv\Scripts\activate
    Mac and Linux: 
        python -m venv venv
        
        venv/bin/activate

 pip install -r requirements.txt
 
 docker compose up postgres redis -d
 
 uvicorn app.main:app --reload --port 8000

The API is now running at http://localhost:8000/docs

Now you can use the helper functions in AUTHCLIENT to request and send data

<img width="1200" height="2400" alt="UML document" src="https://github.com/user-attachments/assets/fe28cf07-573d-4aa8-8acf-f5ac1fcd6697" />


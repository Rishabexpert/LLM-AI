# Property Remarks Generator API

A microservice that generates professional property descriptions using AI.

## Prerequisites

- Python 3.10+
- vllm running locally with Qwen/Qwen2.5-7B-Instruct-AWQ model with awq_marlin quantization and on 8010 port 
- (OR) Ollama running locally with the gemma3:12b model installed on port 11434

# Tech Stack

- Python
- FastAPI
- MongoDB
- Docker
- vllm

## Installation 

1. Create a virtual environment:
```bash
python -m venv .venv
source venv/bin/activate  # On Windows: .venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Hit the rebuild.sh file 
```bash
./rebuild.sh
```

## Vllm Installation
1. Create a virtual environment other than this project directory. As we have created (vllm-env) at /home/dev-pods/vllm-env. 

2. Activate the virtual environment by 
```bash
source /vllm-env/bin/activate
```

3. Now install the vllm and installed it
```bash
pip install vllm

vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ --quantization awq_marlin --port 8010
```

## Running the API

The API will be available at:
- API Root: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Error

The API returns appropriate HTTP status codes:
- 200: Success
- 400: Bad Request (invalid input)
- 404: Not Found
- 500: Internal Server Error (Code error)
- 503: Service Unavailable (vllm/ollama not running)


## Development / Restart

To modify the API:
1. Edit your changes
2. Restart the project by hitting the following file rebuild.sh
3. Test changes using Postman or Swagger UI

## AI Model - Start/ Stop/ Status
```bash
sudo systemctl start vllm
sudo systemctl stop vllm
sudo systemctl status vllm
```

## Project Structure
```
property-remarks-generator/
├── .venv/           # Virtual environment
├── app.py           # Main API implementation
├── requirements.txt # Dependencies
└── README.md        # Documentation
└── Dockerfile       
└── docker-compose.yml
└── rebuild.sh
└── .env
└── data/

```



## API Endpoints

### POST /api/generate

Generate property descriptions based on provided data and style preferences.

Request body:
```json
{
  "input": {
    "BedroomsTotal": 4,
    "BathroomsFull": 3,
    "BathroomsHalf": 1,
    "BathroomsTotal": 4,
    "BedroomsBelowGrade": 1,
    "BedrmsAboveGrade": 3,
    "Appliances": ["Dishwasher", "Microwave", "Gas Stove", "Refrigerator", "Washer", "Dryer", "Central Vacuum"],
    "ArchitecturalStyle": "2 Storey Split",
    "ConstructionMaterials": "Brick, Stucco",
    "Basement": "Full",
    "BasementDev": "Fully Finished",
    "FireplaceFuel": "Gas",
    "FireplaceLocation": "Living Room, Basement",
    "FireplacesTotal": 2,
    "Cooling": "Central Air",
    "HeatingFuel": "Natural Gas",
    "Flooring": "Hardwood, Tile, Carpet",
    "InteriorFeatures": "Vaulted Ceiling(s), Skylight(s), Walk-In Closet(s), Central Vacuum, No Smoking Home, Open Floorplan",
    "LaundryFeatures": "Main Level, Upper Level",
    "Levels": "2 Storey",
    "GarageSpaces": 3,
    "GarageYN": true,
    "GarageDim": "28' x 34'",
    "GarageDimLength": 28,
    "GarageDimWidth": 34,
    "ParkingType": "Triple Attached Garage",
    "ParkingTotal": 5,
    "LotSizeAcres": 2.5,
    "LotSizeSquareFeet": 108900,
    "LotFeatures": "Landscaped, Private, Corner Lot",
    "ExteriorFeatures": "Deck, Patio, Private Yard",
    "Fencing": "Fenced",
    "Roof": "Clay Tile",
    "PatioAndPorchFeatures": "Deck, Covered Patio",
    "StructureType": "House",
    "PropertyType": "Residential",
    "PropertySubType": "Detached",
    "OwnerName": "Jane Doe",
    "StreetAddress": "12345 Mountain Ridge Drive",
    "City": "Springbank",
    "SubdivisionName": "MountainView Estates",
    "PostalCode": "T3Z 2R1",
    "StateOrProvince": "Alberta",
    "UnparsedAddress": "12345 Mountain Ridge Drive, Springbank, AB",
    "Latitude": 51.082123,
    "Longitude": -114.310456,
    "LivingArea": 3450.0,
    "SqFtTotal": 3450.0,
    "BelowGradeFinishedAreaSF": 1200.0,
    "MainLevelFinishedAreaSF": 1500.0,
    "UpperLevelFinishedAreaSF": 950.0,
    "AcreageYN": true,
    "ListPrice": 1895000.0,
    "CurrentPrice": 1895000.0,
    "NewConstructionYN": false,
    "CondoType": "Not a Condo"
  },
  "tone":"luxury",
  "features":["home gym", "school nearby"],
  "user_id":"7894561230"
}
```


# Some Server Commands for ollama experimentation

1. **Ollama Connection Error**
```bash
# Check if Ollama is running
ollama list

# Restart Ollama if needed
ollama restart
```

2. **Model Not Found**
```bash
# Pull the model again
ollama pull gemma3:12b
```

3. **Port Already in Use**
```bash
# Kill the process using port 8000
# Windows
netstat -ano | findstr 8000
taskkill /PID <PID> /F

# Linux/Mac
lsof -i :8000
kill -9 <PID>
```

4. **Server Startup Commands (if running without docker)**
```bash
uvicorn app:app --host 0.0.0.0 --port 8000

nohup uvicorn app:app --host 0.0.0.0 --port 8000 > app.log 2>&1 &

nohup bash -c 'OLLAMA_HOST=0.0.0.0:11434 ollama serve' > ollama.log 2>&1 &

pkill -f "ollama serve"

pkill -f "uvicorn app:app"

source venv/bin/activate

OLLAMA_HOST=0.0.0.0:11434 ollama serve &

ss -tlnp | grep 11434

ollama pull gemma3:12b

docker compose logs -f  backend-app

```

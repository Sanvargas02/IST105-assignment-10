from django.shortcuts import render
from django.conf import settings
from .forms import ContinentForm
import requests
import random
from pymongo import MongoClient
from datetime import datetime

# Conexión a MongoDB
client = MongoClient(settings.MONGODB_URI)
db = client[settings.MONGODB_DB]
collection = db['weather_searches']

def continent_form(request):
    """Vista principal con el formulario de continentes"""
    form = ContinentForm()
    return render(request, 'continent_form.html', {'form': form})

def search_results(request):
    """Procesa la búsqueda y muestra resultados"""
    if request.method == 'POST':
        continent = request.POST.get('continent')
        
        # 1. Obtener países del continente desde REST Countries API
        countries_url = f'https://restcountries.com/v3.1/region/{continent}'
        
        try:
            response = requests.get(countries_url, timeout=10)
            response.raise_for_status()
            countries_data = response.json()
            
            # 2. Seleccionar 5 países aleatorios
            random_countries = random.sample(countries_data, min(5, len(countries_data)))
            
            results = []
            
            # 3. Para cada país, obtener el clima de su capital
            for country in random_countries:
                country_name = country.get('name', {}).get('common', 'Unknown')
                capital = country.get('capital', ['Unknown'])[0] if country.get('capital') else 'Unknown'
                population = country.get('population', 0)
                
                # Obtener datos del clima
                weather_url = f'https://api.openweathermap.org/data/2.5/weather'
                params = {
                    'q': capital,
                    'appid': settings.OPENWEATHERMAP_API_KEY,
                    'units': 'metric'
                }
                
                try:
                    weather_response = requests.get(weather_url, params=params, timeout=10)
                    weather_response.raise_for_status()
                    weather_data = weather_response.json()
                    
                    temperature = weather_data['main']['temp']
                    description = weather_data['weather'][0]['description']
                    humidity = weather_data['main']['humidity']
                    
                    result = {
                        'country': country_name,
                        'capital': capital,
                        'population': f"{population:,}",
                        'temperature': f"{temperature}°C",
                        'description': description.capitalize(),
                        'humidity': f"{humidity}%"
                    }
                    
                    results.append(result)
                    
                except requests.exceptions.RequestException as e:
                    # Si falla el clima, agregar sin datos meteorológicos
                    results.append({
                        'country': country_name,
                        'capital': capital,
                        'population': f"{population:,}",
                        'temperature': 'N/A',
                        'description': 'Weather data unavailable',
                        'humidity': 'N/A'
                    })
            
            # 4. Guardar en MongoDB
            search_record = {
                'continent': continent,
                'timestamp': datetime.now(),
                'results': results
            }
            collection.insert_one(search_record)
            
            return render(request, 'search_results.html', {
                'continent': continent,
                'results': results
            })
            
        except requests.exceptions.RequestException as e:
            return render(request, 'search_results.html', {
                'error': f'Error fetching data: {str(e)}'
            })
    
    return render(request, 'continent_form.html', {'form': ContinentForm()})

def history(request):
    """Muestra el historial de búsquedas desde MongoDB"""
    searches = list(collection.find().sort('timestamp', -1).limit(10))
    return render(request, 'history.html', {'searches': searches})
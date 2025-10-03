import requests
from dotenv import load_dotenv
import os
load_dotenv()

DEBUG = os.getenv("GEO_DEBUG") == 'True'

headers = {
  "User-Agent": "Mozilla/5.0",
  "Accept": "application/json",
  "Content-Type": "application/json"
}
"""Not used for anything except local testing"""
def open_local_html_for_test(filepath):
    with open(filepath, 'r') as file:
        html = file.read()
    return html

def data_to_coords(data):
    """helper function for transforming json to coords"""
    lat = data[0]['lat']
    lon = data[0]['lon']
    return lat, lon

def addr_get_name(data):
    """helper function for getting address names from json"""
    address = data['display_name']
    return address

def addr_to_coords(address):
    """takes an incoming name of an address and gets the relevant lat and long 
    of the location from OSM"""
    params = {
    "q": address,
    "format": "json",
    "polygon": 1,
    "addressdetails": 1
    }

    search_url= "http://nominatim.openstreetmap.org/search"
    response = requests.get(search_url,headers=headers,params=params)
    data = response.json()
    if DEBUG:
        print(response.content)
        print(data)
    lat, lon = data_to_coords(data)
    return lat, lon

def coords_to_addr(lat, lon):
    """takes the coords given and gets the name of the address from OSM nominatim"""
    reverse_url = "https://nominatim.openstreetmap.org/reverse?format=json&addressdetails=1&lat="+lat+"&lon="+lon+"&zoom=18&addressdetails=1"
    response = requests.get(reverse_url,headers=headers)
    data = response.json()
    return data
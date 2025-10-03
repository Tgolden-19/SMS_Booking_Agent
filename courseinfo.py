from datetime import date, datetime
import requests
from urllib.parse import urlencode, quote_plus
from dotenv import load_dotenv
import os

load_dotenv()
DEBUG = os.getenv("COURSE_DEBUG") == 'True'
if DEBUG:
    print("course fetcher in debug mode")

def get_now_formatted():
    now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    # print(now)
    return now

def convert_time_str(time_str):
    time = time_str.split(":")
    hr = int(time[0])
    minute = int(time[1])
    field = hr * 2 + int(minute == 30)
    return field

def convert_time(hour, minute):
    tee_time = hour*2+(minute//30)
    return tee_time

def msg_format_courses(top_choices, datetime_obj, mintime, maxtime):
    course_dict = {}
    for course in top_choices:
        link = get_ind_course(course['id'], course['name'], datetime_obj, mintime, maxtime)
        if DEBUG:
            print(link)
        course_dict[course['name']] = link
    if DEBUG:
        print(course_dict)

    return course_dict


# """gets course information using GolfNow API (THIS IS THE MAIN IMPLEMENTATION THAT IS MORE RELIABLE THAN THE OTHER WITH SCRAPING)"""
def get_courses(book_date, lon=-73.76291, lat=41.03399, facility_type=1, dist=50, players=0, min_time=10, max_time=42, price_min=0, price_max=10000):
  """gets course information using GolfNow API (THIS IS THE MAIN IMPLEMENTATION THAT IS MORE RELIABLE THAN THE OTHER WITH SCRAPING)"""
  url = "https://www.golfnow.com/api/tee-times/tee-time-results"

  headers = {
      "User-Agent": "Mozilla/5.0",
      "Accept": "application/json",
      "Content-Type": "application/json",
      "Referer": "https://www.golfnow.com/tee-times/search",
      "Origin": "https://www.golfnow.com",
  }
  book_date_str = book_date.strftime("%B") + " " + str(
            book_date.day) + " " + str(book_date.year)
  now = get_now_formatted()
  if DEBUG:
    datetime_str = book_date.strftime("%m/%d/%Y, %H:%M:%S")
    print("getting bookings for " + book_date_str + " aka " + datetime_str)
  payload = {
      "CurrentClientDate": now,
      "Date": book_date_str,
      "ExcludeFeaturedFacilities": True,
      "FacilityType": facility_type,
      "Holes": "3",
      "HotDealsOnly": "false",
      "Latitude": str(lat),
      "Longitude": str(lon),
      "PageNumber": 0,
      "PageSize": 30,
      "Players": str(players),
      "PriceMax": str(price_max),
      "PriceMin": str(price_min),
      "PromotedCampaignsOnly": "false",
      # "Q": "boulder",
      "QC": "GeoLocation",
      "Radius": str(dist),
      "RateType": "all",
      "SearchType": 0,
      "SortBy": "Facilities.Distance",
      "SortByRollup": "Facilities.Distance",
      "SortDirection": "0",
      "TeeTimeCount": 20,
      "TimeMax": str(max_time),
      "TimeMin": str(min_time),
      "View": "Course"
  }
  #DO NOT USE THIS PAYLOAD IT IS ONLY FOR VISUAL REFERENCE IN FORMATING
  # payload_eg = {
  #     "CurrentClientDate": "2025-05-16T04:00:00.000Z",
  #     "Date": "May 17 2025",
  #     "ExcludeFeaturedFacilities": False,
  #     "FacilityType": "0",
  #     "Holes": "3",
  #     "HotDealsOnly": "false",
  #     "Latitude": "40.01499",
  #     "Longitude": "-105.27055",
  #     "PageNumber": 0,
  #     "PageSize": 30,
  #     "Players": "0",
  #     "PriceMax": "10000",
  #     "PriceMin": "0",
  #     "PromotedCampaignsOnly": "false",
  #     "Q": "boulder",
  #     "QC": "GeoLocation",
  #     "Radius": "35",
  #     "RateType": "all",
  #     "SearchType": 0,
  #     "SortBy": "Facilities.Distance",
  #     "SortByRollup": "Facilities.Distance",
  #     "SortDirection": "0",
  #     "TeeTimeCount": 20,
  #     "TimeMax": "42",
  #     "TimeMin": "10",
  #     "View": "Course"
  # }

  response = requests.post(url, headers=headers, json=payload)

  if response.status_code == 200:
      data = response.json()
    #   print("it works!!!")
      # print(json.dumps(data, indent=2))
      results = data['ttResults']
      if DEBUG:
        print("Successfully got courses to choose from!")
        print("Facilities include:")
        print(results['facilities'])
      return results['facilities']
  else:
      print("it doesnt work")
      print(f"Error {response.status_code}: {response.text}")
      return None

def top_3_links(courses):
    # print(len(courses))
    top3 = []
    i = 0
    for course in courses:

        if i < 3:
            i += 1
            top3.append(course)
        else:
            break
    return top3

def get_ind_course(course_id, course_name, date, time_min=10, time_max=42, players=0, pricemin=0, pricemax=10000):
    """gets the info for a specific course instead of a broad search"""
    # { #for visual reference only of payload for a single course
    #     "Radius": 35,
    #     "Latitude": 41.0510025,
    #     "Longitude": -73.9665,
    #     "PageSize": 30,
    #     "PageNumber": 0,
    #     "SearchType": 1,
    #     "SortBy": "Date",
    #     "SortDirection": 0,
    #     "Date": "May 30 2025",
    #     "BestDealsOnly": false,
    #     "PriceMin": "0",
    #     "PriceMax": "10000",
    #     "Players": "0",
    #     "TimePeriod": "3",
    #     "Holes": "1",
    #     "FacilityType": "1",
    #     "RateType": "all",
    #     "TimeMin": "10",
    #     "TimeMax": "38",
    #     "FacilityId": 6869,
    #     "SortByRollup": "Date.MinDate",
    #     "View": "Grouping",
    #     "ExcludeFeaturedFacilities": true,
    #     "TeeTimeCount": 15,
    #     "Q": "white",
    #     "QC": "GeoLocation",
    #     "CurrentClientDate": "2025-05-29T04:00:00.000Z"
    # }
    book_date_str = date.strftime("%B") + " " + str(
        date.day) + " " + str(date.year)
    base_url = f"https://www.golfnow.com/tee-times/facility/{course_id}-" \
               f"{quote_plus(course_name.lower().replace(' ', '-'))}/search"

    # Query parameters
    params = {
        "date": date,
        "hotdealsonly": False,
        "facilitytype": "1",
        "sortby": "Date",
        "view": "Grouping",
        "holes": "1",
        "timeperiod": "3",
        "timemax": time_max,
        "timemin": time_min,
        "players": players,
        "pricemax": pricemax,
        "pricemin": pricemin,
        "promotedcampaignsonly": False
    }

    query_string = urlencode(params, quote_via=quote_plus)

    return f"{base_url}#{query_string}"
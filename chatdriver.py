from openai import OpenAI
from pydantic import BaseModel
from typing import Optional
import json
import twiliointgr as twil
import os
from dotenv import load_dotenv
import datetime

load_dotenv()

client = OpenAI(api_key=os.getenv("OPEN_AI_KEY"))

messages_test = []
phone_num = ""
name = ""

DEBUG = os.getenv("CHAT_DEBUG") == 'True'
if DEBUG:
    # print(os.getenv("CHAT_DEBUG"))
    # print(DEBUG)
    print("chat driver in debug mode")


def is_valid_booking_datetime(date_str):
    try:
        datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S.%f")
        return True
    except ValueError:
        return False

base_prompt = """*Insert name and brief description of \"agent's\" job as well as how to interact with customers"""

new_user_prompt =base_prompt + """*Insert all new user information along with descriptions of individual fields for extraction """

new_user_json_prompt = """
You are a backend data extraction service.

Your task is to analyze the following message history and extract structured user info.

You must reply in one of ONLY two ways:

1. A valid JSON object with these fields:
   *ADD INDIVIDUAL FIELD DETAILS HERE*

2. The exact word: ERROR

RULES:
*ADD EXTRACTION STRICT RULES HERE TO GUIDE BEHAVIOR FOR USER EXTRACTION*

This is not a conversation. This is a strict data extraction task."""

# msg_history = [
#   {"role": "system", "content": new_user_prompt}
# ]
new_tool_prompt="Function: extract_user_info(message_history: List[Dict]) -> Union[UserInfo, ERROR]"

booking_tool_prompt= "Function: extract_booking_request(message_history: List[Dict]) -> Union[BookingRequest, ERROR]"
booking_prompt = base_prompt +"the person has used out platform before so no need to introduce yourself, instead your job right now is to: \n -get the number of players(max 4) and optionally their names if they are willing to be provided \n"\
+"-the expected tee off date and time in the format %Y-%m-%d %H:%M:%S.%f for integrations with python datetime DO NOT ASK FOR THE DATE IN THIS FORMAT GET THE DATE IN A NORMAL WRITTEN FORMAT AND IT WILL BE CONVERTED TO THE PROPER FORMAT and if you'd like to infer the date using the reference date during the confirmation you can do so \n"\
+"-the maximum amount the player(s) are willing to pay to book the tee time \n"\
+"-there are 2 optional fields: additional guest names, and the name of a specific club they want to search for(if they ask for a specific club politely deny the request as this feature is still in testing) \n"\


today =datetime.datetime.today()
today_str = today.strftime("%Y-%m-%d")
weekday_str = today.strftime("%A")  
date_ref = f"-The current date is: {today_str} ({weekday_str}). I would like you to use this as reference for resolving the intended date in the case someone doesn't give an exact date. i.e. if someone says the 26th and its the May 18th you know they are referring to may 26th and if they say this coming monday and its thursday you know its the given date +4 days \n"
booking_prompt += date_ref

booking_json_prompt = f"""
You are a booking data extraction service. Analyze the message history to extract booking information from both ***user and assistant messages***.

RESPOND WITH EXACTLY ONE OF THESE:
1. Valid JSON object (if ALL required fields are clear)
2. The word "ERROR" (if ANY required field is missing/unclear)

REQUIRED FIELDS FOR VALID JSON:
 *ADD ALL REQUIRED FIELDS HERE

OPTIONAL FIELDS:
 *ADD OPTIONAL FIELDS HERE*

EXAMPLE VALID JSON:
 *ADD AN EXAMPLE OF COMPLETED JSON(s) HERE

RULES:
 *ADD EXTRACTION STRICT RULES HERE TO GUIDE BEHAVIOR FOR BOOKING EXTRACTION*
 
ADDITIONAL RULES:
 *ADD LOOSER GUIDING RULES FOR CONVERSATIONAL GUIDING*

"""


end_prompt = "\n\nReturn ONLY valid JSON or ERROR. Nothing else."

booking_resp_prompt = base_prompt + "this is a returning user so you can assume they've used the system before and you don't have to reintroduce yourself. Following this I will be providing you with a list of 3 links and names to golf clubs in the format of a json/dictionary and i need you to formulate them into a message to inform a customer of their booking options"

cont_end_prompt = "taking into account all the above points i need you to generate a response for the current state of the conversation to continue the flow and get the above information as you need it but do not use any formatting found among the messages only the message wording itself is necessary any formatting should be considered a bug and therefore ignored"\
+ "confirm that all information is accurate before passing it and if you believe you can make corrections to the given information feel free to do so but you must confirm that what you inferred was correct otherwise follow the above rule normally and if any information is ambiguous like (user says greenwich for the address but doesn't specify if it CT, NY, or UK) you must ask them to clarify or offer whichever option you think they mean if all the booking info has been passed(in form of links there is no need to confirm the information as the transaction has been complete) just present a nice message and encourage them to use us again"
#GPT 3.5 turbo or gpt 4o is the recommended model

#EXAMPLES OF OBJECTS USED IN EXTRACTION ARE BELOW AND ARE PRE-INCLUDED IN THE LOGIC
class UserInfo(BaseModel):
    name: str
    address: str
    email: Optional[str] = None
    phone_num: Optional[str] = None


class BookingInfo(BaseModel):
    datetime:str
    num_players:int
    max_price:int
    playernames:Optional[list[str]] = None
    course:Optional[str] = None

def clean_json_content(content: str) -> str:
    content = content.strip()

    if content.startswith("```json"):
        content = content.removeprefix("```json").strip()
    elif content.startswith("```"):
        content = content.removeprefix("```").strip()

    if content.endswith("```"):
        content = content[:-3].strip()

    return content

def parse_to_userinfo(response_text: str) -> UserInfo:
    """helper function to parse the new user repsonses into formatted vaildated data (THIS IS NOT USED)"""
    try:
        data = json.loads(response_text)
        return UserInfo(**data)
    except Exception:
        return UserInfo()


def parse_to_bookinginfo(response_text: str) -> UserInfo:
    """helper function to parse the booking repsonses into formatted vaildated data (THIS IS NOT USED)"""
    try:
        data = json.loads(response_text)
        return BookingInfo(**data)
    except Exception:
        return BookingInfo()


def is_user_info_complete(user_info: UserInfo):
    """Checks if the the user has given all necessary info to create an account"""
    return user_info.name and user_info.address



def is_booking_info_complete(booking_info: BookingInfo):
    """Checks if the the user has given all necessary info to create a booking"""
    return booking_info.time and booking_info.date and booking_info.num_players > 0 and booking_info.max_price > 0


def extract_user_info(msg_history) -> Optional[UserInfo]:
    """Gets the twilio message history and checks if all the information for 
    creating a new user is present"""
    # messages = twil.get_chat_history(phone_num)
    global new_user_prompt
    global end_prompt


    # Compose full prompt
    prompt_messages = [{"role": "system", "content": new_tool_prompt + new_user_json_prompt + end_prompt}] + msg_history

    response = client.chat.completions.create(
        model="gpt-4o-2024-08-06",
        messages=prompt_messages,
        max_tokens=500,
    )


    user_info_json = response.choices[0].message.content
    if DEBUG:
        print("attempting to extract new user information...")
        print("json being parsed is:")
        print(user_info_json)

    if user_info_json.strip() == "ERROR":
        return None
    
    try:
        return UserInfo.model_validate_json(user_info_json)
    except Exception as e:
        if DEBUG:
            print("Failed to parse user info JSON.")
            print(e)
        return None

def extract_booking_info(msg_history) -> Optional[BookingInfo]:
    """Gets the twilio message history and checks if all the information for 
    creating a booking is present"""
    global booking_json_prompt
    global end_prompt

    # DEBUG: Print the actual messages being sent
    prompt_messages = [{"role": "system", "content": booking_json_prompt + end_prompt}] + msg_history
    
    if DEBUG:
        print("=== DEBUGGING PROMPT ===")
        print("System prompt:")
        print(booking_json_prompt + end_prompt)
        print("\nMessage history being analyzed:")
        for i, msg in enumerate(msg_history):
            print(f"Message {i}: {msg}")
        print("========================")

    response = client.chat.completions.create(
        model="gpt-4o-2024-08-06",
        messages=prompt_messages,
        max_tokens=500,
        temperature=0,  # Add this for more consistent results
    )

    try:
        booking_info_json = response.choices[0].message.content.strip()  # Strip whitespace
        
        if DEBUG:
            print("attempting to extract information for a booking...")
            print("booking being extracted is: ")
            print(f"'{booking_info_json}'")  # Add quotes to see whitespace issues
            print(f"Length: {len(booking_info_json)}")
        
        # Check if response is ERROR
        if booking_info_json == "ERROR":
            if DEBUG:
                print("LLM returned ERROR - missing required information")
            return None
            
        return BookingInfo.model_validate_json(booking_info_json)
    except Exception as e:
        if DEBUG:
            print(f"failed to extract a valid booking: {e}")
            print(f"Raw response: '{booking_info_json}'")
        return None

def convo_cont(new, msg_history)-> str:
    """reads the current state of the conversation and formulates a response"""

    global new_user_prompt
    global booking_prompt
    global cont_end_prompt


    # Compose full prompt
    add_prompt = ""
    if new:
        if DEBUG:
            print("is a new user")
        add_prompt = new_user_prompt
    else:
        if DEBUG:
            print("is a NOT new user")
        add_prompt = booking_prompt

    prompt_messages = [{"role": "system", "content": add_prompt + cont_end_prompt}] + msg_history
    if DEBUG:
        print("generating the next response to user(s)")
        print("=== DEBUGGING PROMPT ===")
        print("System prompt:")
        print(add_prompt + cont_end_prompt)
        print("\nMessage history being analyzed:")
        for i, msg in enumerate(msg_history):
            print(f"Message {i}: {msg}")
        print("========================")

    response = client.chat.completions.create(
        model="gpt-4o-2024-08-06",
        messages=prompt_messages,
        max_tokens=500,
    )
    if DEBUG:
        print("response generated: " + response.choices[0].message.content)
    return response.choices[0].message.content

def booking_response(clubs)-> str:
    """reads the current state of the conversation and formulates a response"""
    global booking_resp_prompt
    
    clubs_str = str(clubs)
    if DEBUG:
        print("generating the response for the specified booking")
    # Compose full prompt

    prompt_messages = [{"role": "system", "content": booking_resp_prompt + clubs_str}]

    response = client.chat.completions.create(
        model="gpt-4o-2024-08-06",
        messages=prompt_messages,
        max_tokens=500,
    )
    if DEBUG:
        print("response generated: " + response.choices[0].message.content)
    return response.choices[0].message.content


#ALL BELOW FUNCTIONS WERE USED IN VERY EARLY TESTING AND HAVE SINCE BEEN DEPRACATED
def extract_user_info_test(msg, chat_history) -> Optional[UserInfo]:
    """the testing equivalent of the normal extract user function withouth twilio integration"""
    global messages_test

    prompt_messages = [{"role": "user",
                        "content": str(msg)}] + chat_history

    # Compose full prompt
    prompt_messages = [{"role": "system", "content": new_user_prompt}] + prompt_messages

    chat_history = prompt_messages

    response = client.chat.completions.create(
        model="gpt-4o-2024-08-06",
        messages=chat_history,
        max_tokens=500,
    )

    try:
        user_info_json = response.choices[0].message.content
        return UserInfo.model_validate_json(user_info_json)
    except Exception:
        return None

def extract_booking_info_test(msg, chat_history) -> Optional[BookingInfo]:
    """the testing equivalent of the normal extract booking function withouth twilio integration"""
    chat_history = [{"role": "user",
                        "content": str(msg)}] + chat_history
    chat_history = [{"role": "system", "content": booking_prompt}] + chat_history


    response = client.chat.completions.create(
        model="gpt-4o-2024-08-06",
        messages=chat_history,
        max_tokens=500,
    )

    try:
        booking_info_json = response.choices[0].message.content
        return BookingInfo.model_validate_json(booking_info_json)
    except Exception:
        return None



def convo_cont_test(new, chat_history):
    """the testing equivalent of the normal response formulator function withouth twilio integration"""
    if new:
        prompt_messages = [{"role": "system",
                            "content": new_user_prompt}] + chat_history
    else:
        prompt_messages = [{"role": "system",
                            "content": booking_prompt}] + chat_history


    response = client.chat.completions.create(
        model="gpt-4o-2024-08-06",
        messages=prompt_messages,
        max_tokens=500,
    )
    chat_history = [{"role": "assistant", "content": str(response.choices[0].message.content)}] + chat_history

    return response.choices[0].message.content

def reset_test_vals():
    global messages_test, name, phone_num
    messages_test = []
    phone_num = ""
    name = ""
    return

def is_new_user_test():
    global name, phone_num
    return name == "" and phone_num == ""

def set_pn_test(pn):
    global phone_num
    phone_num = pn

def set_name_test(nm):
    global name
    name = nm
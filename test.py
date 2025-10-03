import courseinfo as courses
from datetime import date, datetime
import chatdriver as chat
import databasemngr as db
# import twiliointgr as twil
import courseinfo as courses
import geocoding as geo
import datetime
from time import sleep
import asyncio

DEBUG = False

# mintime = courses.convert_time_str("15:30")
# date_string = "2025-9-18 11:30:00"
# date_format = "%Y-%m-%d %H:%M:%S"
# maxtime = 42
# datetime_object = datetime.datetime.strptime(date_string, date_format)
# options = courses.get_courses(datetime_object, min_time=mintime,max_time=maxtime)
# print("printing all course options:")
# print(len(options))
# print(options)
# top = courses.top_3_links(options)
# print("printing links")
# course_map = courses.msg_format_courses(top, datetime_object, mintime, maxtime)
# print(course_map)
# for course in top:
#     # print(course)
#     link = courses.get_ind_course(course['id'], course['name'], datetime_object, mintime, maxtime)
#     print(link)

phone_number = "+19999999999"
to_number = "+19999999998"
chat_history = []
chat_lock = asyncio.Lock()

async def add_chat_history(msg_type:str, msg:str):
    global chat_history
    if DEBUG:
        print("adding msg to chat history: " + msg)
    async with chat_lock:
        chat_history.append({'role':msg_type, 'content':msg})

def get_chat_history():
    global chat_history
    return chat_history

def is_latest_msg(message, chat_history):
    """checks if the current message is the latest message"""
    # messages = get_chat_history(phone_num)
    if message != chat_history[-1]["content"]:
        if DEBUG:
           print("DEBUG: " + message + "is not " + chat_history[-1]["content"])
           print("DEBUG: is not the latest message! DONT TEXT BACK")
        return False
    return True

async def app_test(message, phone_number, chat_history, to_number):
    chat_history = get_chat_history()
    booking_msg = None
    reply = "Error"
    new = False
    if db.user_get_info(phone_number) == None:
        user_info = chat.extract_user_info(chat_history)
        new = True
        if DEBUG:
            print("DEBUG: is a new user")
            print(user_info)


        if user_info != None:
            if DEBUG:
                print("DEBUG: adding new user")
            try:
                geo.addr_to_coords(user_info.address)
                await asyncio.sleep(1)
            except:
                temp = "Sorry, that address didn't come up in any registry we use. Is it possible you entered it incorrectly?"
                print(temp)
                await add_chat_history('assistant', temp)
            # return twilio_response
            db.add_user(user_info.name, phone_number, user_info.address)
            print("DEBUG: new user added")
    else:
        booking_info = chat.extract_booking_info(chat_history)
        if DEBUG:
            print("booking info: ")
            print(booking_info)
        if booking_info != None:
            if DEBUG:
                print("got a valid booking!")
            new = False
            user = db.user_get_info(phone_number)
            address = user["address"]
            lat, lon = geo.addr_to_coords(address)
            book_date = datetime.datetime.strptime(booking_info.datetime, "%Y-%m-%d %H:%M:%S.%f")
            book_time_ref = courses.convert_time(book_date.hour, book_date.minute)
            mintime = book_time_ref-3
            maxtime = book_time_ref+3
            clubs = courses.get_courses(book_date, lon, lat, players=booking_info.num_players, min_time=mintime, max_time=maxtime, price_max=booking_info.max_price)
            top_choices = courses.top_3_links(clubs)
            clubs_formatted = courses.msg_format_courses(top_choices, mintime, maxtime)
            booking_msg = chat.booking_response(clubs_formatted)
        
    # print("starting cooldown to wait for new messages...")
    # await asyncio.sleep(3) #sleep cooldown to wait for new messages but no need to sleep in the sim
    # print("wait over...")

    # chat_history = get_chat_history(phone_number, to_number)
    # chat_history = get_chat_history()
    if not is_latest_msg(message, chat_history): #checks updates chat history
        if DEBUG:
            print("DEBUG: this is not the most recent message in the chat history therefore skipping this message\n\n")
        return None
    
    if booking_msg != None:
        print("sent booking confirmation message: " + booking_msg)
        await add_chat_history('assistant', booking_msg)

    reply = chat.convo_cont(new, chat_history)
    # await add_chat_history('assistant', reply)

    if DEBUG:
        print("sending user: " + reply)

    return reply

async def chat_loop():
    global phone_number
    global to_number
    print("Start chatting with the assistant (type 'exit' to quit):\n")
    while True:
        user_input = input("You: ")
        if user_input.lower() in ('exit', 'quit'):
            print("Ending chat.")
            break
        
        # Add user message to history
        await add_chat_history('user', user_input)
        
        # Generate assistant response
        assistant_reply = await app_test( user_input, phone_number, get_chat_history, to_number)
        
        # Add assistant response to history
        await add_chat_history('assistant', assistant_reply)
        
        # Print assistant reply
        print(f"Assistant: {assistant_reply}\n")

# Run the chat
async def chat_test():
    global phone_number
    global to_number
    convo = []
    if db.user_get_info(phone_number) == None:
        print("testing new users...")
        convo += ["Hey milo I'm ready to book", "I'm arthur mckinley from charleston SC", "yes that info is correct"]
    convo += ["I'd like to book something Milo", "i am playing with 2 others, we'd like to spend no more than $80, we want to go on the 27th at 11:00am", "thats correct for the booking and I will not offer the names"]
    print("Start chatting with the assistant (type 'exit' to quit):\n")
    mode = input('enter "manual" to converse manually with the chat bot and enter auto for automatic testing suite to run: ')
    count = 0
    while True:
        user_input = ""
        if mode == "auto":
            if count >= len(convo):
                break
            user_input = convo[count]
            print(user_input)
            count += 1
        else:
            user_input = input("user response: ")
        if user_input.lower() in ('exit', 'quit'):
            print("Ending chat.")
            break
        
        # Add user message to history
        await add_chat_history('user', user_input)
        
        # Generate assistant response
        assistant_reply = await app_test( user_input, phone_number, get_chat_history, to_number)
        
        # Add assistant response to history
        await add_chat_history('assistant', assistant_reply)
        
        # Print assistant reply
        print(f"Assistant: {assistant_reply}\n")

# asyncio.run(chat_test())
# asyncio.run(chat_loop())
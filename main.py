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

DEBUG = True

# mintime = courses.convert_time_str("15:30")
# maxtime = 42
# options = courses.get_courses(datetime.now(), min_time=mintime,max_time=maxtime)
# # print(options)
# top = courses.top_3_links(options)
# for course in top:
#     # print(course)
#     link = courses.get_ind_course(course['id'], course['name'], datetime.now(), mintime, maxtime)
#     print(link)

phone_number = "+19999999999"
to_number = "+19999999998"
chat_history = []
chat_lock = asyncio.Lock()

async def add_chat_history(msg_type:str, msg:str):
    global chat_history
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
        if DEBUG:
            print("DEBUG: is a new user")
        user_info = chat.extract_user_info(chat_history)
        new = True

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
        new = False
        user = db.user_get_info(phone_number)
        address = user[2]
        lat, lon = geo.addr_to_coords(address)
        book_date = datetime.datetime.strptime(booking_info.datetime)
        book_time_ref = courses.convert_time(book_date.hour, book_date.minute)
        mintime = book_time_ref-3
        maxtime = book_time_ref+3
        clubs = courses.get_courses(book_date, lon, lat, players=booking_info.num_players, min_time=mintime, max_time=maxtime, price_max=booking_info.max_price)
        top_choices = courses.top_3_links(clubs)
        clubs_formatted = courses.msg_format_courses(top_choices, mintime, maxtime)
        booking_msg = chat.booking_resp_prompt(clubs_formatted)
        
    # print("starting cooldown to wait for new messages...")
    await asyncio.sleep(3) #sleep cooldown to wait for new messages 
    # print("wait over...")

    # chat_history = get_chat_history(phone_number, to_number)
    chat_history = get_chat_history()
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
asyncio.run(chat_loop())